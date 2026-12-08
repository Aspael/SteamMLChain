"""Configurações lidas do ambiente (.env localmente, variáveis do painel no Render)."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _lista(valor: str) -> list[str]:
    return [item.strip() for item in valor.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "anthropic:claude-sonnet-5-5"))
    llm_temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0")))

    release_repo: str = field(default_factory=lambda: os.getenv("RELEASE_REPO", "Aspael/ML-STEAMCOST"))
    release_tag: str = field(default_factory=lambda: os.getenv("RELEASE_TAG", "v1.0.0"))

    # Origens liberadas no CORS, separadas por vírgula.
    cors_origins: list[str] = field(
        default_factory=lambda: _lista(os.getenv("CORS_ORIGINS", "http://localhost:5173"))
    )
    # Regex opcional para liberar as URLs de preview da Vercel,
    # ex.: https://steam-agent-.*\.vercel\.app
    cors_origin_regex: str | None = field(default_factory=lambda: os.getenv("CORS_ORIGIN_REGEX") or None)


settings = Settings()
