"""Nexus: recomenda jogos parecidos."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.tools import recomendacao


def criar(llm: BaseChatModel):
    return create_agent(llm, recomendacao.FERRAMENTAS, system_prompt=prompts.RECOMENDACAO, name="agente_recomendacao")
