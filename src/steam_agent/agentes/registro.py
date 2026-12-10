"""Quem é quem: metadados dos agentes (os mesmos ids e nomes que o front usa)."""

AGENTES = {
    "agente_supervisor": {
        "nome": "Atlas",
        "papel": "Supervisor",
        "funcao": "Entende a pergunta, monta o plano, distribui as tarefas e junta tudo na resposta final.",
        "ferramentas": ["definir_plano", "consolidar"],
    },
    "agente_dados": {
        "nome": "Scout",
        "papel": "Analista de dados",
        "funcao": "Vasculha o dataset da Steam: busca jogos, filtra e calcula as métricas (avaliação, preço, % bem avaliados).",
        "ferramentas": ["buscar_jogos", "estatisticas"],
    },
    "agente_modelo": {
        "nome": "Oráculo",
        "papel": "Modelo de ML",
        "funcao": "Usa o modelo campeão (Random Forest) para estimar a chance de um jogo ser bem avaliado.",
        "ferramentas": ["prever_bem_avaliado"],
    },
    "agente_recomendacao": {
        "nome": "Nexus",
        "papel": "Recomendação e métricas",
        "funcao": "Indica jogos parecidos, analisa as métricas das recomendações e apoia o Scout interpretando os números.",
        "ferramentas": ["analisar_recomendacoes", "buscar_similares", "metricas_do_mercado"],
    },
}
