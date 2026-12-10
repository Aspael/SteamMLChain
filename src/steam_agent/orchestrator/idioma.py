"""Idioma da resposta dos agentes (português ou inglês), escolhido no site.

O idioma vale para a pergunta em andamento (ContextVar, como o emissor de eventos): os dados,
as ferramentas e os prompts continuam em português; só o que chega ao usuário muda de idioma.
"""

from contextvars import ContextVar
from typing import Literal

Idioma = Literal["pt", "en"]

_idioma: ContextVar[Idioma] = ContextVar("idioma_resposta", default="pt")


def definir_idioma(idioma: Idioma):
    return _idioma.set(idioma if idioma in ("pt", "en") else "pt")


def resetar_idioma(token) -> None:
    _idioma.reset(token)


def idioma_atual() -> Idioma:
    return _idioma.get()


def instrucao() -> str:
    """Texto do servidor anexado à mensagem (fora dos blocos isolados) quando a resposta é em inglês."""
    if idioma_atual() != "en":
        return ""
    return ("[Instrução do servidor: o usuário está usando o site em inglês. Escreva o plano e a resposta "
            "final em inglês (English). Os dados e as ferramentas continuam em português: traduza os "
            "termos ao responder, mas mantenha os nomes dos jogos e dos agentes.]")


# Rodapé "quem trabalhou nesta resposta" e textos fixos do supervisor, em cada idioma.
_TEXTOS = {
    "pt": {
        "titulo_rodape": "Quem trabalhou nesta resposta",
        "atlas": "entendeu a pergunta e distribuiu as tarefas.",
        "falhou": " (falhou)",
        "analise_papel": "Análise de métricas",
        "analise": "conferiu os números do Scout e tirou as conclusões.",
        "sem_tarefas": ("Posso ajudar com jogos da Steam: dados e métricas (Scout), previsões do modelo "
                        "(Oráculo) e recomendações (Nexus). O que você quer saber?"),
    },
    "en": {
        "titulo_rodape": "Who worked on this answer",
        "atlas": "understood the question and assigned the tasks.",
        "falhou": " (failed)",
        "analise_papel": "Metrics analysis",
        "analise": "checked Scout's numbers and drew the conclusions.",
        "sem_tarefas": ("I can help with Steam games: data and metrics (Scout), model predictions "
                        "(Oráculo) and recommendations (Nexus). What would you like to know?"),
    },
}

# Papel e função de cada agente em inglês (em português, vêm de agentes/registro.py).
_AGENTES_EN = {
    "agente_supervisor": ("Supervisor", "Understands the question, builds the plan, assigns the tasks and merges everything into the final answer."),
    "agente_dados": ("Data analyst", "Searches the Steam dataset: finds games, filters them and computes the metrics (rating, price, % well rated)."),
    "agente_modelo": ("ML model", "Uses the champion model (Random Forest) to estimate the chance of a game being well rated."),
    "agente_recomendacao": ("Recommendations and metrics", "Suggests similar games, analyzes the recommendation metrics and helps Scout interpret the numbers."),
}


def texto(chave: str) -> str:
    return _TEXTOS[idioma_atual()][chave]


def papel_e_funcao(agente_id: str, info: dict) -> tuple[str, str]:
    """(papel, função) do agente no idioma atual."""
    if idioma_atual() == "en" and agente_id in _AGENTES_EN:
        return _AGENTES_EN[agente_id]
    return info["papel"], info["funcao"]
