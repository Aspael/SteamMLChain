"""Tools do agente de recomendação (Nexus): jogos parecidos e análise das métricas deles."""

from langchain_core.tools import tool

from steam_agent.data import catalogo
from steam_agent.orchestrator.eventos import emitir, emitir_metricas, tom_avaliacao
from steam_agent.prompts.isolamento import ferramenta_isolada
from steam_agent.tools import dados, recursos_prontos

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


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def analisar_recomendacoes(nome_jogo: str, limite: int = 6) -> dict:
    """Recomenda jogos parecidos E analisa as métricas deles contra o jogo de referência:
    similaridade, avaliação e preço médios (e a diferença para a referência), % bem avaliados,
    o mais parecido, o mais bem avaliado e o melhor custo-benefício. Prefira esta ferramenta.

    Args:
        nome_jogo: nome do jogo de referência, ex.: "Hades".
        limite: quantas recomendações analisar (máx. 10).
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="analisar_recomendacoes", detalhe=f"referência: {nome_jogo}")
    rec = recursos_prontos()
    base = catalogo.achar_por_nome(rec, nome_jogo)
    if base is None:
        return {"erro": f"Não encontrei '{nome_jogo}' no dataset."}
    analise = catalogo.analisar_recomendacoes(base, catalogo.parecidos(rec, base, min(max(limite, 1), 10)))
    m = analise["metricas"]
    if m:
        dif = m["diferenca_avaliacao_vs_referencia"]
        emitir_metricas(AGENTE, f"Recomendações para {analise['referencia']['nome']}", [
            ("Similaridade média", f"{m['similaridade_media_pct']}%", "neutro"),
            ("Avaliação média", f"{m['avaliacao_media_recomendados']}%", tom_avaliacao(m["avaliacao_media_recomendados"])),
            ("vs. referência", f"{'+' if dif >= 0 else ''}{dif} pp", "bom" if dif >= 0 else "ruim"),
            ("Bem avaliados (80%+)", f"{m['pct_bem_avaliados']}%", "neutro"),
            ("Preço médio", f"US$ {m['preco_medio_recomendados']:.2f}", "neutro"),
            ("Melhor custo-benefício", m["melhor_custo_beneficio"], "bom"),
        ])
    return analise


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def metricas_do_mercado(genero: str = "") -> dict:
    """Métricas do gênero no dataset (avaliação, % bem avaliados, preços), para comparar as
    recomendações com o mercado. Mesmo cálculo que o Scout usa.

    Args:
        genero: gênero (Ação, Aventura, RPG, Estratégia, Simulação, Indie, Casual, Esporte,
            Corrida, Free to Play, MMO, Early Access, Terror, Puzzle) ou vazio para o dataset todo.
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="metricas_do_mercado", detalhe=f"gênero={genero or 'todos'}")
    return dados.calcular_estatisticas(AGENTE, genero)


FERRAMENTAS = [analisar_recomendacoes, buscar_similares, metricas_do_mercado]
