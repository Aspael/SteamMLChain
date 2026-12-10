"""Consultas ao dataset: busca, resumo estatístico e jogos parecidos."""

import numpy as np
import pandas as pd

from steam_agent.data.recursos import Recursos

# Rótulo em português -> colunas 0/1 do dataset. A primeira coluna define o gênero na exibição.
GENEROS: dict[str, list[str]] = {
    "Ação": ["genre_action", "tag_action"],
    "Aventura": ["genre_adventure", "tag_adventure"],
    "RPG": ["genre_rpg", "tag_rpg"],
    "Estratégia": ["genre_strategy", "tag_strategy"],
    "Simulação": ["genre_simulation", "tag_simulation"],
    "Indie": ["genre_indie", "tag_indie"],
    "Casual": ["genre_casual", "tag_casual"],
    "Esporte": ["genre_sports"],
    "Corrida": ["genre_racing"],
    "Free to Play": ["genre_free_to_play", "tag_free_to_play"],
    "MMO": ["genre_massively_multiplayer"],
    "Early Access": ["genre_early_access", "tag_early_access"],
    "Terror": ["tag_horror"],
    "Puzzle": ["tag_puzzle"],
}

ORDENS = {
    "avaliacao": ("positive_ratio", False),
    "menor_preco": ("price", True),
    "maior_preco": ("price", False),
    "recentes": ("release_year", False),
    "nome": ("name", True),
}


def generos_disponiveis(rec: Recursos) -> list[str]:
    return [g for g, cols in GENEROS.items() if cols[0] in rec.catalogo.columns]


def _generos_da_linha(linha: pd.Series) -> list[str]:
    return [g for g, cols in GENEROS.items() if cols[0] in linha.index and linha[cols[0]] == 1]


def jogo_para_dict(linha: pd.Series) -> dict:
    """Formato que o front usa para exibir um jogo."""
    plataformas = []
    if linha["n_plataformas"] - linha["mac"] - linha["linux"] >= 1:
        plataformas.append("win")
    if linha["mac"] == 1:
        plataformas.append("mac")
    if linha["linux"] == 1:
        plataformas.append("linux")
    app_id = int(linha["app_id"])
    return {
        "id": app_id,
        "appid": app_id,
        "nome": str(linha["name"]),
        "generos": _generos_da_linha(linha),
        "preco": round(float(linha["price"]), 2),
        "avaliacao": round(float(linha["positive_ratio"]) * 100),
        "ano": int(linha["release_year"]),
        "plataformas": plataformas,
    }


def filtrar(rec: Recursos, busca: str = "", genero: str = "") -> pd.DataFrame:
    df = rec.catalogo
    mascara = pd.Series(True, index=df.index)
    if busca.strip():
        mascara &= df["nome_busca"].str.contains(busca.strip().lower(), regex=False, na=False)
    if genero:
        coluna = GENEROS.get(genero, [None])[0]
        if coluna not in df.columns:
            raise ValueError(f"Gênero desconhecido: {genero}")
        mascara &= df[coluna] == 1
    return df[mascara]


