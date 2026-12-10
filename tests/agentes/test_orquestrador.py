"""Fluxo completo do orquestrador (grafo LangGraph) com um LLM falso, sem chamar API externa."""

from langchain_core.messages import AIMessage

from steam_agent.agentes.agente_supervisor import _ler_plano
from steam_agent.orchestrator.grafo import criar_grafo, executar_pergunta


def _tipos(eventos):
    return [(e["tipo"], e.get("agente"), e.get("destino") or e.get("ferramenta")) for e in eventos]


def test_supervisor_planeja_delega_e_consolida(rec, grafo_falso):
    eventos = []
    resposta = executar_pergunta("Quais RPGs?", eventos.append, grafo=grafo_falso)

    assert resposta.startswith("Resposta final do Atlas")
    assert "Quem trabalhou nesta resposta" in resposta and "**Scout**" in resposta
    assert _tipos(eventos) == [
        ("agente_inicio", "agente_supervisor", None),
        ("ferramenta", "agente_supervisor", "definir_plano"),
        ("plano", "agente_supervisor", None),
        ("roteamento", "agente_supervisor", "agente_dados"),
        ("agente_inicio", "agente_dados", None),
        ("ferramenta", "agente_dados", "buscar_jogos"),
        ("metricas", "agente_dados", None),
        ("agente_fim", "agente_dados", None),
        ("ferramenta", "agente_supervisor", "consolidar"),
        ("agente_fim", "agente_supervisor", None),
        ("resposta", None, None),
    ]
    plano = next(e for e in eventos if e["tipo"] == "plano")
    assert plano["tarefas"][0]["nome"] == "Scout" and plano["tarefas"][0]["funcao"]


def test_nexus_analisa_metricas_do_scout(rec):
    from tests.conftest import LLMFalso

    roteiro = iter([
        AIMessage(content="", tool_calls=[{"name": "definir_plano", "args": {
            "entendimento": "Média dos RPGs", "tarefas": [{"agente": "Scout", "tarefa": "Métricas de RPG"}],
            "analise_cruzada": True}, "id": "p"}]),
        AIMessage(content="", tool_calls=[{"name": "estatisticas", "args": {"genero": "RPG"}, "id": "s1"}]),
        AIMessage(content="RPG: avaliação média X."),
        # Nexus (analista) compara com o mercado e conclui
        AIMessage(content="", tool_calls=[{"name": "metricas_do_mercado", "args": {}, "id": "n1"}]),
        AIMessage(content="Conclusão: RPGs acima da média."),
        AIMessage(content="Final"),
    ])
    eventos = []
    resposta = executar_pergunta("Qual a média dos RPGs?", eventos.append, grafo=criar_grafo(LLMFalso(messages=roteiro)))

    assert "Análise de métricas" in resposta
    destinos = [e["destino"] for e in eventos if e["tipo"] == "roteamento"]
    assert destinos == ["agente_dados", "agente_recomendacao"]
    metricas = [e for e in eventos if e["tipo"] == "metricas"]
    assert {m["agente"] for m in metricas} == {"agente_dados", "agente_recomendacao"}
    assert all(m["itens"] for m in metricas)


def test_pergunta_fora_do_tema_sem_agentes(rec):
    from tests.conftest import LLMFalso

    grafo = criar_grafo(LLMFalso(messages=iter([AIMessage(content="Só falo de jogos da Steam.")])))
    eventos = []
    assert executar_pergunta("Receita de bolo?", eventos.append, grafo=grafo) == "Só falo de jogos da Steam."
    assert not [e for e in eventos if e["tipo"] == "roteamento"]


def test_plano_ignora_agente_desconhecido_e_repetido():
    msg = AIMessage(content="", tool_calls=[{"name": "definir_plano", "id": "x", "args": {
        "entendimento": "e", "tarefas": [
            {"agente": "Oráculo", "tarefa": "prever"}, {"agente": "hacker", "tarefa": "x"},
            {"agente": "oraculo", "tarefa": "de novo"}, {"agente": "nexus", "tarefa": ""}]}}])
    assert _ler_plano(msg)["tarefas"] == [{"agente": "agente_modelo", "tarefa": "prever"}]


def test_especialistas_rodam_em_paralelo_e_tudo_chega_ao_atlas(rec):
    """Scout e Oráculo no mesmo plano: os dois ramos (Send) terminam antes da consolidação."""
    import threading

    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import ToolMessage
    from langchain_core.outputs import ChatGeneration, ChatResult

    threads = set()

    class LLMPorPapel(GenericFakeChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            sistema = messages[0].text if messages else ""
            ultima = messages[-1]
            if "PLANEJAR" in sistema:
                msg = AIMessage(content="", tool_calls=[{"name": "definir_plano", "id": "p", "args": {
                    "entendimento": "x", "analise_cruzada": False, "tarefas": [
                        {"agente": "scout", "tarefa": "métricas de RPG"},
                        {"agente": "oraculo", "tarefa": "prever RPG de US$ 15"}]}}])
            elif "Você é Scout" in sistema or "Você é Oráculo" in sistema:
                threads.add(threading.get_ident())
                if isinstance(ultima, ToolMessage):
                    msg = AIMessage(content="feito: " + ("scout" if "Scout" in sistema else "oraculo"))
                elif "Scout" in sistema:
                    msg = AIMessage(content="", tool_calls=[{"name": "estatisticas", "args": {"genero": "RPG"}, "id": "s"}])
                else:
                    msg = AIMessage(content="", tool_calls=[{"name": "prever_bem_avaliado", "args": {
                        "generos": ["RPG"], "preco": 15.0}, "id": "o"}])
            else:
                assert "feito: scout" in ultima.text and "feito: oraculo" in ultima.text
                msg = AIMessage(content="Consolidado")
            return ChatResult(generations=[ChatGeneration(message=msg)])

    eventos = []
    resposta = executar_pergunta("RPG", eventos.append, grafo=criar_grafo(LLMPorPapel(messages=iter([]))))
    assert resposta.startswith("Consolidado") and "**Oráculo**" in resposta and "**Scout**" in resposta
    assert {e["destino"] for e in eventos if e["tipo"] == "roteamento"} == {"agente_dados", "agente_modelo"}
    assert sum(e["tipo"] == "resposta" for e in eventos) == 1
