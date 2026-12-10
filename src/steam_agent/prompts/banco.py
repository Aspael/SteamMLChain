"""Banco SQLite da segurança dos prompts.

Tabelas:
    regras       regras de detecção (padrão regex, peso, alvos em JSON). Semeadas a partir de
                 regras_padrao.json; as criadas pela API ficam com origem='admin'.
    config       limiares de bloqueio e quais deles foram editados pela API (valores em JSON).

Sincronização com regras_padrao.json (a cada vez que a API sobe):
    - regra nova no .json                -> adicionada
    - regra padrão não editada pela API  -> fica igual ao .json (padrão, peso, ativo, descrição...)
    - campo editado pela API (peso, ativo, descricao; ver coluna `editado`) -> mantém o valor editado
    - regra padrão que saiu do .json     -> desativada e marcada como obsoleta (volta se reaparecer)
    - regras criadas pela API            -> nunca são tocadas
    - limiares: mesma lógica (só os editados pela API ficam; o resto segue o .json)
    POST /seguranca/regras/{id}/restaurar e /seguranca/limiares/restaurar desfazem as edições.
    validacoes   cada validação de entrada/saída/ferramenta, com o resultado completo em JSON.

O IP nunca é gravado: só um hash com sal (dá para agrupar por pessoa sem guardar o IP).
"""

import hashlib
import json
import logging
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from steam_agent.config.settings import settings

log = logging.getLogger(__name__)
ARQUIVO_PADRAO = Path(__file__).with_name("regras_padrao.json")
_MAX_LINHAS = 50_000

