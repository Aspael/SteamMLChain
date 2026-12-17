"""Configurações lidas do ambiente (.env localmente, variáveis do painel no Render)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _lista(valor: str) -> list[str]:
    return [item.strip() for item in valor.split(",") if item.strip()]


def _inteiro(nome: str, padrao: int) -> int:
    valor = os.getenv(nome, "").strip()
    return int(valor) if valor else padrao


@dataclass(frozen=True)
class Settings:
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "openai:monkeybird-kimi-k3.1-pro-sem-censura"))
    # Endereço de uma API compatível com a da OpenAI (ex.: https://api.monkeybird.si/v1).
    # Vazio = usa o endereço padrão do provedor.
    llm_base_url: str | None = field(default_factory=lambda: os.getenv("LLM_BASE_URL") or None)
    # Chave dessa API. Vazio = o provedor procura a própria variável (OPENAI_API_KEY, ANTHROPIC_API_KEY).
    llm_api_key: str | None = field(default_factory=lambda: os.getenv("LLM_API_KEY") or None)
    # Opcional: alguns modelos (ex.: claude-sonnet-5-5) não aceitam temperature; vazio = não envia.
    llm_temperature: float | None = field(
        default_factory=lambda: float(os.environ["LLM_TEMPERATURE"]) if os.getenv("LLM_TEMPERATURE") else None
    )

    release_repo: str = field(default_factory=lambda: os.getenv("RELEASE_REPO", "Aspael/ML-STEAMCOST"))
    release_tag: str = field(default_factory=lambda: os.getenv("RELEASE_TAG", "v1.1.0"))
    # Pasta onde o dataset e o modelo da release ficam (baixados na primeira execução).
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("DATA_DIR") or f"release_{os.getenv('RELEASE_TAG', 'v1.1.0')}")
    )
    # "0" desliga o carregamento automático ao subir a API (útil em testes).
    carregar_ao_iniciar: bool = field(default_factory=lambda: os.getenv("CARREGAR_AO_INICIAR", "1") != "0")

    # Origens liberadas no CORS, separadas por vírgula.
    cors_origins: list[str] = field(
        default_factory=lambda: _lista(os.getenv("CORS_ORIGINS", "http://localhost:5173"))
    )
    # Regex opcional para liberar as URLs de preview da Vercel,
    # ex.: https://steam-agent-.*\.vercel\.app
    cors_origin_regex: str | None = field(default_factory=lambda: os.getenv("CORS_ORIGIN_REGEX") or None)
    # "0" esconde /docs, /redoc e /openapi.json (use em produção: não expõe o mapa da API).
    expor_docs: bool = field(default_factory=lambda: os.getenv("EXPOR_DOCS", "1") != "0")

    # Limites de uso (o site não tem login: contam por IP). 0 = sem limite.
    chat_limite_minuto: int = field(default_factory=lambda: _inteiro("CHAT_LIMITE_MINUTO", 5))
    chat_limite_dia: int = field(default_factory=lambda: _inteiro("CHAT_LIMITE_DIA", 60))
    # Teto diário de perguntas ao LLM somando todos os IPs (protege o orçamento de tokens).
    chat_limite_global_dia: int = field(default_factory=lambda: _inteiro("CHAT_LIMITE_GLOBAL_DIA", 1000))
    # Perguntas rodando ao mesmo tempo no servidor (cada IP pode ter só uma por vez).
    chat_max_simultaneos: int = field(default_factory=lambda: _inteiro("CHAT_MAX_SIMULTANEOS", 4))
    # Demais rotas (dataset, previsão, cotação...), por IP e por minuto.
    limite_geral_minuto: int = field(default_factory=lambda: _inteiro("LIMITE_GERAL_MINUTO", 120))
    # Segurança dos prompts: SQLite com as regras de detecção e o registro das validações.
    seguranca_db: Path = field(
        default_factory=lambda: Path(os.getenv("SEGURANCA_DB") or "dados_seguranca/seguranca.sqlite")
    )
    seguranca_dias_retencao: int = field(default_factory=lambda: _inteiro("SEGURANCA_DIAS_RETENCAO", 30))
    # Sal do hash do IP nos registros. Vazio = um aleatório a cada vez que a API sobe.
    seguranca_sal: str | None = field(default_factory=lambda: os.getenv("SEGURANCA_SAL") or None)
    # Token das rotas /seguranca (cabeçalho X-Admin-Token). Vazio = rotas desligadas (404).
    admin_token: str | None = field(default_factory=lambda: os.getenv("ADMIN_TOKEN") or None)

    # De onde tirar o IP do cliente atrás do proxy do Render. Vazio = IP da conexão (sem proxy).
    ip_cabecalho: str = field(default_factory=lambda: os.getenv("IP_CABECALHO", "x-forwarded-for").strip().lower())
    # Quantos proxies confiáveis acrescentam IPs ao cabeçalho (conta da direita).
    proxies_confiaveis: int = field(default_factory=lambda: max(1, _inteiro("PROXIES_CONFIAVEIS", 1)))

    @property
    def llm_provedor(self) -> str:
        return self.llm_model.split(":", 1)[0] if ":" in self.llm_model else ""

    def llm_configurado(self) -> bool:
        """Confere se a chave do provedor do LLM existe (só sabemos checar a da Anthropic e da OpenAI)."""
        if self.llm_api_key:
            return True
        chaves = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}
        chave = chaves.get(self.llm_provedor)
        return bool(os.getenv(chave)) if chave else True


settings = Settings()
