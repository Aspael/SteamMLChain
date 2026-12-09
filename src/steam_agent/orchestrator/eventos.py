"""Canal de eventos do orquestrador -> front-end.

As tools e os agentes chamam `emitir(...)`; a rota /chat/stream define quem recebe (uma fila)
e transmite cada evento como uma linha JSON. Formato (o mesmo que o front espera):

    {"tipo": "agente_inicio", "agente": "agente_dados", "detalhe": "..."}
    {"tipo": "roteamento", "agente": "agente_supervisor", "destino": "agente_dados", "detalhe": "..."}
    {"tipo": "ferramenta", "agente": "agente_dados", "ferramenta": "buscar_jogos", "detalhe": "..."}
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
