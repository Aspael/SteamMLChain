"""Tools do agente de recomendação (Nexus): jogos parecidos."""

from langchain_core.tools import tool

from steam_agent.data import catalogo
from steam_agent.orchestrator.eventos import emitir
from steam_agent.prompts.isolamento import ferramenta_isolada
from steam_agent.tools import recursos_prontos

AGENTE = "agente_recomendacao"


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def buscar_similares(nome_jogo: str, limite: int = 5) -> dict:
    """Encontra jogos parecidos com um jogo de referência (gêneros/tags em comum, preço e avaliação).

    Args:
        nome_jogo: nome do jogo de referência, ex.: "Hades".
        limite: quantas recomendações retornar (máx. 10).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="buscar_similares", detalhe=f"referência: {nome_jogo}")
    rec = recursos_prontos()
    base = catalogo.achar_por_nome(rec, nome_jogo)
    if base is None:
        return {"erro": f"Não encontrei '{nome_jogo}' no dataset."}
    return {
        "referencia": catalogo.jogo_para_dict(base),
        "recomendacoes": catalogo.parecidos(rec, base, min(max(limite, 1), 10)),
    }


FERRAMENTAS = [buscar_similares]
