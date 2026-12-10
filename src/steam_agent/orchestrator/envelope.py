"""Envelope: o formato de cada mensagem trocada entre os agentes (e com o usuário).

Toda comunicação do orquestrador vira um envelope JSON, mostrado no painel do front:

    {
      "id": "env-3f9a1c2b",            # id único da mensagem
      "conversa": "a1b2c3d4",          # mesma pergunta = mesma conversa (correlação)
      "sequencia": 3,                  # ordem do envelope dentro da conversa
      "responde_a": "env-1d2e3f4a",    # envelope que originou este (tarefa -> resultado)
      "de": "agente_supervisor",
      "para": "agente_dados",
      "tipo": "tarefa",                # pergunta | plano | tarefa | resultado | analise | resposta
      "modelo": "monkeybird-kimi-k3.1-pro",
      "criado_em": "2026-12-09T14:03:12.481Z",
      "duracao_ms": 1840,              # só em resultado/analise/resposta
      "status": "ok",                  # ok | falhou | bloqueado
      "isolado": true,                 # o conteúdo foi tratado como dado (não confiável)
      "tokens": {"entrada": 812, "saida": 164},  # quando o provedor informa
      "conteudo": {"texto": "...", "caracteres": 1240, "truncado": false}
    }

Segurança: o envelope nunca leva chave, URL da API, prompt de sistema nem o nonce do isolamento.
O texto passa pelo sanitizador e é cortado (CONTEUDO_MAX) antes de ir para o front.
"""

import itertools
import re
import secrets
import time
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

from steam_agent.config.settings import settings
from steam_agent.orchestrator.eventos import emitir
from steam_agent.prompts import sanitizador

CONTEUDO_MAX = 1200
_ORDEM = ("id", "conversa", "sequencia", "responde_a", "de", "para", "tipo", "modelo", "criado_em",
          "duracao_ms", "status", "isolado", "tokens", "conteudo", "extras")
TIPOS = ("pergunta", "plano", "tarefa", "resultado", "analise", "resposta")

# Tira os blocos de isolamento (<dados_ferramenta ... id="nonce">) para não expor o nonce.
_BLOCO_ISOLAMENTO = re.compile(
    r"</?(dados_ferramenta|entrada_usuario|contexto_tela)\b[^>]*>", re.IGNORECASE)


def _agora_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass
class _Conversa:
    id: str = field(default_factory=lambda: secrets.token_hex(4))
    contador: itertools.count = field(default_factory=lambda: itertools.count(1))


_conversa: ContextVar[_Conversa | None] = ContextVar("envelope_conversa", default=None)


def abrir_conversa():
    """Começa uma conversa nova (uma por pergunta). Devolve o token para fechar_conversa."""
    return _conversa.set(_Conversa())


def fechar_conversa(token) -> None:
    """Encerra a conversa aberta por abrir_conversa."""
    _conversa.reset(token)


def nome_do_modelo() -> str:
    """Nome do modelo sem o prefixo do provedor (ex.: 'openai:gpt-x' -> 'gpt-x')."""
    return settings.llm_model.split(":", 1)[-1]


def somar_tokens(mensagens) -> dict | None:
    """Soma o uso de tokens que o provedor devolveu nas mensagens de um agente."""
    entrada = saida = 0
    for m in mensagens or []:
        uso = getattr(m, "usage_metadata", None) or {}
        entrada += int(uso.get("input_tokens", 0) or 0)
        saida += int(uso.get("output_tokens", 0) or 0)
    return {"entrada": entrada, "saida": saida} if entrada or saida else None


def _conteudo(texto) -> dict:
    bruto = texto if isinstance(texto, str) else str(texto)
    limpo = sanitizador.dados(_BLOCO_ISOLAMENTO.sub("", bruto), max_len=20_000).strip()
    return {
        "texto": limpo[:CONTEUDO_MAX],
        "caracteres": len(limpo),
        "truncado": len(limpo) > CONTEUDO_MAX,
    }


@dataclass
class Envelope:  # pylint: disable=too-many-instance-attributes
    """Uma mensagem entre dois participantes da conversa (ver o formato no topo do módulo)."""

    de: str
    para: str
    tipo: str
    conteudo: dict
    id: str = field(default_factory=lambda: f"env-{secrets.token_hex(4)}")
    conversa: str = ""
    sequencia: int = 0
    responde_a: str | None = None
    modelo: str | None = None
    criado_em: str = field(default_factory=lambda: _agora_iso())
    duracao_ms: int | None = None
    status: str = "ok"
    isolado: bool = False
    tokens: dict | None = None
    extras: dict = field(default_factory=dict)

    def para_dict(self) -> dict:
        """JSON do envelope, sem os campos vazios."""
        dados = asdict(self)
        # Mesma ordem do formato documentado no topo; campos vazios não vão para o JSON.
        ordem = [c for c in _ORDEM if c in dados] + [c for c in dados if c not in _ORDEM]
        return {k: dados[k] for k in ordem if dados[k] not in (None, {}, "")}


def enviar(  # pylint: disable=too-many-arguments
    de: str,
    para: str,
    tipo: str,
    conteudo,
    *,
    responde_a: str | None = None,
    usa_modelo: bool = True,
    inicio: float | None = None,
    status: str = "ok",
    isolado: bool = False,
    tokens: dict | None = None,
    **extras,
) -> Envelope:
    """Cria o envelope, emite o evento "envelope" para o front e devolve o envelope.

    inicio: time.perf_counter() de quando o trabalho começou (vira duracao_ms).
    """
    if tipo not in TIPOS:
        raise ValueError(f"Tipo de envelope desconhecido: {tipo}")
    conversa = _conversa.get()
    env = Envelope(
        de=de,
        para=para,
        tipo=tipo,
        conteudo=_conteudo(conteudo),
        conversa=conversa.id if conversa else "",
        sequencia=next(conversa.contador) if conversa else 0,
        responde_a=responde_a,
        modelo=nome_do_modelo() if usa_modelo else None,
        duracao_ms=round((time.perf_counter() - inicio) * 1000) if inicio is not None else None,
        status=status,
        isolado=isolado,
        tokens=tokens,
        extras=extras,
    )
    emitir("envelope", agente=de, envelope=env.para_dict())
    return env
