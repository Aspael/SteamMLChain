import json

import pytest
from fastapi.testclient import TestClient

from steam_agent.api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _recursos_prontos(rec):
    return rec


def test_status_e_agentes():
    assert client.get("/status").json()["dados"]["estado"] == "pronto"
    agentes = client.get("/agentes").json()
    assert set(agentes) == {"agente_supervisor", "agente_dados", "agente_modelo", "agente_recomendacao"}


def test_listar_jogos_com_filtro_e_resumo():
    r = client.get("/jogos", params={"busca": "hades", "limite": 5})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total"] == 1
    assert corpo["jogos"][0]["nome"] == "Hades"
    assert corpo["resumo"]["total"] == 1
    assert set(corpo["jogos"][0]) >= {"id", "appid", "nome", "generos", "preco", "avaliacao", "ano", "plataformas"}


def test_ordenar_por_menor_preco():
    precos = [j["preco"] for j in client.get("/jogos", params={"ordem": "menor_preco", "limite": 20}).json()["jogos"]]
    assert precos == sorted(precos)


def test_genero_invalido_da_400():
    assert client.get("/jogos", params={"genero": "Xadrez"}).status_code == 400


def test_generos():
    assert "RPG" in client.get("/jogos/generos").json()


def test_parecidos_nao_inclui_o_proprio_jogo():
    r = client.get("/jogos/1/parecidos", params={"limite": 3})
    assert r.status_code == 200
    ids = [p["jogo"]["id"] for p in r.json()]
    assert len(ids) == 3 and 1 not in ids


def test_jogo_inexistente_da_404():
    assert client.get("/jogos/999999").status_code == 404


def test_previsao():
    r = client.post("/previsao", json={"generos": ["RPG", "Indie"], "preco": 14.99, "conquistas": 20})
    assert r.status_code == 200
    corpo = r.json()
    assert 0 <= corpo["probabilidade"] <= 1
    assert {f["nome"] for f in corpo["fatores"]} >= {"Gêneros", "Preço", "Plataformas"}
    assert any(p.get("ferramenta") == "prever_bem_avaliado" for p in corpo["passos"])


def test_previsao_genero_invalido():
    assert client.post("/previsao", json={"generos": ["Xadrez"]}).status_code == 400


def test_chat_sem_chave_do_llm_da_503(monkeypatch):
    monkeypatch.setattr("steam_agent.config.settings.Settings.llm_configurado", lambda self: False)
    assert client.post("/chat/stream", json={"pergunta": "oi"}).status_code == 503


def test_chat_transmite_eventos(monkeypatch, grafo_falso):
    monkeypatch.setattr("steam_agent.config.settings.Settings.llm_configurado", lambda self: True)
    monkeypatch.setattr("steam_agent.orchestrator.grafo.obter_grafo", lambda: grafo_falso)
    r = client.post("/chat/stream", json={"pergunta": "Quais RPGs?"})
    assert r.status_code == 200
    eventos = [json.loads(linha) for linha in r.text.splitlines() if linha]
    assert eventos[-1]["tipo"] == "resposta"
    assert eventos[-1]["texto"].startswith("Resposta final do Atlas")


def test_sobre_descreve_o_dataset():
    corpo = client.get("/sobre").json()
    assert corpo["dataset"]["total"] == 48
    assert corpo["dataset"]["ano_min"] <= corpo["dataset"]["ano_max"]


def test_cotacao(monkeypatch):
    from steam_agent.data import cotacao

    monkeypatch.setattr(cotacao, "_cache", None)
    monkeypatch.setattr(cotacao, "_awesomeapi", lambda: (_ for _ in ()).throw(OSError("fora do ar")))
    monkeypatch.setattr(cotacao, "_frankfurter", lambda: {"usd_brl": 5.5, "fonte": "teste", "atualizado_em": "hoje"})
    assert client.get("/cotacao").json()["usd_brl"] == 5.5


def test_status_llm_sem_chave(monkeypatch):
    monkeypatch.setattr("steam_agent.config.settings.Settings.llm_configurado", lambda self: False)
    corpo = client.get("/status/llm").json()
    assert corpo["conectado"] is False


def test_status_llm_conectado(monkeypatch):
    from langchain_core.messages import AIMessage

    from tests.conftest import LLMFalso

    monkeypatch.setattr("steam_agent.config.settings.Settings.llm_configurado", lambda self: True)
    monkeypatch.setattr("steam_agent.orchestrator.grafo.criar_llm", lambda: LLMFalso(messages=iter([AIMessage(content="ok")])))
    corpo = client.get("/status/llm", params={"forcar": True}).json()
    assert corpo["conectado"] is True
