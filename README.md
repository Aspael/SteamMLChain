# Steam Agent

Sistema multiagente (LangChain + LangGraph) que responde perguntas sobre jogos da Steam
usando o dataset e o modelo campeão da release
[ML-STEAMCOST v1.1.0](https://github.com/Aspael/ML-STEAMCOST/releases/tag/v1.1.0) (modelo campeão v1 com 100 das 300 árvores, para caber em 512 MB).

> Status: base do backend pronta (API + agentes + modelo) e frontend conectado.

O modelo campeão (Random Forest, ROC AUC 0,775) estima a **chance de um jogo ser bem avaliado**
na Steam (≥ 80% de avaliações positivas). Ele **não** prevê preço.

## Agentes

| Agente | Responsabilidade |
|---|---|
| `agente_supervisor` | Recebe a pergunta do usuário e decide qual agente acionar |
| `agente_dados` | Consulta o dataset: busca de jogos e estatísticas |
| `agente_modelo` | Usa o modelo de ML: chance de um jogo ser bem avaliado |
| `agente_recomendacao` | Recomenda jogos parecidos (gêneros/tags, preço, avaliação) |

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

## API

| Método | Rota | O que faz | Usa LLM? |
|---|---|---|---|
| GET | `/health` | health check do Render | não |
| GET | `/status` | dataset/modelo carregados? LLM configurado? | não |
| GET | `/agentes` | nome, papel e ferramentas de cada agente | não |
| GET | `/jogos?busca=&genero=&ordem=&limite=&offset=` | busca no dataset + resumo (total, preço médio, avaliação média, gratuitos) | não |
| GET | `/jogos/generos` | gêneros aceitos | não |
| GET | `/jogos/{app_id}` | um jogo | não |
| GET | `/jogos/{app_id}/parecidos` | jogos parecidos (Nexus) | não |
| POST | `/previsao` | chance de ser bem avaliado + fatores + passos para o painel | não |
| POST | `/chat/stream` | pergunta livre: supervisor → agentes → resposta, em NDJSON | **sim** |

Documentação interativa em `http://localhost:8000/docs`.

`/chat/stream` devolve uma linha JSON por evento (`agente_inicio`, `roteamento`, `ferramenta`,
`agente_fim`, `resposta`, `erro`), o mesmo formato que o painel do orquestrador do front desenha.
Ver `src/steam_agent/orchestrator/eventos.py`.

Na primeira execução a API baixa a release (~200 MB) para `DATA_DIR` em segundo plano. Até
terminar, as rotas de dados respondem `503` e o front usa o modo DEMO.

### Como o código está organizado

```
src/steam_agent/
├── api/main.py, rotas/, schemas/   FastAPI
├── data/release.py                 download da release
├── data/recursos.py                carrega dataset + modelo (uma vez, em segundo plano)
├── data/catalogo.py                busca, estatísticas, similares
├── data/previsao.py                monta as 145 features e chama o modelo
├── tools/                          LangChain tools (dados, modelo, recomendação)
├── prompts/                        prompt de sistema de cada agente
├── agentes/agente_*/               cada agente (create_agent) + registro.py
├── orchestrator/grafo.py           supervisor (LangGraph) e execução com eventos
└── agent.py                        grafo exposto para `langgraph dev`
```

## Rodando localmente

```bash
# API
pip install -e ".[dev]"
cp .env.example .env              # preencha LLM_API_KEY
uvicorn steam_agent.api.main:app --reload        # http://localhost:8000/docs
pytest                                           # testes (dataset e LLM falsos, não baixa nada)

# Frontend
cd frontend
npm install
cp .env.example .env              # VITE_API_URL=http://localhost:8000
npm run dev                       # http://localhost:5173
```

## Deploy

| Parte | Plataforma | Configuração |
|---|---|---|
| API + agentes (FastAPI/LangGraph) | Render | `render.yaml` (Blueprint) |
| Frontend (Vue + Vite) | Vercel | `frontend/vercel.json`, Root Directory = `frontend` |

**Render:** New → Blueprint → selecione o repositório. Preencha no painel:
- `LLM_API_KEY` (chave da API MonkeyBird)
- `CORS_ORIGINS` com a URL da Vercel (ex.: `https://seu-app.vercel.app`)
- `CORS_ORIGIN_REGEX` (opcional), para liberar as URLs de preview

**Vercel:** importe o repositório com Root Directory = `frontend` e defina
`VITE_API_URL` com a URL `https://<servico>.onrender.com`.

> **Memória:** a release v1.1.0 usa o modelo com 100 árvores; a API fica em ~300 MB e cabe nos
> 512 MB do plano gratuito. Com a v1.0.0 (300 árvores) o pico passa de 560 MB e o Render derruba o serviço.
>
> No plano gratuito o Render hiberna após ~15 min sem uso (primeira resposta ~50 s) e o
> disco é apagado a cada deploy/reinício: os arquivos da release precisam ser baixados na
> inicialização.
