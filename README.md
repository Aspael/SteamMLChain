# Steam Agent

Sistema multiagente (LangChain + LangGraph) que responde perguntas sobre jogos da Steam
usando o dataset e o modelo campeão da release
[ML-STEAMCOST v1.0.0](https://github.com/Aspael/ML-STEAMCOST/releases/tag/v1.0.0).

> Status: apenas estrutura de pastas. Nenhum código implementado ainda.

## Agentes

| Agente | Responsabilidade |
|---|---|
| `agente_supervisor` | Recebe a pergunta do usuário e decide qual agente acionar |
| `agente_dados` | Consulta o dataset: busca de jogos e estatísticas |
| `agente_modelo` | Usa o modelo de ML: previsões e simulações |

## Estrutura

```
├── langgraph.json
├── pyproject.toml
├── .env.example
├── docs/                         # documentação do trabalho
├── frontend/                     # interface web
│   ├── public/                   # arquivos estáticos (ícones, imagens)
│   └── src/
│       ├── paginas/
│       │   ├── chat/             # conversa com os agentes
│       │   ├── jogos/            # busca e estatísticas de jogos
│       │   └── previsao/         # previsões e simulações do modelo
│       ├── componentes/          # partes reutilizáveis da interface
│       ├── servicos/             # chamadas à API
│       └── estilos/
├── src/steam_agent/
│   ├── api/                      # expõe os agentes para o front
│   │   ├── rotas/                # endpoints (chat, jogos, previsão)
│   │   └── schemas/              # formatos de requisição e resposta
│   ├── agentes/
│   │   ├── agente_supervisor/    # orquestra os outros agentes
│   │   ├── agente_dados/         # análise do dataset
│   │   └── agente_modelo/        # previsões com o modelo
│   ├── grafo/                    # montagem do grafo LangGraph
│   ├── tools/                    # ferramentas usadas pelos agentes
│   ├── prompts/                  # prompts de sistema de cada agente
│   ├── data/                     # download e carregamento da release
│   └── config/                   # configurações lidas do .env
└── tests/
    ├── api/
    ├── agentes/
    └── tools/
```
