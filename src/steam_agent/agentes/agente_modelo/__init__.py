"""Oráculo: usa o modelo de ML para estimar a chance de um jogo ser bem avaliado."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.tools import modelo


def criar(llm: BaseChatModel):
    return create_agent(llm, modelo.FERRAMENTAS, system_prompt=prompts.MODELO, name="agente_modelo")
