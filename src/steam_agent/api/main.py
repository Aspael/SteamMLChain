"""Aplicação FastAPI que expõe os agentes, o dataset e o modelo para o frontend.

Local:  uvicorn steam_agent.api.main:app --reload
Render: uvicorn steam_agent.api.main:app --host 0.0.0.0 --port $PORT

Rotas:
    GET  /health                    health check do Render
    GET  /status                    estado do dataset/modelo e do LLM
    GET  /status/llm                testa a conexão com o LLM (chamada mínima, cache de 10 min)
    GET  /agentes                   quem são os agentes
    GET  /sobre                     de onde vêm os dados (quantidade, anos, filtros) e o modelo
    GET  /cotacao                   dólar -> real (AwesomeAPI, reserva Frankfurter), cache de 30 min
    GET  /jogos                     busca no dataset (?busca=&genero=&ordem=&limite=&offset=)
    GET  /jogos/generos             gêneros disponíveis
    GET  /jogos/{app_id}            um jogo
    GET  /jogos/{app_id}/parecidos  recomendações (agente Nexus, sem LLM)
    POST /previsao                  chance de ser bem avaliado (modelo de ML, sem LLM)
    POST /chat/stream               pergunta livre ao orquestrador (LLM), eventos em NDJSON
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from steam_agent.agentes.registro import AGENTES
from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.rotas import chat, jogos, previsao
from steam_agent.config.settings import settings
from steam_agent.data import recursos
from steam_agent.data.cotacao import obter_cotacao
from steam_agent.data.recursos import Recursos

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Baixa/carrega dataset e modelo em segundo plano: o /health responde na hora.
    if settings.carregar_ao_iniciar:
        recursos.iniciar_carregamento()
    yield


app = FastAPI(title="Steam Agent API", version="0.2.0", lifespan=ciclo_de_vida)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """Usado pelo health check do Render."""
    return {"status": "ok"}


@app.get("/status")
def status() -> dict:
    return {
        "dados": recursos.status(),
        "llm": {"modelo": settings.llm_model, "configurado": settings.llm_configurado()},
    }


_teste_llm: dict = {"quando": 0.0, "resultado": None}
_VALIDADE_TESTE_LLM = 600  # segundos


@app.get("/status/llm")
def status_llm(forcar: bool = False) -> dict:
    """Faz uma chamada mínima ao LLM para saber se ele responde. O resultado fica em cache por
    10 minutos (ou até `?forcar=true`) para o indicador do site não gastar tokens a cada página."""
    if not settings.llm_configurado():
        return {"modelo": settings.llm_model, "conectado": False, "detalhe": "Chave do LLM não configurada"}
    agora = time.monotonic()
    if not forcar and _teste_llm["resultado"] and agora - _teste_llm["quando"] < _VALIDADE_TESTE_LLM:
        return _teste_llm["resultado"]
    inicio = time.perf_counter()
    try:
        from steam_agent.orchestrator.grafo import criar_llm

        criar_llm().invoke("Responda apenas: ok", max_tokens=5)
        resultado = {"modelo": settings.llm_model, "conectado": True, "ms": round((time.perf_counter() - inicio) * 1000)}
    except Exception as erro:  # noqa: BLE001 - qualquer falha = não conectado
        logging.getLogger(__name__).warning("Teste do LLM falhou: %s", erro)
        resultado = {"modelo": settings.llm_model, "conectado": False, "detalhe": str(erro)[:300]}
    _teste_llm.update(quando=agora, resultado=resultado)
    return resultado


@app.get("/agentes")
def listar_agentes() -> dict:
    return AGENTES


@app.get("/sobre")
def sobre(rec: Recursos = Depends(exigir_recursos)) -> dict:
    return {"dataset": rec.info_dataset, "modelo": rec.info_modelo}


@app.get("/cotacao")
def cotacao() -> dict:
    valor = obter_cotacao()
    if valor is None:
        raise HTTPException(503, "Nenhuma fonte de cotação respondeu")
    return valor


app.include_router(jogos.router, prefix="/jogos")
app.include_router(previsao.router, prefix="/previsao")
app.include_router(chat.router, prefix="/chat")
