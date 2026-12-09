"""Scout: analista de dados (busca e estatísticas do dataset)."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

from steam_agent import prompts
from steam_agent.tools import dados


def criar(llm: BaseChatModel):
    return create_agent(llm, dados.FERRAMENTAS, system_prompt=prompts.DADOS, name="agente_dados")
