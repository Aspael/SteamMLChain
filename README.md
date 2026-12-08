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

## Rodando localmente

```bash
# API
pip install -e ".[dev]"
cp .env.example .env              # preencha ANTHROPIC_API_KEY
uvicorn steam_agent.api.main:app --reload        # http://localhost:8000/health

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
- `ANTHROPIC_API_KEY`
- `CORS_ORIGINS` com a URL da Vercel (ex.: `https://seu-app.vercel.app`)
- `CORS_ORIGIN_REGEX` (opcional), para liberar as URLs de preview

**Vercel:** importe o repositório com Root Directory = `frontend` e defina
`VITE_API_URL` com a URL `https://<servico>.onrender.com`.

> No plano gratuito o Render hiberna após ~15 min sem uso (primeira resposta ~50 s) e o
> disco é apagado a cada deploy/reinício: os arquivos da release precisam ser baixados na
> inicialização.
