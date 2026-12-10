"""Fixtures: dataset e modelo sintéticos (pequenos), para testar sem baixar a release."""

import os

import tempfile

os.environ["CARREGAR_AO_INICIAR"] = "0"  # antes de importar a API
os.environ["SEGURANCA_DB"] = os.path.join(tempfile.mkdtemp(prefix="steam_seg_"), "seguranca.sqlite")

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from steam_agent.data import recursos
from steam_agent.data.catalogo import GENEROS

NOMES = ["Hades", "Hollow Knight", "Stardew Valley", "Dota 2", "Portal 2", "Terraria", "Elden Ring", "Slay the Spire"]


def _dataset(n_extra: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    n = len(NOMES) + n_extra
    df = pd.DataFrame({
        "app_id": np.arange(1, n + 1),
        "name": NOMES + [f"Jogo {i}" for i in range(n_extra)],
        "price": rng.choice([0, 4.99, 9.99, 19.99, 59.99], n),
        "release_year": rng.integers(2010, 2025, n),
        "mac": rng.integers(0, 2, n),
        "linux": rng.integers(0, 2, n),
        "required_age": rng.choice([0, 13, 18], n),
        "log_achievements": rng.uniform(0, 5, n),
        "cat_multi_player": rng.integers(0, 2, n),
        "tag_multiplayer": rng.integers(0, 2, n),
        "cat_steam_achievements": rng.integers(0, 2, n),
    })
    df["n_plataformas"] = 1 + df["mac"] + df["linux"]
    df["log_price"] = np.log1p(df["price"])
    df["is_free"] = (df["price"] == 0).astype(int)
    df["tem_achievements"] = (df["log_achievements"] > 0).astype(int)
    for coluna in sorted({c for cols in GENEROS.values() for c in cols}):
        df[coluna] = rng.integers(0, 2, n)
    df["n_generos"] = df.filter(like="genre_").sum(axis=1)
    df["positive_ratio"] = rng.uniform(0.3, 1.0, n).round(3)
    return df


@pytest.fixture(scope="session")
def rec():
    df = _dataset()
    features = [c for c in df.columns if c not in ("app_id", "name", "positive_ratio")]
    modelo = Pipeline([("modelo", RandomForestClassifier(n_estimators=10, random_state=0))])
    modelo.fit(df[features], df["positive_ratio"] >= 0.8)
    pacote = {"modelo": modelo, "features": features, "nome": "teste_rf", "versao": 1, "alvo": "bem_avaliado"}
    r = recursos.montar_recursos(df, pacote)
    recursos.definir(r)
    return r


# ---------- LLM falso: roteiro fixo de respostas, para testar o grafo sem API externa ----------
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402


class LLMFalso(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def grafo_falso(rec):
    from steam_agent.orchestrator.grafo import criar_grafo

    roteiro = iter([
        # supervisor monta o plano: só o Scout, sem análise cruzada
        AIMessage(content="", tool_calls=[{"name": "definir_plano", "args": {
            "entendimento": "Quer RPGs", "tarefas": [{"agente": "scout", "tarefa": "Liste 2 RPGs"}],
            "analise_cruzada": False}, "id": "c1"}]),
        # Scout usa a ferramenta de busca
        AIMessage(content="", tool_calls=[{"name": "buscar_jogos", "args": {"genero": "RPG", "limite": 2}, "id": "c2"}]),
        AIMessage(content="Encontrei 2 RPGs."),
        # supervisor consolida
        AIMessage(content="Resposta final do Atlas"),
    ])
    return criar_grafo(LLMFalso(messages=roteiro))


@pytest.fixture(autouse=True)
def _zerar_limites():
    """Cada teste começa com os contadores de limite por IP zerados."""
    from steam_agent.api import limite

    limite.zerar_tudo()
    yield
    limite.zerar_tudo()
