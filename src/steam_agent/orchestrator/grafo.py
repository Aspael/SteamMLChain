"""Monta o grafo LangGraph do orquestrador e executa uma pergunta emitindo os eventos."""

from collections.abc import Callable
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from steam_agent.agentes.agente_supervisor import SUPERVISOR, criar_supervisor
from steam_agent.config.settings import settings
from steam_agent.orchestrator.eventos import definir_emissor, emitir, resetar_emissor


def criar_llm() -> BaseChatModel:
    extras = {}
    if settings.llm_temperature is not None:
        extras["temperature"] = settings.llm_temperature
    if settings.llm_base_url:
        extras["base_url"] = settings.llm_base_url
    if settings.llm_api_key:
        extras["api_key"] = settings.llm_api_key
    return init_chat_model(settings.llm_model, **extras)


def criar_grafo(llm: BaseChatModel | None = None):
    return criar_supervisor(llm or criar_llm())


@lru_cache(maxsize=1)
def obter_grafo():
    return criar_grafo()


def executar_pergunta(pergunta: str, emissor: Callable[[dict], None], grafo=None) -> str:
    """Roda a pergunta no grafo, mandando cada passo para `emissor`. Retorna a resposta final."""
    token = definir_emissor(emissor)
    try:
        emitir("agente_inicio", agente=SUPERVISOR, detalhe="Analisando a pergunta")
        resultado = (grafo or obter_grafo()).invoke({"messages": [{"role": "user", "content": pergunta}]})
        texto = resultado["messages"][-1].text
        emitir("agente_fim", agente=SUPERVISOR, detalhe="Resposta consolidada")
        emitir("resposta", texto=texto)
        return texto
    except Exception as erro:
        emitir("erro", detalhe=str(erro))
        raise
    finally:
        resetar_emissor(token)
