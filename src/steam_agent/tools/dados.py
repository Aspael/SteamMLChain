"""Tools do agente de dados (Scout): busca e métricas do dataset."""

from langchain_core.tools import tool

from steam_agent.data import catalogo
from steam_agent.orchestrator.eventos import emitir, emitir_metricas, tom_avaliacao
from steam_agent.prompts.isolamento import ferramenta_isolada
from steam_agent.tools import recursos_prontos

AGENTE = "agente_dados"


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def buscar_jogos(termo: str = "", genero: str = "", ordem: str = "avaliacao", limite: int = 5) -> dict:
    """Busca jogos no dataset da Steam e devolve a lista com as métricas do grupo encontrado.

    Args:
        termo: parte do nome do jogo (vazio = todos).
        genero: um destes: Ação, Aventura, RPG, Estratégia, Simulação, Indie, Casual, Esporte,
            Corrida, Free to Play, MMO, Early Access, Terror, Puzzle (vazio = todos).
        ordem: avaliacao, menor_preco, maior_preco, recentes ou nome.
        limite: quantos jogos retornar (máx. 10).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="buscar_jogos",
           detalhe=f"termo={termo or '-'} · gênero={genero or 'todos'} · ordem={ordem}")
    rec = recursos_prontos()
    resultado = catalogo.buscar(rec, termo, genero, ordem, min(max(limite, 1), 10))
    metricas = catalogo.metricas_grupo(catalogo.filtrar(rec, termo, genero))
    if metricas["total"]:
        emitir_metricas(AGENTE, f"Busca: {genero or termo or 'todos os jogos'}", [
            ("Jogos encontrados", f"{metricas['total']:,}".replace(",", "."), "neutro"),
            ("Avaliação média", f"{metricas['avaliacao_media']}%", tom_avaliacao(metricas["avaliacao_media"])),
            ("Bem avaliados (80%+)", f"{metricas['pct_bem_avaliados']}%", "neutro"),
            ("Preço médio (pagos)", f"US$ {metricas['preco_medio_pagos']:.2f}", "neutro"),
        ])
    return {"total_encontrado": resultado["total"], "metricas_do_grupo": metricas, "jogos": resultado["jogos"]}


def calcular_estatisticas(agente: str, genero: str = "", termo: str = "") -> dict:
    """Métricas de um grupo comparadas ao dataset inteiro (usada pelo Scout e pelo Nexus)."""
    rec = recursos_prontos()
    metricas = catalogo.metricas_grupo(catalogo.filtrar(rec, termo, genero))
    geral = catalogo.metricas_grupo(rec.catalogo)
    if metricas["total"]:
        diferenca = round(metricas["avaliacao_media"] - geral["avaliacao_media"], 1)
        emitir_metricas(agente, f"Métricas: {genero or termo or 'dataset inteiro'}", [
            ("Jogos", f"{metricas['total']:,}".replace(",", "."), "neutro"),
            ("Avaliação média", f"{metricas['avaliacao_media']}%", tom_avaliacao(metricas["avaliacao_media"])),
            ("vs. dataset", f"{'+' if diferenca >= 0 else ''}{diferenca} pp", "bom" if diferenca > 0 else "ruim" if diferenca < 0 else "neutro"),
            ("Bem avaliados (80%+)", f"{metricas['pct_bem_avaliados']}%", "neutro"),
            ("Preço mediano (pagos)", f"US$ {metricas['preco_mediano_pagos']:.2f}", "neutro"),
            ("Faixa comum de preço", f"US$ {metricas['faixa_comum_preco'][0]:.2f} a {metricas['faixa_comum_preco'][1]:.2f}", "neutro"),
            ("Gratuitos", f"{metricas['pct_gratuitos']}%", "neutro"),
            ("Lançamentos", f"{metricas['ano_min']} a {metricas['ano_max']}", "neutro"),
        ])
    return {"grupo": metricas, "dataset_inteiro": geral if genero or termo else None}


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def estatisticas(genero: str = "", termo: str = "") -> dict:
    """Métricas de um grupo de jogos: quantidade, avaliação média e mediana, % bem avaliados
    (80%+ positivas), preço médio/mediano e faixa comum de preço (só pagos), % gratuitos,
    % multiplataforma e anos de lançamento, comparadas ao dataset inteiro.

    Args:
        genero: gênero para filtrar (mesma lista de buscar_jogos) ou vazio para o dataset todo.
        termo: parte do nome para filtrar (opcional).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="estatisticas", detalhe=f"gênero={genero or 'todos'}")
    return calcular_estatisticas(AGENTE, genero, termo)


FERRAMENTAS = [buscar_jogos, estatisticas]
