"""Supervisor (Atlas): um agente cujas ferramentas são os outros agentes ("agents as tools").

Cada ferramenta `acionar_*` emite os eventos de roteamento/início/fim para o painel do
orquestrador no front e roda o agente especialista com a tarefa que o supervisor escreveu.
"""

import logging

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool

from steam_agent import prompts
from steam_agent.agentes import agente_dados, agente_modelo, agente_recomendacao
from steam_agent.orchestrator.eventos import emitir
from steam_agent.prompts.isolamento import isolar_dados

SUPERVISOR = "agente_supervisor"


def _delegar(agente, agente_id: str, tarefa: str, motivo: str) -> str:
    emitir("roteamento", agente=SUPERVISOR, destino=agente_id, detalhe=motivo)
    emitir("agente_inicio", agente=agente_id, detalhe=tarefa[:160])
    try:
        resultado = agente.invoke({"messages": [{"role": "user", "content": tarefa}]})
        resposta = resultado["messages"][-1].text
    except Exception:
        logging.getLogger(__name__).exception("Agente %s falhou", agente_id)
        emitir("agente_fim", agente=agente_id, detalhe="falhou")
        return "O agente falhou ao executar a tarefa."
    emitir("agente_fim", agente=agente_id, detalhe="resposta enviada ao supervisor")
    # O sub-agente leu dados externos: a resposta dele volta ao supervisor isolada, como dado.
    return isolar_dados(agente_id, resposta)


def criar_supervisor(llm: BaseChatModel):
    scout = agente_dados.criar(llm)
    oraculo = agente_modelo.criar(llm)
    nexus = agente_recomendacao.criar(llm)

    @tool
    def acionar_dados(tarefa: str) -> str:
        """Aciona o Scout (dados) para buscar jogos ou calcular estatísticas do dataset.

        Args:
            tarefa: o que o Scout deve descobrir, com todos os detalhes da pergunta.
        """
        return _delegar(scout, "agente_dados", tarefa, "Pergunta sobre o dataset")

    @tool
    def acionar_modelo(tarefa: str) -> str:
        """Aciona o Oráculo (modelo de ML) para estimar a chance de um jogo ser bem avaliado.

        Args:
            tarefa: descrição do jogo (gêneros, preço, plataformas, ano, conquistas, multiplayer...).
        """
        return _delegar(oraculo, "agente_modelo", tarefa, "Pedido de previsão")

    @tool
    def acionar_recomendacao(tarefa: str) -> str:
        """Aciona o Nexus (recomendação) para indicar jogos parecidos com um jogo citado.

        Args:
            tarefa: o jogo de referência e o que a pessoa procura.
        """
        return _delegar(nexus, "agente_recomendacao", tarefa, "Pedido de recomendação")

    return create_agent(
        llm,
        [acionar_dados, acionar_modelo, acionar_recomendacao],
        system_prompt=prompts.SUPERVISOR,
        name=SUPERVISOR,
    )
