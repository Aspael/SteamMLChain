"""Sincronização do SQLite com regras_padrao.json a cada vez que a API sobe."""

import dataclasses
import json

import pytest

from steam_agent.config.settings import settings
from steam_agent.prompts import banco


def _regra(id_, peso=5, padrao="abc", descricao="d"):
    return {"id": id_, "categoria": "injecao", "alvos": ["entrada"], "padrao": padrao, "modo": "texto",
            "peso": peso, "descricao": descricao}


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    """Banco e .json próprios; `reiniciar(json)` simula a API subindo de novo com outro .json."""
    arquivo = tmp_path / "regras.json"
    monkeypatch.setattr(banco, "ARQUIVO_PADRAO", arquivo)
    monkeypatch.setattr(banco, "settings", dataclasses.replace(settings, seguranca_db=tmp_path / "s.sqlite"))

    def reiniciar(regras, limiares=None):
        arquivo.write_text(json.dumps({"limiares": limiares or {"entrada": 6, "ferramenta": 5, "saida": 6},
                                       "regras": regras}), encoding="utf-8")
        banco.reiniciar_sincronizacao()
        banco.iniciar()

    yield reiniciar
    banco.reiniciar_sincronizacao()


def test_json_atualiza_o_que_nao_foi_editado(ambiente):
    ambiente([_regra("a", peso=5), _regra("b", peso=5)])
    ambiente([_regra("a", peso=8, padrao="novo"), _regra("b", peso=9, descricao="nova")])
    a, b = banco.obter_regra("a"), banco.obter_regra("b")
    assert (a["peso"], a["padrao"]) == (8, "novo")
    assert (b["peso"], b["descricao"]) == (9, "nova")


def test_edicao_pela_api_sobrevive_ao_reinicio(ambiente):
    ambiente([_regra("a", peso=5), _regra("b", peso=5)])
    banco.atualizar_regra("a", {"peso": 2})
    banco.atualizar_regra("b", {"ativo": False})
    ambiente([_regra("a", peso=8, padrao="novo"), _regra("b", peso=9)])
    a, b = banco.obter_regra("a"), banco.obter_regra("b")
    assert a["peso"] == 2 and a["padrao"] == "novo"  # peso editado fica; padrão segue o .json
    assert b["ativo"] is False and b["peso"] == 9  # ativo editado fica; peso segue o .json
    assert a["editado"] == ["peso"] and b["editado"] == ["ativo"]


def test_restaurar_volta_ao_json(ambiente):
    ambiente([_regra("a", peso=5)])
    banco.atualizar_regra("a", {"peso": 2, "ativo": False})
    a = banco.restaurar_regra("a")
    assert (a["peso"], a["ativo"], a["editado"]) == (5, True, [])


def test_regra_removida_do_json_fica_obsoleta_e_volta_se_reaparecer(ambiente):
    ambiente([_regra("a"), _regra("b")])
    ambiente([_regra("a")])
    b = banco.obter_regra("b")
    assert b["obsoleta"] and not b["ativo"]
    assert "b" not in {r["id"] for r in banco.listar_regras(somente_ativas=True)}
    with pytest.raises(banco.RegraObsoleta):
        banco.atualizar_regra("b", {"ativo": True})
    ambiente([_regra("a"), _regra("b")])
    b = banco.obter_regra("b")
    assert not b["obsoleta"] and b["ativo"]


def test_regra_da_api_nunca_e_tocada(ambiente):
    ambiente([_regra("a")])
    banco.salvar_regra({**_regra("minha"), "peso": 3})
    ambiente([_regra("a"), _regra("minha", peso=10)])  # mesmo id no .json não sobrescreve
    ambiente([_regra("a")])
    minha = banco.obter_regra("minha")
    assert minha["origem"] == "admin" and minha["peso"] == 3 and minha["ativo"] and not minha["obsoleta"]


def test_limiares_editados_sobrevivem_e_restauram(ambiente):
    ambiente([_regra("a")], {"entrada": 6, "ferramenta": 5, "saida": 6})
    banco.definir_limiares({"entrada": 9})
    ambiente([_regra("a")], {"entrada": 7, "ferramenta": 4, "saida": 6})
    assert banco.limiares() == {"entrada": 9, "ferramenta": 4, "saida": 6}
    assert banco.restaurar_limiares() == {"entrada": 7, "ferramenta": 4, "saida": 6}


def test_migra_banco_antigo_sem_colunas_novas(ambiente, tmp_path):
    import sqlite3

    con = sqlite3.connect(tmp_path / "s.sqlite")
    con.execute("""CREATE TABLE regras (id TEXT PRIMARY KEY, categoria TEXT NOT NULL, alvos TEXT NOT NULL,
                   padrao TEXT NOT NULL, peso INTEGER NOT NULL, descricao TEXT NOT NULL DEFAULT '',
                   ativo INTEGER NOT NULL DEFAULT 1, origem TEXT NOT NULL DEFAULT 'padrao')""")
    con.execute("INSERT INTO regras VALUES ('a', 'injecao', '[\"entrada\"]', 'x', 5, 'd', 1, 'padrao')")
    con.commit()
    con.close()
    ambiente([_regra("a", peso=7)])
    assert banco.obter_regra("a")["peso"] == 7 and banco.obter_regra("a")["editado"] == []
