"""Tools do agente de dados (Scout): busca e estatísticas no dataset."""

from langchain_core.tools import tool

from steam_agent.data import catalogo
from steam_agent.orchestrator.eventos import emitir
from steam_agent.prompts.isolamento import ferramenta_isolada
from steam_agent.tools import recursos_prontos

AGENTE = "agente_dados"


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def buscar_jogos(termo: str = "", genero: str = "", ordem: str = "avaliacao", limite: int = 5) -> dict:
    """Busca jogos no dataset da Steam.

    Args:
        termo: parte do nome do jogo (vazio = todos).
        genero: um destes: Ação, Aventura, RPG, Estratégia, Simulação, Indie, Casual, Esporte,
            Corrida, Free to Play, MMO, Early Access, Terror, Puzzle (vazio = todos).
        ordem: avaliacao, menor_preco, maior_preco, recentes ou nome.
        limite: quantos jogos retornar (máx. 10).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="buscar_jogos",
           detalhe=f"termo={termo or '-'} · gênero={genero or 'todos'} · ordem={ordem}")
    resultado = catalogo.buscar(recursos_prontos(), termo, genero, ordem, min(max(limite, 1), 10))
    return {"total_encontrado": resultado["total"], "jogos": resultado["jogos"]}


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def estatisticas(genero: str = "", termo: str = "") -> dict:
    """Resumo estatístico de um grupo de jogos: quantidade, preço médio (só pagos),
    avaliação média (% de avaliações positivas) e quantos são gratuitos.

    Args:
        genero: gênero para filtrar (mesma lista de buscar_jogos) ou vazio para o dataset todo.
        termo: parte do nome para filtrar (opcional).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="estatisticas", detalhe=f"gênero={genero or 'todos'}")
    rec = recursos_prontos()
    return catalogo.resumo(catalogo.filtrar(rec, termo, genero))


FERRAMENTAS = [buscar_jogos, estatisticas]
