"""Dataset + modelo carregados uma vez e compartilhados pela API e pelas tools dos agentes.

O carregamento roda numa thread ao subir a API (o download da release pode levar alguns segundos);
enquanto isso, as rotas que dependem dele respondem 503 e o front usa o modo DEMO.
"""

import gc
import json
import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from steam_agent.config.settings import settings
from steam_agent.data.release import ARQUIVO_DATASET, ARQUIVO_META, ARQUIVO_MODELO, baixar_release

log = logging.getLogger(__name__)

COLUNAS_CATALOGO = ["app_id", "name", "price", "release_year", "mac", "linux", "n_plataformas", "positive_ratio"]


@dataclass
class Recursos:
    catalogo: pd.DataFrame          # uma linha por jogo, só as colunas usadas para exibir/buscar
    flags: np.ndarray               # matriz 0/1 de gêneros e tags (para similaridade)
    colunas_flags: list[str]
    modelo: object                  # pipeline sklearn com predict_proba
    features: list[str]             # ordem exata das features do modelo
    base: pd.Series                 # "jogo típico": mediana de cada feature no dataset
    info_modelo: dict = field(default_factory=dict)
    info_dataset: dict = field(default_factory=dict)


def montar_recursos(df: pd.DataFrame, pacote: dict, meta: dict | None = None) -> Recursos:
    meta = meta or {}
    features = list(pacote["features"])
    colunas_flags = [c for c in df.columns if c.startswith(("genre_", "tag_"))]
    catalogo = df[COLUNAS_CATALOGO + colunas_flags].copy()
    catalogo["nome_busca"] = catalogo["name"].str.lower()
    return Recursos(
        catalogo=catalogo.reset_index(drop=True),
        flags=catalogo[colunas_flags].to_numpy(dtype=np.uint8),
        colunas_flags=colunas_flags,
        modelo=pacote["modelo"],
        features=features,
        base=df[features].median(),
        info_modelo={
            "nome": pacote.get("nome"),
            "versao": pacote.get("versao"),
            "alvo": pacote.get("alvo"),
            "metrica": pacote.get("metrica"),
            "validacao": pacote.get("cv_selecao", {}),
        },
        info_dataset={
            "total": int(len(df)),
            "ano_min": int(df["release_year"].min()),
            "ano_max": int(df["release_year"].max()),
            "pct_bem_avaliados": round(float(df["bem_avaliado"].mean()) * 100, 1) if "bem_avaliado" in df else None,
            "min_avaliacoes": meta.get("parametros", {}).get("MIN_REVIEWS"),
            "limiar_bem_avaliado": meta.get("parametros", {}).get("LIMIAR_ALVO"),
            "filtros": [
                {"filtro": f.get("filtro"), "removidos": f.get("removidos"), "restantes": f.get("restantes")}
                for f in meta.get("filtros", [])
            ],
            "release": f"{settings.release_repo}@{settings.release_tag}",
        },
    )


def carregar_da_pasta(pasta: Path) -> Recursos:
    # float32 nas colunas numéricas: metade da memória (importante no plano gratuito do Render, 512 MB).
    colunas = pd.read_csv(pasta / ARQUIVO_DATASET, nrows=0).columns
    tipos = {c: "float32" for c in colunas if c not in ("app_id", "name")}
    df = pd.read_csv(pasta / ARQUIVO_DATASET, dtype=tipos)
    pacote = joblib.load(pasta / ARQUIVO_MODELO)
    arquivo_meta = pasta / ARQUIVO_META
    meta = json.loads(arquivo_meta.read_text(encoding="utf-8")) if arquivo_meta.exists() else {}
    rec = montar_recursos(df, pacote, meta)
    del df
    gc.collect()
    return rec


# ---------- estado global ----------
_recursos: Recursos | None = None
_status = {"estado": "parado", "detalhe": ""}
_pronto = threading.Event()
_trava = threading.Lock()


def definir(recursos: Recursos) -> None:
    """Injeta recursos prontos (usado nos testes)."""
    global _recursos
    _recursos = recursos
    _status.update(estado="pronto", detalhe=f"{len(recursos.catalogo)} jogos")
    _pronto.set()


def _carregar() -> None:
    try:
        _status.update(estado="baixando", detalhe="baixando dataset e modelo da release")
        pasta = baixar_release()
        _status.update(estado="carregando", detalhe="lendo dataset e modelo")
        definir(carregar_da_pasta(pasta))
        log.info("Recursos prontos: %s", _status["detalhe"])
    except Exception as erro:  # noqa: BLE001 - qualquer falha vira status de erro para a API
        log.exception("Falha ao carregar recursos")
        _status.update(estado="erro", detalhe=str(erro))


def iniciar_carregamento() -> None:
    with _trava:
        if _status["estado"] in ("baixando", "carregando", "pronto"):
            return
        _status.update(estado="baixando", detalhe="")
    threading.Thread(target=_carregar, name="carregar-recursos", daemon=True).start()


def status() -> dict:
    return dict(_status)


def obter(espera: float = 0) -> Recursos | None:
    """Retorna os recursos se estiverem prontos (opcionalmente esperando até `espera` segundos)."""
    if espera:
        _pronto.wait(espera)
    return _recursos
