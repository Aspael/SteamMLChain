"""Monta o grafo LangGraph do orquestrador e executa uma pergunta emitindo os eventos."""

import logging
from collections.abc import Callable
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.agentes.agente_supervisor import SUPERVISOR, criar_supervisor
from steam_agent.config.settings import settings
from steam_agent.orchestrator.eventos import definir_emissor, emitir, resetar_emissor
from steam_agent.prompts import isolamento, validacao

log = logging.getLogger(__name__)
_PROMPTS = [prompts.SUPERVISOR, prompts.DADOS, prompts.MODELO, prompts.RECOMENDACAO]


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


def executar_pergunta(
    pergunta: str,
    emissor: Callable[[dict], None],
    grafo=None,
    contexto: str = "",
    ip: str | None = None,
) -> str:
    """Roda a pergunta no grafo, mandando cada passo para `emissor`. Retorna a resposta final.

    Camadas: validação de entrada (sanitizador + detector) -> isolamento de contexto ->
    LLM (ferramentas com dados isolados) -> validação de saída. Tudo registrado no SQLite.
    """
    token = definir_emissor(emissor)
    token_sessao = isolamento.abrir_sessao(ip)
    sessao = isolamento.sessao_atual()
    try:
        emitir("agente_inicio", agente=SUPERVISOR, detalhe="Analisando a pergunta")
        entrada = validacao.validar_entrada(pergunta, contexto)
        validacao.registrar(entrada, sessao)
        if not entrada.aprovado:
            # Barrada antes do LLM: não gasta tokens.
            log.info("Entrada bloqueada (%s): %s", sessao.id, entrada.regras)
            texto = entrada.texto
        else:
            mensagem = isolamento.montar_mensagem(entrada.texto, entrada.contexto)
            bruto = (grafo or obter_grafo()).invoke({"messages": [{"role": "user", "content": mensagem}]})
            saida = validacao.validar_saida(bruto["messages"][-1].text, _PROMPTS, prompts.CANARIO)
            validacao.registrar(saida, sessao)
            if not saida.aprovado:
                log.warning("Resposta bloqueada (%s): %s", sessao.id, saida.regras)
            texto = saida.texto
        emitir("agente_fim", agente=SUPERVISOR, detalhe="Resposta consolidada")
        emitir("resposta", texto=texto)
        return texto
    except Exception:
        # O erro real fica só no log do servidor (pode conter URL, modelo ou detalhes da API).
        log.exception("Falha ao executar a pergunta (%s)", sessao.id)
        emitir("erro", detalhe="Os agentes não conseguiram responder agora. Tente de novo em instantes.")
        raise
    finally:
        isolamento.fechar_sessao(token_sessao)
        resetar_emissor(token)
