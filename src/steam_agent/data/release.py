"""Download dos arquivos da release ML-STEAMCOST (dataset + modelo campeão)."""

import logging
import shutil
import urllib.request
from pathlib import Path

from steam_agent.config.settings import settings

log = logging.getLogger(__name__)

ARQUIVO_DATASET = "games_features.csv"
ARQUIVO_META = "games_features_meta.json"
ARQUIVO_MODELO = "modelocampeao1.joblib"
ARQUIVOS = (ARQUIVO_DATASET, ARQUIVO_META, ARQUIVO_MODELO)


def url_do_arquivo(nome: str) -> str:
    return f"https://github.com/{settings.release_repo}/releases/download/{settings.release_tag}/{nome}"


def baixar_release(pasta: Path | None = None) -> Path:
    """Baixa os arquivos que ainda não existem na pasta. Retorna a pasta."""
    pasta = Path(pasta or settings.data_dir)
    pasta.mkdir(parents=True, exist_ok=True)
    for nome in ARQUIVOS:
        destino = pasta / nome
        if destino.exists():
            continue
        parcial = destino.with_suffix(destino.suffix + ".part")
        log.info("Baixando %s ...", nome)
        with urllib.request.urlopen(url_do_arquivo(nome), timeout=120) as resposta, open(parcial, "wb") as saida:
            shutil.copyfileobj(resposta, saida, length=1024 * 1024)
        parcial.replace(destino)
        log.info("%s pronto (%.1f MB)", nome, destino.stat().st_size / 1e6)
    return pasta