def resumo(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total": 0, "preco_medio": 0.0, "avaliacao_media": 0.0, "gratuitos": 0}
    pagos = df[df["price"] > 0]
    return {
        "total": int(len(df)),
        "preco_medio": round(float(pagos["price"].mean()), 2) if len(pagos) else 0.0,
        "avaliacao_media": round(float(df["positive_ratio"].mean()) * 100, 1),
        "gratuitos": int((df["price"] == 0).sum()),
    }


def buscar(rec: Recursos, busca="", genero="", ordem="avaliacao", limite=24, offset=0) -> dict:
    df = filtrar(rec, busca, genero)
    coluna, crescente = ORDENS.get(ordem, ORDENS["avaliacao"])
    chaves, ascendente = [coluna, "name"], [crescente, True]
    termo = busca.strip().lower()
    if termo and ordem == "avaliacao":
        # Na ordem padrão, quem tem o nome exato/começando com o termo vem primeiro.
        df = df.assign(_relevancia=2 * (df["nome_busca"] == termo) + df["nome_busca"].str.startswith(termo))
        chaves, ascendente = ["_relevancia", *chaves], [False, *ascendente]
    pagina = df.sort_values(chaves, ascending=ascendente).iloc[offset : offset + limite]
    return {
        "total": int(len(df)),
        "resumo": resumo(df),
        "jogos": [jogo_para_dict(linha) for _, linha in pagina.iterrows()],
    }


def obter_jogo(rec: Recursos, app_id: int) -> pd.Series | None:
    linhas = rec.catalogo[rec.catalogo["app_id"] == app_id]
    return None if linhas.empty else linhas.iloc[0]


def achar_por_nome(rec: Recursos, nome: str) -> pd.Series | None:
    """Nome exato (sem diferenciar maiúsculas) ou, se não houver, o primeiro que contém o texto."""
    alvo = nome.strip().lower()
    df = rec.catalogo
    exato = df[df["nome_busca"] == alvo]
    if not exato.empty:
        return exato.iloc[0]
    contem = df[df["nome_busca"].str.contains(alvo, regex=False, na=False)]
    return None if contem.empty else contem.sort_values("nome_busca", key=lambda s: s.str.len()).iloc[0]


def parecidos(rec: Recursos, base: pd.Series, limite: int = 4) -> list[dict]:
    """Similaridade = gêneros/tags em comum (Jaccard, 60%) + preço parecido (20%) + avaliação parecida (20%)."""
    df = rec.catalogo
    vetor = base[rec.colunas_flags].to_numpy(dtype=np.uint8)
    inter = rec.flags @ vetor
    uniao = rec.flags.sum(axis=1) + vetor.sum() - inter
    jaccard = np.divide(inter, uniao, out=np.zeros(len(df)), where=uniao > 0)
    preco = 1 - np.minimum(np.abs(df["price"].to_numpy() - base["price"]) / 60, 1)
    nota = 1 - np.minimum(np.abs(df["positive_ratio"].to_numpy() - base["positive_ratio"]) / 0.4, 1)
    score = 0.6 * jaccard + 0.2 * preco + 0.2 * nota
    score[df["app_id"].to_numpy() == base["app_id"]] = -1

    melhores = np.argsort(-score)[:limite]
    generos_base = set(_generos_da_linha(base))
    resultado = []
    for i in melhores:
        linha = df.iloc[i]
        jogo = jogo_para_dict(linha)
        resultado.append({
            "jogo": jogo,
            "score": round(float(score[i]), 3),
            "motivo": [g for g in jogo["generos"] if g in generos_base],
        })
    return resultado


# ---------------- Métricas para os agentes ----------------

def _pct(serie: pd.Series) -> float:
    return round(float(serie.mean()) * 100, 1) if len(serie) else 0.0


def metricas_grupo(df: pd.DataFrame) -> dict:
    """Métricas de um grupo de jogos (usadas pelo Scout e pelo Nexus)."""
    if df.empty:
        return {"total": 0}
    nota = df["positive_ratio"] * 100
    pagos = df.loc[df["price"] > 0, "price"]
    return {
        "total": int(len(df)),
        "avaliacao_media": round(float(nota.mean()), 1),
        "avaliacao_mediana": round(float(nota.median()), 1),
        "pct_bem_avaliados": _pct(df["positive_ratio"] >= 0.8),
        "preco_medio_pagos": round(float(pagos.mean()), 2) if len(pagos) else 0.0,
        "preco_mediano_pagos": round(float(pagos.median()), 2) if len(pagos) else 0.0,
        "faixa_comum_preco": [round(float(pagos.quantile(0.25)), 2), round(float(pagos.quantile(0.75)), 2)] if len(pagos) else [0.0, 0.0],
        "pct_gratuitos": _pct(df["price"] == 0),
        "pct_multiplataforma": _pct(df["n_plataformas"] > 1),
        "ano_min": int(df["release_year"].min()),
        "ano_max": int(df["release_year"].max()),
        "ano_mediano": int(df["release_year"].median()),
    }


def analisar_recomendacoes(base: pd.Series, itens: list[dict]) -> dict:
    """Métricas das recomendações comparadas ao jogo de referência (usadas pelo Nexus)."""
    referencia = jogo_para_dict(base)
    jogos = [i["jogo"] for i in itens]
    if not jogos:
        return {"referencia": referencia, "recomendacoes": [], "metricas": {}}
    notas = [j["avaliacao"] for j in jogos]
    precos = [j["preco"] for j in jogos]
    pagos = [j for j in jogos if j["preco"] > 0]
    custo_beneficio = max(pagos, key=lambda j: j["avaliacao"] / j["preco"]) if pagos else max(jogos, key=lambda j: j["avaliacao"])
    media_nota = sum(notas) / len(notas)
    media_preco = sum(precos) / len(precos)
    return {
        "referencia": referencia,
        "recomendacoes": [
            {
                "nome": i["jogo"]["nome"],
                "avaliacao": i["jogo"]["avaliacao"],
                "preco": i["jogo"]["preco"],
                "ano": i["jogo"]["ano"],
                "similaridade_pct": round(i["score"] * 100),
                "generos_em_comum": i["motivo"],
            }
            for i in itens
        ],
        "metricas": {
            "similaridade_media_pct": round(sum(i["score"] for i in itens) / len(itens) * 100),
            "avaliacao_media_recomendados": round(media_nota, 1),
            "diferenca_avaliacao_vs_referencia": round(media_nota - referencia["avaliacao"], 1),
            "preco_medio_recomendados": round(media_preco, 2),
            "diferenca_preco_vs_referencia": round(media_preco - referencia["preco"], 2),
            "pct_bem_avaliados": round(sum(n >= 80 for n in notas) / len(notas) * 100),
            "mais_parecido": jogos[0]["nome"],
            "mais_bem_avaliado": max(jogos, key=lambda j: j["avaliacao"])["nome"],
            "melhor_custo_beneficio": custo_beneficio["nome"],
        },
    }
