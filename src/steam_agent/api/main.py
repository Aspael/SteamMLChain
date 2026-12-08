"""Aplicação FastAPI que expõe os agentes para o frontend.

Local:  uvicorn steam_agent.api.main:app --reload
Render: uvicorn steam_agent.api.main:app --host 0.0.0.0 --port $PORT
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from steam_agent.config.settings import settings

app = FastAPI(title="Steam Agent API", version="0.1.0")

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


# As rotas de chat, jogos e previsão entram aqui quando forem criadas em api/rotas/:
# from steam_agent.api.rotas import chat
# app.include_router(chat.router, prefix="/chat")
