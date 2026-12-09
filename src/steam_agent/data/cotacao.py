"""Cotação do dólar em reais (USD -> BRL), para o front mostrar preços em R$.

Fonte principal: AwesomeAPI (cotação comercial, gratuita, sem chave).
Reserva: Frankfurter (taxas de referência do Banco Central Europeu).
O valor fica em cache por 30 minutos para não depender da fonte a cada requisição.
"""

import json
import logging
import time
import urllib.request
from datetime import datetime, timezone

log = logging.getLogger(__name__)

CACHE_SEGUNDOS = 30 * 60
_cache: dict | None = None


def _baixar_json(url: str) -> dict:
    pedido = urllib.request.Request(url, headers={"User-Agent": "steam-agent-api"})
    with urllib.request.urlopen(pedido, timeout=8) as resposta:
        return json.loads(resposta.read())


def _awesomeapi() -> dict:
    dados = _baixar_json("https://economia.awesomeapi.com.br/json/last/USD-BRL")["USDBRL"]
    momento = datetime.fromtimestamp(int(dados["timestamp"]), tz=timezone.utc)
    return {"usd_brl": round(float(dados["bid"]), 4), "fonte": "AwesomeAPI (comercial)", "atualizado_em": momento.isoformat()}


def _frankfurter() -> dict:
    dados = _baixar_json("https://api.frankfurter.dev/v1/latest?base=USD&symbols=BRL")
    return {"usd_brl": round(float(dados["rates"]["BRL"]), 4), "fonte": "Frankfurter (BCE)", "atualizado_em": dados["date"]}


def obter_cotacao() -> dict | None:
    """Retorna {'usd_brl', 'fonte', 'atualizado_em'} ou None se nenhuma fonte responder (e não houver cache)."""
    global _cache
    if _cache and time.time() - _cache["_obtido"] < CACHE_SEGUNDOS:
        return {k: v for k, v in _cache.items() if not k.startswith("_")}
    for fonte in (_awesomeapi, _frankfurter):
        try:
            _cache = {**fonte(), "_obtido": time.time()}
            return {k: v for k, v in _cache.items() if not k.startswith("_")}
        except Exception as erro:  # noqa: BLE001 - tenta a próxima fonte
            log.warning("Cotação via %s falhou: %s", fonte.__name__, erro)
    # Sem fonte no ar: devolve o último valor conhecido, mesmo vencido.
    return {k: v for k, v in _cache.items() if not k.startswith("_")} if _cache else None
