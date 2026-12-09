"""Quem é quem: metadados dos agentes (os mesmos ids e nomes que o front usa)."""

AGENTES = {
    "agente_supervisor": {
        "nome": "Atlas",
        "papel": "Supervisor",
        "funcao": "Recebe sua pergunta, decide qual agente aciona e junta tudo na resposta final.",
        "ferramentas": ["acionar_dados", "acionar_modelo", "acionar_recomendacao"],
    },
    "agente_dados": {
        "nome": "Scout",
        "papel": "Analista de dados",
        "funcao": "Vasculha o dataset da Steam: busca jogos, filtra e calcula estatísticas.",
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
        "papel": "Recomendação",
        "funcao": "Indica jogos parecidos por gêneros/tags, preço e avaliação.",
        "ferramentas": ["buscar_similares"],
    },
}
