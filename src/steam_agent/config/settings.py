"""Configurações lidas do ambiente (.env localmente, variáveis do painel no Render)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _lista(valor: str) -> list[str]:
    return [item.strip() for item in valor.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "anthropic:claude-sonnet-5-5"))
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

    @property
    def llm_provedor(self) -> str:
        return self.llm_model.split(":", 1)[0] if ":" in self.llm_model else ""

    def llm_configurado(self) -> bool:
        """Confere se a chave do provedor do LLM existe (só sabemos checar a da Anthropic e da OpenAI)."""
        chaves = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}
        chave = chaves.get(self.llm_provedor)
        return bool(os.getenv(chave)) if chave else True


settings = Settings()
