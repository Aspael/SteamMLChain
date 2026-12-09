"""Ponto de entrada do grafo para o LangGraph CLI/Studio (ver langgraph.json).

    langgraph dev   # abre o Studio com o grafo "steam_agent"

O dataset e o modelo são carregados em segundo plano; as tools esperam até ficarem prontos.
"""

from steam_agent.data import recursos
from steam_agent.orchestrator.grafo import criar_grafo

recursos.iniciar_carregamento()
graph = criar_grafo()
