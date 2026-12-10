"""Nexus: recomenda jogos parecidos e analisa métricas (inclusive as levantadas pelo Scout)."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.tools import recomendacao


def criar(llm: BaseChatModel):
    return create_agent(llm, recomendacao.FERRAMENTAS, system_prompt=prompts.RECOMENDACAO, name="agente_recomendacao")


def criar_analista(llm: BaseChatModel):
    """Nexus no papel de analista de métricas: apoia o Scout lendo os números e concluindo."""
    return create_agent(
        llm,
        [recomendacao.metricas_do_mercado, recomendacao.analisar_recomendacoes],
        system_prompt=prompts.ANALISE_METRICAS,
        name="agente_recomendacao_analise",
    )
