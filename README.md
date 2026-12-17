<p align="center">
  <a href="https://steamcost.vercel.app"><img src="docs/assets/banner.svg" alt="Steam Agent: uma pergunta chega ao Atlas, que distribui tarefas para Scout, Oráculo e Nexus e devolve a resposta" width="100%"></a>
</p>

<p align="center">
  <a href="https://steamcost.vercel.app"><b>Abrir o site</b></a> ·
  <a href="#telas">Telas</a> ·
  <a href="#arquitetura-multiagente">Arquitetura</a> ·
  <a href="#como-os-agentes-se-comunicam">Comunicação</a> ·
  <a href="#rodando-localmente">Rodar localmente</a> ·
  <a href="#api">API</a>
</p>

O **Steam Agent** ajuda quem vai lançar um jogo na Steam a decidir com dados. Ele consulta
**55.769 jogos** (1997 a 2025), estima a chance de um jogo ser bem avaliado com um modelo de
machine learning e responde perguntas livres com uma equipe de quatro agentes de IA.

O dataset e o modelo vêm da release
[ML-STEAMCOST v1.1.0](https://github.com/Aspael/ML-STEAMCOST/releases/tag/v1.1.0).

> **O que o modelo prevê:** a chance de o jogo ter 80% ou mais de avaliações positivas
> (Random Forest, ROC AUC 0,775 na validação). Ele **não** prevê preço nem vendas.

## Telas

| Início | Explorar jogos |
|:---:|:---:|
| ![Página inicial](docs/assets/prints/inicio.webp) | ![Busca no dataset com filtros e métricas](docs/assets/prints/explorar.webp) |
| **Previsão de avaliação** | **O que mais pesou na previsão** |
| ![Previsão com 69% de chance para um RPG indie](docs/assets/prints/previsao.webp) | ![Contribuição de cada característica](docs/assets/prints/fatores.webp) |
| **Comparar dois jogos** | **Ferramentas** |
| ![Comparação entre Hades e Hollow Knight](docs/assets/prints/comparar.webp) | ![Ferramentas disponíveis](docs/assets/prints/ferramentas.webp) |
| **Orquestrador, passo a passo** | **A equipe de agentes** |
| ![Painel do orquestrador em uma previsão](docs/assets/prints/orquestrador.webp) | ![Atlas, Scout, Oráculo e Nexus](docs/assets/prints/equipe.webp) |

## A equipe

| Agente | Papel | O que faz | Ferramentas |
|---|---|---|---|
| **Atlas** | Supervisor | Entende a pergunta, monta o plano, distribui as tarefas e escreve a resposta final | `definir_plano`, `consolidar` |
| **Scout** | Analista de dados | Busca jogos e calcula métricas do dataset | `buscar_jogos`, `estatisticas` |
| **Oráculo** | Modelo de ML | Estima a chance de um jogo ser bem avaliado e mostra os fatores | `prever_bem_avaliado` |
| **Nexus** | Recomendação e métricas | Indica jogos parecidos e interpreta os números do Scout | `buscar_similares`, `analisar_recomendacoes`, `metricas_do_mercado` |

## Arquitetura multiagente

A arquitetura é **centralizada**, no padrão supervisor: o Atlas é o único que fala com o usuário e
com os especialistas. Scout, Oráculo e Nexus nunca trocam mensagens entre si.

<p align="center">
  <img src="docs/assets/arquitetura.svg" alt="Diagrama: site, API com validações, Atlas no centro e os três especialistas" width="100%">
</p>

1. O site envia a pergunta, e a API aplica os limites de uso por IP.
2. A entrada é validada. Se for suspeita, é recusada **antes** de gastar tokens.
3. O Atlas planeja e envia uma tarefa a cada especialista necessário, todos **em paralelo**.
4. Cada especialista usa as próprias ferramentas e devolve o resultado ao Atlas.
5. O Atlas consolida tudo, e a resposta passa pela validação de saída.

### Por que centralizada?

| Motivo | O que isso significa neste projeto |
|---|---|
| **A resposta é uma só** | Uma pergunta pode exigir dados, previsão e recomendação. Alguém precisa juntar as partes em um texto coerente, e esse é o papel do Atlas. |
| **Os papéis não se sobrepõem** | Cada especialista tem seu domínio e suas ferramentas. Eles não precisam negociar, só receber uma tarefa completa. |
| **Paralelismo simples** | As tarefas são independentes, então os especialistas rodam ao mesmo tempo, sem esperar uns pelos outros. |
| **Custo previsível** | O fluxo tem começo e fim: um plano, no máximo uma tarefa por especialista, no máximo uma análise cruzada e uma consolidação. Não há conversa em círculos entre agentes. |
| **Segurança em um só caminho** | Entrada e saída têm um ponto único de validação, e todo resultado volta ao Atlas marcado como dado, nunca como instrução. |
| **Fácil de acompanhar** | Como tudo passa pelo Atlas, o painel do orquestrador mostra quem pediu o quê, para quem e quanto demorou. |
| **Falha parcial não derruba tudo** | Se um especialista falha, o Atlas recebe o aviso e responde com o que os outros trouxeram. |

### E as alternativas?

| Arquitetura | Por que não foi escolhida |
|---|---|
| **Agente único** com todas as ferramentas | Um só prompt acumularia todos os papéis e as consultas não seriam divididas entre especialistas em paralelo. |
| **Descentralizada** (agentes conversam entre si) | Serve para problemas que pedem negociação. Aqui traria mais mensagens, custo menos previsível e mais pontos para proteger. |
| **Sequencial** (um agente após o outro) | Toda pergunta passaria por todos, mesmo quando só um é necessário. |
| **Hierárquica** (supervisores de supervisores) | Com três especialistas, mais um nível só aumentaria a espera. |

**O preço dessa escolha:** o Atlas é um ponto único de falha. Se o LLM não responder no
planejamento ou na consolidação, a pergunta não é respondida. Planejar e consolidar também somam
duas chamadas ao LLM. As telas de explorar, prever e comparar continuam funcionando, porque não
dependem do LLM.

## Como os agentes se comunicam

Toda mensagem é um **envelope** JSON: quem mandou, para quem, o tipo, o tempo e o conteúdo.
O exemplo abaixo mostra uma pergunta que aciona Scout e Oráculo, com análise do Nexus no fim.

```mermaid
sequenceDiagram
    actor U as Usuário
    participant A as Atlas
    participant S as Scout
    participant O as Oráculo
    participant N as Nexus

    U->>A: pergunta (já validada)
    Note over A: definir_plano
    par em paralelo
        A->>S: tarefa
        Note over S: estatisticas
        S-->>A: resultado
    and
        A->>O: tarefa
        Note over O: prever_bem_avaliado
        O-->>A: resultado
    end
    opt análise cruzada: a resposta depende dos números do Scout
        A->>N: tarefa (com os resultados da equipe)
        N-->>A: analise
    end
    Note over A: consolidar
    A-->>U: resposta (validada)
```

Mesmo na análise cruzada, o Nexus não lê o Scout diretamente: é o Atlas que repassa os resultados.

### O envelope

```json
{
  "id": "env-3f9a1c2b",
  "conversa": "a1b2c3d4",
  "sequencia": 5,
  "responde_a": "env-1d2e3f4a",
  "de": "agente_dados",
  "para": "agente_supervisor",
  "tipo": "resultado",
  "duracao_ms": 1840,
  "status": "ok",
  "isolado": true,
  "tokens": { "entrada": 812, "saida": 164 },
  "conteudo": { "texto": "...", "caracteres": 1240, "truncado": true }
}
```

| Campo | Para que serve |
|---|---|
| `tipo` | `pergunta`, `plano`, `tarefa`, `resultado`, `analise` ou `resposta` |
| `conversa` e `sequencia` | Agrupam e ordenam as mensagens da mesma pergunta |
| `responde_a` | Liga cada resultado à tarefa que o originou |
| `isolado` | O conteúdo foi tratado como dado não confiável |
| `status` | `ok`, `falhou` ou `bloqueado` |

Os envelopes **registram** a comunicação para o painel. Dentro do grafo, quem carrega as informações
de um passo ao outro é o estado do LangGraph. O envelope nunca leva chaves, prompts de sistema nem o
código de isolamento, e o texto é cortado em 1.200 caracteres.

### O grafo

```mermaid
flowchart LR
    I([início]) --> P[planejar]
    P -->|uma tarefa por agente, em paralelo| E[especialista]
    P -->|fora do tema| C[consolidar]
    E -->|há números do Scout para analisar| X[analise_cruzada]
    E --> C
    X --> C
    C --> F([fim])
```

O código está em [`agente_supervisor`](src/steam_agent/agentes/agente_supervisor/__init__.py)
e o formato das mensagens em [`envelope.py`](src/steam_agent/orchestrator/envelope.py).

### Em tempo real no site

`POST /chat/stream` devolve uma linha JSON por evento (NDJSON), e o painel do orquestrador desenha
cada passo na hora. Os eventos são `agente_inicio`, `plano`, `roteamento`, `ferramenta`, `metricas`,
`envelope`, `agente_fim`, `resposta` e `erro`. Detalhes em
[`eventos.py`](src/steam_agent/orchestrator/eventos.py).

## Segurança

- **Entrada:** detecta injeção de prompt, jailbreak e texto disfarçado, usando regras com pesos.
- **Isolamento:** pergunta, contexto da tela e dados das ferramentas vão em blocos separados, com um código que muda a cada pergunta.
- **Ferramentas:** um texto suspeito dentro dos dados (por exemplo, no nome de um jogo) é removido antes de chegar ao LLM.
- **Saída:** bloqueia respostas que vazem o prompt de sistema e remove segredos.
- **Uso:** limites por minuto, por dia e para o site inteiro. Cada IP roda uma pergunta por vez.
- **Registro:** as validações ficam em SQLite, com o IP guardado só como hash com sal.

## Tecnologias

| Camada | Ferramentas |
|---|---|
| Agentes | LangChain, LangGraph e um LLM com API compatível com a da OpenAI |
| API | Python 3.11+, FastAPI, Uvicorn |
| Dados e modelo | pandas, scikit-learn 1.9.1 (Random Forest com 100 árvores) |
| Frontend | Vue 3, Vite, vue-router, vue-i18n (português e inglês) |
| Hospedagem | Render (API) e Vercel (site) |

## Rodando localmente

**API**

```bash
pip install -e ".[dev]"
cp .env.example .env                        # preencha LLM_API_KEY e confira LLM_MODEL
uvicorn steam_agent.api.main:app --reload   # http://localhost:8000/docs
```

Na primeira execução a API baixa a release (~200 MB) em segundo plano. Até terminar, as rotas de
dados respondem `503`.

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env                        # VITE_API_URL=http://localhost:8000
npm run dev                                 # http://localhost:5173
```

**Testes** (usam dataset e LLM falsos, sem baixar nada)

```bash
pytest
```

Para abrir o grafo no LangGraph Studio, rode `langgraph dev`. Todas as variáveis de ambiente estão
comentadas em [`.env.example`](.env.example). `LLM_MODEL` usa o formato `provedor:modelo`, por
exemplo `openai:monkeybird-kimi-k3.1-pro-sem-censura`.

## API

| Método | Rota | O que faz | Usa LLM? |
|---|---|---|---|
| GET | `/health` | Verificação de saúde do Render | não |
| GET | `/status` | Estado do dataset, do modelo e da configuração do LLM | não |
| GET | `/status/llm` | Testa se o LLM responde (cache de 10 min) | **sim** |
| GET | `/agentes` | Nome, papel e ferramentas de cada agente | não |
| GET | `/sobre` | Origem dos dados, filtros e métricas do modelo | não |
| GET | `/cotacao` | Cotação do dólar em reais (cache de 30 min) | não |
| GET | `/jogos?busca=&genero=&ordem=&limite=&offset=` | Busca no dataset com resumo | não |
| GET | `/jogos/generos` | Gêneros aceitos | não |
| GET | `/jogos/{app_id}` | Um jogo | não |
| GET | `/jogos/{app_id}/parecidos` | Jogos parecidos | não |
| POST | `/previsao` | Chance de ser bem avaliado e fatores | não |
| POST | `/chat/stream` | Pergunta livre aos agentes, em NDJSON | **sim** |
| * | `/seguranca/...` | Regras e registros de segurança (exige `X-Admin-Token`) | não |

A documentação interativa fica em `/docs` quando a API roda localmente. Em produção ela é desligada.

## Estrutura do projeto

```
├── docs/assets/             banner, diagrama e prints deste README
├── frontend/src/
│   ├── paginas/             início, jogos, ferramentas, previsão, comparar e agentes
│   ├── componentes/         chat, painel do orquestrador, pop-ups
│   ├── servicos/            chamadas à API e estado do orquestrador
│   ├── i18n/                textos em português e inglês
│   └── estilos/             tema do site
├── src/steam_agent/
│   ├── agentes/             um pacote por agente e registro.py
│   ├── orchestrator/        execução do grafo, envelopes, eventos e idioma
│   ├── tools/               ferramentas que os agentes usam
│   ├── prompts/             prompts de sistema e camada de segurança
│   ├── data/                download da release, catálogo, previsão e cotação
│   ├── api/                 FastAPI: rotas, schemas e limites de uso
│   ├── config/              variáveis de ambiente
│   └── agent.py             grafo exposto para o langgraph dev
└── tests/                   testes da API e dos agentes
```

## Deploy

| Parte | Plataforma | Configuração |
|---|---|---|
| API e agentes | Render | [`render.yaml`](render.yaml) (Blueprint) |
| Site | Vercel | [`frontend/vercel.json`](frontend/vercel.json), com Root Directory = `frontend` |

**Render:** em New → Blueprint, selecione o repositório e preencha:

- `LLM_API_KEY`: chave da API do LLM.
- `CORS_ORIGINS`: URL do site na Vercel.
- `CORS_ORIGIN_REGEX` (opcional): libera as URLs de preview.
- `ADMIN_TOKEN` (opcional): libera as rotas `/seguranca`.

**Vercel:** importe o repositório com Root Directory = `frontend` e defina `VITE_API_URL` com a URL da API.

> **Plano gratuito do Render:** o serviço hiberna após cerca de 15 minutos sem uso, e a primeira
> resposta pode levar uns 50 segundos. O disco é apagado a cada reinício, então a release é baixada
> de novo. Use a release v1.1.0: com 100 árvores a API ocupa cerca de 300 MB e cabe nos 512 MB do
> plano. A v1.0.0, com 300 árvores, passa desse limite.
