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
    *    /seguranca/...             administração da segurança dos prompts (X-Admin-Token; ver rotas/seguranca.py)
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from steam_agent.agentes.registro import AGENTES
from steam_agent.api import limite
from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.rotas import chat, jogos, previsao, seguranca
from steam_agent.config.settings import settings
from steam_agent.data import recursos
from steam_agent.data.cotacao import obter_cotacao
from steam_agent.data.recursos import Recursos
from steam_agent.prompts import banco

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Baixa/carrega dataset e modelo em segundo plano: o /health responde na hora.
    if settings.carregar_ao_iniciar:
        recursos.iniciar_carregamento()
    banco.iniciar()  # cria o SQLite da segurança e sincroniza as regras padrão
    yield


_docs = settings.expor_docs
app = FastAPI(
    title="Steam Agent API",
    version="0.2.0",
    lifespan=ciclo_de_vida,
    docs_url="/docs" if _docs else None,
    redoc_url="/redoc" if _docs else None,
    openapi_url="/openapi.json" if _docs else None,
)

_CABECALHOS_SEGURANCA = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-site",
}
_SEM_LIMITE_GERAL = {"/health"}


@app.middleware("http")
async def proteger(request: Request, chamar_rota):
    """Limite geral por IP (todas as rotas, exceto /health) e cabeçalhos de segurança."""
    if request.method != "OPTIONS" and request.url.path not in _SEM_LIMITE_GERAL:
        espera = limite.geral_por_ip.tentar(limite.ip_do_cliente(request))
        if espera is not None:
            resposta = JSONResponse(
                {"detail": "Muitas requisições. Espere um pouco e tente de novo."},
                status_code=429,
                headers={"Retry-After": str(espera)},
            )
        else:
            resposta = await chamar_rota(request)
    else:
        resposta = await chamar_rota(request)
    resposta.headers.update(_CABECALHOS_SEGURANCA)
    return resposta


# CORS: as origens permitidas ficam só no servidor (variáveis CORS_ORIGINS / CORS_ORIGIN_REGEX);
# o front não precisa conhecê-las. Só os métodos e cabeçalhos que o front usa.
# Adicionado por último = roda primeiro, para que até as respostas 429 levem os cabeçalhos de CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    max_age=600,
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
def status_llm(request: Request, forcar: bool = False) -> dict:
    """Faz uma chamada mínima ao LLM para saber se ele responde. O resultado fica em cache por
    10 minutos para o indicador do site não gastar tokens a cada página. `?forcar=true` refaz o
    teste, no máximo 1 vez por minuto por IP (fora disso devolve o cache)."""
    if not settings.llm_configurado():
        return {"modelo": settings.llm_model, "conectado": False, "detalhe": "Modelo de IA não configurado"}
    agora = time.monotonic()
    if forcar and limite.teste_llm_por_ip.tentar(limite.ip_do_cliente(request)) is not None:
        forcar = False
    if not forcar and _teste_llm["resultado"] and agora - _teste_llm["quando"] < _VALIDADE_TESTE_LLM:
        return _teste_llm["resultado"]
    inicio = time.perf_counter()
    try:
        from steam_agent.orchestrator.grafo import criar_llm

        criar_llm().invoke("Responda apenas: ok", max_tokens=5)
        resultado = {"modelo": settings.llm_model, "conectado": True, "ms": round((time.perf_counter() - inicio) * 1000)}
    except Exception as erro:  # noqa: BLE001 - qualquer falha = não conectado
        logging.getLogger(__name__).warning("Teste do LLM falhou: %s", erro)
        resultado = {"modelo": settings.llm_model, "conectado": False, "detalhe": "O modelo de IA não respondeu"}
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
app.include_router(seguranca.router, prefix="/seguranca")