_trava = threading.Lock()
_iniciado: str | None = None
_sal = settings.seguranca_sal or secrets.token_hex(16)

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS regras (
    id          TEXT PRIMARY KEY,
    categoria   TEXT NOT NULL,
    alvos       TEXT NOT NULL,          -- JSON: ["entrada", "saida", "ferramenta"]
    padrao      TEXT NOT NULL,
    modo        TEXT NOT NULL DEFAULT 'texto',  -- texto | compacto (sem espaços nem símbolos)
    peso        INTEGER NOT NULL,
    descricao   TEXT NOT NULL DEFAULT '',
    ativo       INTEGER NOT NULL DEFAULT 1,
    origem      TEXT NOT NULL DEFAULT 'padrao',
    editado     TEXT NOT NULL DEFAULT '[]',     -- JSON: campos alterados pela API (peso, ativo, descricao)
    obsoleta    INTEGER NOT NULL DEFAULT 0      -- regra padrão que saiu do regras_padrao.json
);
CREATE TABLE IF NOT EXISTS config (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL                 -- JSON
);
CREATE TABLE IF NOT EXISTS validacoes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    criado_em  TEXT NOT NULL,
    requisicao TEXT,
    tipo       TEXT NOT NULL,           -- entrada | saida | ferramenta
    aprovado   INTEGER NOT NULL,
    acao       TEXT NOT NULL,           -- liberado | corrigido | bloqueado
    pontuacao  INTEGER NOT NULL,
    ip_hash    TEXT,
    resultado  TEXT NOT NULL            -- JSON com motivos, regras e trecho
);
CREATE INDEX IF NOT EXISTS idx_validacoes_data ON validacoes (criado_em);
CREATE INDEX IF NOT EXISTS idx_validacoes_tipo ON validacoes (tipo, aprovado);
"""


def _conectar() -> sqlite3.Connection:
    caminho = settings.seguranca_db
    caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=5000")
    return con


@contextmanager
def _conexao():
    """Abre, faz commit (ou rollback em erro) e fecha a conexão."""
    con = _conectar()
    try:
        with con:
            yield con
    finally:
        con.close()


_COLUNAS_NOVAS = {  # migração de bancos criados por versões anteriores
    "modo": "TEXT NOT NULL DEFAULT 'texto'",
    "editado": "TEXT NOT NULL DEFAULT '[]'",
    "obsoleta": "INTEGER NOT NULL DEFAULT 0",
}
CAMPOS_EDITAVEIS = ("peso", "ativo", "descricao")


def _ler_padrao() -> dict:
    return json.loads(ARQUIVO_PADRAO.read_text(encoding="utf-8"))


def _manter_se_editado(campo: str) -> str:
    """SQL: mantém o valor do banco se o campo foi editado pela API, senão usa o do .json."""
    return (f"{campo} = CASE WHEN EXISTS (SELECT 1 FROM json_each(regras.editado) WHERE value = '{campo}') "
            f"THEN regras.{campo} ELSE excluded.{campo} END")


def _sincronizar(con: sqlite3.Connection, padrao: dict) -> None:
    ids = [r["id"] for r in padrao["regras"]]
    for r in padrao["regras"]:
        con.execute(
            f"""INSERT INTO regras (id, categoria, alvos, padrao, modo, peso, descricao, ativo, origem)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'padrao')
                ON CONFLICT(id) DO UPDATE SET
                    categoria = excluded.categoria, alvos = excluded.alvos, padrao = excluded.padrao,
                    modo = excluded.modo, obsoleta = 0,
                    {_manter_se_editado("peso")}, {_manter_se_editado("ativo")}, {_manter_se_editado("descricao")}
                WHERE regras.origem = 'padrao'""",  # noqa: S608 - nomes de campo fixos
            (r["id"], r["categoria"], json.dumps(r["alvos"]), r["padrao"], r.get("modo", "texto"),
             r["peso"], r["descricao"], int(r.get("ativo", True))),
        )
    marcadores = ",".join("?" * len(ids))
    con.execute(f"""UPDATE regras SET ativo = 0, obsoleta = 1
                    WHERE origem = 'padrao' AND id NOT IN ({marcadores})""", ids)  # noqa: S608

    linha = con.execute("SELECT valor FROM config WHERE chave = 'limiares'").fetchone()
    salvos = json.loads(linha["valor"]) if linha else {}
    linha = con.execute("SELECT valor FROM config WHERE chave = 'limiares_editados'").fetchone()
    editados = json.loads(linha["valor"]) if linha else []
    limiares_atuais = {**padrao["limiares"], **{k: salvos[k] for k in editados if k in salvos}}
    con.execute("INSERT OR REPLACE INTO config (chave, valor) VALUES ('limiares', ?)", (json.dumps(limiares_atuais),))
    con.execute("INSERT OR REPLACE INTO config (chave, valor) VALUES ('limiares_editados', ?)", (json.dumps(editados),))


def iniciar() -> None:
    """Cria as tabelas e sincroniza com regras_padrao.json (ver docstring do módulo)."""
    global _iniciado
    chave = str(settings.seguranca_db)
    with _trava:
        if _iniciado == chave:
            return
        with _conexao() as con:
            con.executescript(_ESQUEMA)
            colunas = {c["name"] for c in con.execute("PRAGMA table_info(regras)")}
            for coluna, definicao in _COLUNAS_NOVAS.items():
                if coluna not in colunas:
                    con.execute(f"ALTER TABLE regras ADD COLUMN {coluna} {definicao}")
            _sincronizar(con, _ler_padrao())
            limite = (datetime.now(UTC) - timedelta(days=settings.seguranca_dias_retencao)).isoformat()
            con.execute("DELETE FROM validacoes WHERE criado_em < ?", (limite,))
        _iniciado = chave


def reiniciar_sincronizacao() -> None:
    """Força a próxima chamada a sincronizar de novo com o .json (usado nos testes)."""
    global _iniciado
    with _trava:
        _iniciado = None


def _linha_regra(linha: sqlite3.Row) -> dict:
    regra = dict(linha)
    regra["alvos"] = json.loads(regra["alvos"])
    regra["ativo"] = bool(regra["ativo"])
    regra["obsoleta"] = bool(regra["obsoleta"])
    regra["editado"] = json.loads(regra["editado"])
    return regra


def listar_regras(somente_ativas: bool = False) -> list[dict]:
    iniciar()
    sql = "SELECT * FROM regras" + (" WHERE ativo = 1" if somente_ativas else "") + " ORDER BY categoria, id"
    with _conexao() as con:
        return [_linha_regra(r) for r in con.execute(sql)]


def obter_regra(regra_id: str) -> dict | None:
    iniciar()
    with _conexao() as con:
        linha = con.execute("SELECT * FROM regras WHERE id = ?", (regra_id,)).fetchone()
    return _linha_regra(linha) if linha else None


def salvar_regra(regra: dict) -> dict:
    iniciar()
    with _conexao() as con:
        con.execute(
            """INSERT INTO regras (id, categoria, alvos, padrao, modo, peso, descricao, ativo, origem)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'admin')""",
            (regra["id"], regra["categoria"], json.dumps(regra["alvos"]), regra["padrao"], regra.get("modo", "texto"),
             regra["peso"], regra.get("descricao", ""), int(regra.get("ativo", True))),
        )
    return obter_regra(regra["id"])


class RegraObsoleta(ValueError):
    pass


def atualizar_regra(regra_id: str, campos: dict) -> dict | None:
    """Altera peso/ativo/descricao e marca esses campos como editados (o .json não os sobrescreve mais)."""
    iniciar()
    regra = obter_regra(regra_id)
    if regra is None:
        return None
    permitidos = {k: v for k, v in campos.items() if k in CAMPOS_EDITAVEIS and v is not None}
    if regra["obsoleta"] and permitidos.get("ativo"):
        raise RegraObsoleta("A regra saiu do regras_padrao.json e não pode ser reativada; crie uma nova pela API.")
    if permitidos:
        editado = sorted(set(regra["editado"]) | set(permitidos))
        sets = ", ".join(f"{k} = ?" for k in permitidos)
        valores = [int(v) if isinstance(v, bool) else v for v in permitidos.values()]
        with _conexao() as con:
            con.execute(f"UPDATE regras SET {sets}, editado = ? WHERE id = ?",  # noqa: S608 - chaves fixas
                        (*valores, json.dumps(editado), regra_id))
    return obter_regra(regra_id)


def restaurar_regra(regra_id: str) -> dict | None:
    """Desfaz as edições de uma regra padrão: volta a seguir o regras_padrao.json."""
    iniciar()
    regra = obter_regra(regra_id)
    if regra is None or regra["origem"] != "padrao":
        return None
    with _conexao() as con:
        con.execute("UPDATE regras SET editado = '[]' WHERE id = ?", (regra_id,))
        _sincronizar(con, _ler_padrao())
    return obter_regra(regra_id)


def remover_regra(regra_id: str) -> bool:
    """Só remove regras criadas pela API; as padrão podem ser desativadas."""
    iniciar()
    with _conexao() as con:
        return con.execute("DELETE FROM regras WHERE id = ? AND origem = 'admin'", (regra_id,)).rowcount > 0


def limiares() -> dict[str, int]:
    iniciar()
    with _conexao() as con:
        linha = con.execute("SELECT valor FROM config WHERE chave = 'limiares'").fetchone()
    return json.loads(linha["valor"])


def definir_limiares(novos: dict[str, int]) -> dict[str, int]:
    """Altera limiares e marca como editados (o .json não os sobrescreve mais)."""
    alterados = {k: v for k, v in novos.items() if v is not None}
    atuais = {**limiares(), **alterados}
    with _conexao() as con:
        linha = con.execute("SELECT valor FROM config WHERE chave = 'limiares_editados'").fetchone()
        editados = sorted(set(json.loads(linha["valor"]) if linha else []) | set(alterados))
        con.execute("UPDATE config SET valor = ? WHERE chave = 'limiares'", (json.dumps(atuais),))
        con.execute("INSERT OR REPLACE INTO config (chave, valor) VALUES ('limiares_editados', ?)",
                    (json.dumps(editados),))
    return atuais


def restaurar_limiares() -> dict[str, int]:
    """Volta os limiares aos valores do regras_padrao.json."""
    iniciar()
    with _conexao() as con:
        con.execute("INSERT OR REPLACE INTO config (chave, valor) VALUES ('limiares_editados', '[]')")
        _sincronizar(con, _ler_padrao())
    return limiares()


def hash_ip(ip: str | None) -> str | None:
    return hashlib.sha256(f"{_sal}:{ip}".encode()).hexdigest()[:16] if ip else None


def registrar_validacao(tipo: str, resultado: dict, requisicao: str | None = None, ip: str | None = None) -> None:
    """Grava a validação. Falha no banco nunca derruba a resposta ao usuário."""
    try:
        iniciar()
        with _conexao() as con:
            con.execute(
                """INSERT INTO validacoes (criado_em, requisicao, tipo, aprovado, acao, pontuacao, ip_hash, resultado)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (datetime.now(UTC).isoformat(), requisicao, tipo, int(resultado["aprovado"]), resultado["acao"],
                 resultado["pontuacao"], hash_ip(ip), json.dumps(resultado, ensure_ascii=False)),
            )
            total = con.execute("SELECT COUNT(*) FROM validacoes").fetchone()[0]
            if total > _MAX_LINHAS:
                con.execute("DELETE FROM validacoes WHERE id IN (SELECT id FROM validacoes ORDER BY id LIMIT ?)",
                            (total - _MAX_LINHAS,))
    except sqlite3.Error:
        log.exception("Não foi possível registrar a validação no SQLite")


