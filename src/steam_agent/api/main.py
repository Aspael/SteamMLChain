"""Aplicação FastAPI que expõe os agentes, o dataset e o modelo para o frontend.

Local:  uvicorn steam_agent.api.main:app --reload
Render: uvicorn steam_agent.api.main:app --host 0.0.0.0 --port $PORT

Rotas:
    GET  /health                    health check do Render
    GET  /status                    estado do dataset/modelo e do LLM
    GET  /agentes                   quem são os agentes
    GET  /jogos                     busca no dataset (?busca=&genero=&ordem=&limite=&offset=)
    GET  /jogos/generos             gêneros disponíveis
    GET  /jogos/{app_id}            um jogo
    GET  /jogos/{app_id}/parecidos  recomendações (agente Nexus, sem LLM)
    POST /previsao                  chance de ser bem avaliado (modelo de ML, sem LLM)
    POST /chat/stream               pergunta livre ao orquestrador (LLM), eventos em NDJSON
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from steam_agent.agentes.registro import AGENTES
from steam_agent.api.rotas import chat, jogos, previsao
from steam_agent.config.settings import settings
from steam_agent.data import recursos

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


@app.get("/agentes")
def listar_agentes() -> dict:
    return AGENTES


app.include_router(jogos.router, prefix="/jogos")
app.include_router(previsao.router, prefix="/previsao")
app.include_router(chat.router, prefix="/chat")
