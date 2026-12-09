"""Fluxo completo do orquestrador com um LLM falso (sem chamar API externa)."""

from steam_agent.orchestrator.grafo import executar_pergunta


def test_supervisor_delega_e_emite_eventos(rec, grafo_falso):
    eventos = []
    resposta = executar_pergunta("Quais RPGs?", eventos.append, grafo=grafo_falso)

    assert resposta == "Resposta final do Atlas"
    tipos = [(e["tipo"], e.get("agente"), e.get("destino") or e.get("ferramenta")) for e in eventos]
    assert tipos == [
        ("agente_inicio", "agente_supervisor", None),
        ("roteamento", "agente_supervisor", "agente_dados"),
        ("agente_inicio", "agente_dados", None),
        ("ferramenta", "agente_dados", "buscar_jogos"),
        ("agente_fim", "agente_dados", None),
        ("agente_fim", "agente_supervisor", None),
        ("resposta", None, None),
    ]
