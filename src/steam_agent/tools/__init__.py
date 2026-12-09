"""Ferramentas (LangChain tools) que os agentes usam. Todas leem o dataset/modelo de `data.recursos`."""

from steam_agent.data import recursos


class RecursosIndisponiveis(RuntimeError):
    pass


def recursos_prontos():
    rec = recursos.obter(espera=60)
    if rec is None:
        raise RecursosIndisponiveis(f"Dataset e modelo ainda não carregaram ({recursos.status()['estado']}).")
    return rec
