from fastapi import HTTPException

from steam_agent.data import recursos
from steam_agent.data.recursos import Recursos


def exigir_recursos() -> Recursos:
    """503 enquanto o dataset/modelo não carregaram (o front cai para o modo DEMO)."""
    rec = recursos.obter()
    if rec is None:
        st = recursos.status()
        raise HTTPException(503, f"Dataset e modelo ainda não estão prontos ({st['estado']}). {st['detalhe']}".strip())
    return rec
