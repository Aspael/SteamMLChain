"""Previsão com o modelo campeão: probabilidade de um jogo ser bem avaliado (>= 80% de avaliações positivas).

O usuário descreve só algumas características; as outras ~140 features vêm do "jogo típico"
do dataset (mediana de cada coluna). Os fatores mostram quanto cada característica informada
muda a probabilidade em relação a esse jogo típico.
"""

import math
import time
from dataclasses import dataclass, field

import pandas as pd

from steam_agent.data.catalogo import GENEROS
from steam_agent.data.recursos import Recursos

LIMIAR_POSITIVAS = 0.8  # definição de "bem avaliado" usada no treino (LIMIAR_ALVO)


@dataclass
class DescricaoJogo:
    generos: list[str] = field(default_factory=list)
    plataformas: list[str] = field(default_factory=lambda: ["win"])
    preco: float = 9.99
    ano: int = 2025
    idade_minima: int = 0
    conquistas: int = 0
    multiplayer: bool = False


# Grupo de características -> colunas que ele controla (usado para medir os fatores).
_COLUNAS_GENERO = sorted({c for cols in GENEROS.values() for c in cols} | {"n_generos"})
GRUPOS = {
    "Gêneros": _COLUNAS_GENERO,
    "Preço": ["price", "log_price", "is_free"],
    "Plataformas": ["mac", "linux", "n_plataformas"],
    "Conquistas": ["log_achievements", "tem_achievements", "cat_steam_achievements"],
    "Multiplayer": ["cat_multi_player", "tag_multiplayer"],
    "Classificação etária": ["required_age"],
    "Ano de lançamento": ["release_year"],
}


def montar_features(rec: Recursos, d: DescricaoJogo) -> pd.Series:
    x = rec.base.copy()

    def definir(coluna, valor):
        if coluna in x.index:
            x[coluna] = valor

    # Gêneros: zera todos os conhecidos e liga os escolhidos.
    for cols in GENEROS.values():
        for c in cols:
            definir(c, 0)
    for g in d.generos:
        for c in GENEROS.get(g, []):
            definir(c, 1)
    definir("n_generos", sum(1 for g in d.generos if GENEROS.get(g, [""])[0].startswith("genre_")))

    definir("price", d.preco)
    definir("log_price", math.log1p(d.preco))
    definir("is_free", int(d.preco == 0))

    mac, linux = int("mac" in d.plataformas), int("linux" in d.plataformas)
    definir("mac", mac)
    definir("linux", linux)
    definir("n_plataformas", max(len(set(d.plataformas)), 1))

    definir("log_achievements", math.log1p(d.conquistas))
    definir("tem_achievements", int(d.conquistas > 0))
    definir("cat_steam_achievements", int(d.conquistas > 0))

    definir("cat_multi_player", int(d.multiplayer))
    definir("tag_multiplayer", int(d.multiplayer))
    definir("required_age", d.idade_minima)
    definir("release_year", d.ano)
    return x[rec.features]


def prever(rec: Recursos, d: DescricaoJogo) -> dict:
    passos = []
    t0 = time.perf_counter()

    def passo(**evento):
        nonlocal t0
        agora = time.perf_counter()
        passos.append({**evento, "ms": round((agora - t0) * 1000)})
        t0 = agora

    x = montar_features(rec, d)
    passo(tipo="ferramenta", agente="agente_modelo", ferramenta="preparar_features",
          detalhe=f"{len(rec.features)} features montadas a partir do jogo típico do dataset")

    # Linha 0 = jogo descrito; linhas seguintes = o mesmo jogo com um grupo voltando ao valor típico.
    linhas = [x]
    for cols in GRUPOS.values():
        variacao = x.copy()
        presentes = [c for c in cols if c in variacao.index]
        variacao[presentes] = rec.base[presentes]
        linhas.append(variacao)
    matriz = pd.DataFrame(linhas, columns=rec.features)
    probabilidades = rec.modelo.predict_proba(matriz)[:, 1]
    prob = float(probabilidades[0])
    passo(tipo="ferramenta", agente="agente_modelo", ferramenta="prever_bem_avaliado",
          detalhe=f"{prob:.0%} de chance de ser bem avaliado")

    fatores = [
        {"nome": nome, "valor": round((prob - float(p)) * 100, 1)}
        for nome, p in zip(GRUPOS, probabilidades[1:])
    ]
    fatores.sort(key=lambda f: abs(f["valor"]), reverse=True)
    passo(tipo="ferramenta", agente="agente_modelo", ferramenta="explicar_fatores",
          detalhe=f"maior impacto: {fatores[0]['nome']}")

    return {
        "probabilidade": round(prob, 4),
        "bem_avaliado": prob >= 0.5,
        "definicao": f">= {LIMIAR_POSITIVAS:.0%} de avaliações positivas",
        "fatores": fatores,
        "modelo": rec.info_modelo,
        "passos": passos,
    }
