"""Canal de eventos do orquestrador -> front-end.

As tools e os agentes chamam `emitir(...)`; a rota /chat/stream define quem recebe (uma fila)
e transmite cada evento como uma linha JSON. Formato (o mesmo que o front espera):

    {"tipo": "plano", "agente": "agente_supervisor", "entendimento": "...", "analise_cruzada": true,
     "tarefas": [{"agente": "agente_dados", "funcao": "...", "tarefa": "...", "motivo": "..."}]}
    {"tipo": "agente_inicio", "agente": "agente_dados", "detalhe": "..."}
    {"tipo": "roteamento", "agente": "agente_supervisor", "destino": "agente_dados", "detalhe": "..."}
    {"tipo": "ferramenta", "agente": "agente_dados", "ferramenta": "buscar_jogos", "detalhe": "..."}
    {"tipo": "metricas", "agente": "agente_dados", "titulo": "...",
     "itens": [{"rotulo": "Avaliação média", "valor": "82.3%", "tom": "bom" | "ruim" | "neutro"}]}
    {"tipo": "agente_fim", "agente": "agente_dados", "detalhe": "..."}
    {"tipo": "resposta", "texto": "..."}
    {"tipo": "erro", "detalhe": "..."}
"""

from collections.abc import Callable
from contextvars import ContextVar

_emissor: ContextVar[Callable[[dict], None] | None] = ContextVar("emissor_eventos", default=None)


def definir_emissor(funcao: Callable[[dict], None] | None):
    return _emissor.set(funcao)


def resetar_emissor(token) -> None:
    _emissor.reset(token)


def emitir(tipo: str, **dados) -> None:
    funcao = _emissor.get()
    if funcao is not None:
        funcao({"tipo": tipo, **dados})


def emitir_metricas(agente: str, titulo: str, itens: list[tuple[str, str, str]]) -> None:
    """Cartões de métricas para o front. itens: (rótulo, valor já formatado, tom: bom/ruim/neutro)."""
    emitir("metricas", agente=agente, titulo=titulo,
           itens=[{"rotulo": r, "valor": v, "tom": t} for r, v, t in itens])


def tom_avaliacao(nota: float) -> str:
    return "bom" if nota >= 80 else "ruim" if nota < 70 else "neutro"
