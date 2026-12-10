"""Tools do agente do modelo (Oráculo): previsão com o modelo campeão de ML."""

from langchain_core.tools import tool

from steam_agent.data.previsao import DescricaoJogo, prever
from steam_agent.orchestrator.eventos import emitir, emitir_metricas
from steam_agent.prompts.isolamento import ferramenta_isolada
from steam_agent.tools import recursos_prontos

AGENTE = "agente_modelo"


@tool
@ferramenta_isolada  # saída limpa, checada (injeção indireta) e marcada como dado
def prever_bem_avaliado(
    generos: list[str],
    preco: float = 9.99,
    plataformas: list[str] | None = None,
    ano: int = 2025,
    idade_minima: int = 0,
    conquistas: int = 0,
    multiplayer: bool = False,
) -> dict:
    """Estima a probabilidade de um jogo ser bem avaliado na Steam (>= 80% de avaliações positivas)
    usando o modelo campeão (Random Forest). Retorna também os fatores que mais pesaram.

    Args:
        generos: lista de gêneros (Ação, Aventura, RPG, Estratégia, Simulação, Indie, Casual, Esporte,
            Corrida, Free to Play, MMO, Early Access, Terror, Puzzle).
        preco: preço em dólares (0 = gratuito).
        plataformas: lista com win, mac e/ou linux.
        ano: ano de lançamento.
        idade_minima: classificação etária (0 = livre).
        conquistas: quantidade de conquistas (achievements).
        multiplayer: se tem modo multiplayer.
    """
    emitir("ferramenta", agente=AGENTE, ferramenta="prever_bem_avaliado",
           detalhe=f"{', '.join(generos) or 'sem gênero'} · US$ {preco:.2f}")
    d = DescricaoJogo(generos, plataformas or ["win"], preco, ano, idade_minima, conquistas, multiplayer)
    resultado = prever(recursos_prontos(), d)
    resultado.pop("passos", None)
    chance = round(resultado["probabilidade"] * 100)
    fatores = sorted(resultado.get("fatores", []), key=lambda f: f["valor"])
    itens = [("Chance de ser bem avaliado", f"{chance}%", "bom" if chance >= 70 else "ruim" if chance < 50 else "neutro")]
    if fatores and fatores[-1]["valor"] > 0:
        itens.append(("Mais ajudou", f"{fatores[-1]['nome']} (+{fatores[-1]['valor']:.1f} pp)", "bom"))
    if fatores and fatores[0]["valor"] < 0:
        itens.append(("Mais atrapalhou", f"{fatores[0]['nome']} ({fatores[0]['valor']:.1f} pp)", "ruim"))
    emitir_metricas(AGENTE, f"Previsão: {', '.join(generos) or 'jogo'} · US$ {preco:.2f}", itens)
    return resultado


FERRAMENTAS = [prever_bem_avaliado]