def listar_validacoes(tipo: str | None = None, aprovado: bool | None = None, limite: int = 50,
                      offset: int = 0) -> list[dict]:
    iniciar()
    filtros, valores = [], []
    if tipo:
        filtros.append("tipo = ?")
        valores.append(tipo)
    if aprovado is not None:
        filtros.append("aprovado = ?")
        valores.append(int(aprovado))
    onde = f"WHERE {' AND '.join(filtros)}" if filtros else ""
    with _conexao() as con:
        linhas = con.execute(f"SELECT * FROM validacoes {onde} ORDER BY id DESC LIMIT ? OFFSET ?",  # noqa: S608
                             (*valores, limite, offset)).fetchall()
    return [{**dict(l), "aprovado": bool(l["aprovado"]), "resultado": json.loads(l["resultado"])} for l in linhas]


def resumo() -> dict:
    iniciar()
    with _conexao() as con:
        por_tipo = con.execute(
            """SELECT tipo, COUNT(*) total, SUM(aprovado = 0) bloqueadas, SUM(acao = 'corrigido') corrigidas
               FROM validacoes GROUP BY tipo""").fetchall()
        ultimas_24h = con.execute(
            "SELECT COUNT(*) FROM validacoes WHERE aprovado = 0 AND criado_em >= ?",
            ((datetime.now(UTC) - timedelta(days=1)).isoformat(),)).fetchone()[0]
        regras = con.execute("SELECT resultado FROM validacoes WHERE aprovado = 0 ORDER BY id DESC LIMIT 1000")
        contagem: dict[str, int] = {}
        for (bruto,) in regras:
            for regra in json.loads(bruto).get("regras", []):
                contagem[regra] = contagem.get(regra, 0) + 1
    return {
        "por_tipo": {l["tipo"]: {"total": l["total"], "bloqueadas": l["bloqueadas"] or 0,
                                 "corrigidas": l["corrigidas"] or 0} for l in por_tipo},
        "bloqueadas_24h": ultimas_24h,
        "regras_mais_acionadas": dict(sorted(contagem.items(), key=lambda x: -x[1])[:10]),
    }
