"""Monta o grafo LangGraph do orquestrador e executa uma pergunta emitindo os eventos."""

import logging
import time
from collections.abc import Callable
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.agentes.agente_supervisor import SUPERVISOR, criar_supervisor
from steam_agent.config.settings import settings
from steam_agent.orchestrator import envelope, idioma
from steam_agent.orchestrator.eventos import definir_emissor, emitir, resetar_emissor
from steam_agent.prompts import isolamento, validacao

log = logging.getLogger(__name__)
_PROMPTS = prompts.TODOS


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
    idioma_resposta: idioma.Idioma = "pt",
) -> str:
    """Roda a pergunta no grafo, mandando cada passo para `emissor`. Retorna a resposta final.

    Camadas: validação de entrada (sanitizador + detector) -> isolamento de contexto ->
    LLM (ferramentas com dados isolados) -> validação de saída. Tudo registrado no SQLite.
    """
    token = definir_emissor(emissor)
    token_idioma = idioma.definir_idioma(idioma_resposta)
    token_sessao = isolamento.abrir_sessao(ip)
    token_conversa = envelope.abrir_conversa()
    sessao = isolamento.sessao_atual()
    inicio = time.perf_counter()
    try:
        emitir("agente_inicio", agente=SUPERVISOR, detalhe="Planejando quem da equipe vai trabalhar")
        entrada = validacao.validar_entrada(pergunta, contexto)
        validacao.registrar(entrada, sessao)
        env_pergunta = envelope.enviar(
            "usuario", SUPERVISOR, "pergunta", entrada.texto if entrada.aprovado else pergunta,
            usa_modelo=False, status="ok" if entrada.aprovado else "bloqueado",
            com_contexto_da_tela=bool(contexto.strip()), validacao=entrada.acao)
        if not entrada.aprovado:
            # Barrada antes do LLM: não gasta tokens.
            log.info("Entrada bloqueada (%s): %s", sessao.id, entrada.regras)
            texto = entrada.texto
            envelope.enviar(SUPERVISOR, "usuario", "resposta", texto, responde_a=env_pergunta.id,
                            usa_modelo=False, inicio=inicio, status="bloqueado")
        else:
            mensagem = isolamento.montar_mensagem(entrada.texto, entrada.contexto)
            if instrucao := idioma.instrucao():
                mensagem += "\n\n" + instrucao
            bruto = (grafo or obter_grafo()).invoke({"messages": [{"role": "user", "content": mensagem}]})
            final = bruto["messages"][-1]
            saida = validacao.validar_saida(final.text, _PROMPTS, prompts.CANARIO)
            validacao.registrar(saida, sessao)
            if not saida.aprovado:
                log.warning("Resposta bloqueada (%s): %s", sessao.id, saida.regras)
            texto = saida.texto
            meta = getattr(final, "response_metadata", None) or {}
            envelope.enviar(SUPERVISOR, "usuario", "resposta", texto, responde_a=env_pergunta.id, inicio=inicio,
                            status="ok" if saida.aprovado else "bloqueado",
                            tokens=envelope.somar_tokens([final]), validacao=saida.acao,
                            baseado_em=meta.get("baseado_em") or None)
        emitir("agente_fim", agente=SUPERVISOR, detalhe="Resposta consolidada")
        emitir("resposta", texto=texto)
        return texto
    except Exception:
        # O erro real fica só no log do servidor (pode conter URL, modelo ou detalhes da API).
        log.exception("Falha ao executar a pergunta (%s)", sessao.id)
        emitir("erro", detalhe="Os agentes não conseguiram responder agora. Tente de novo em instantes.")
        raise
    finally:
        envelope.fechar_conversa(token_conversa)
        isolamento.fechar_sessao(token_sessao)
        idioma.resetar_idioma(token_idioma)
        resetar_emissor(token)
