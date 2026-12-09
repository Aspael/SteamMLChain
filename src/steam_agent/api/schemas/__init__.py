"""Formatos de requisição e resposta da API."""

from typing import Literal

from pydantic import BaseModel, Field


class Jogo(BaseModel):
    id: int
    appid: int
    nome: str
    generos: list[str]
    preco: float
    avaliacao: int = Field(description="% de avaliações positivas")
    ano: int
    plataformas: list[str]


class Resumo(BaseModel):
    total: int
    preco_medio: float = Field(description="média só dos jogos pagos, em US$")
    avaliacao_media: float = Field(description="% média de avaliações positivas")
    gratuitos: int


class ListaJogos(BaseModel):
    total: int
    resumo: Resumo
    jogos: list[Jogo]


class Parecido(BaseModel):
    jogo: Jogo
    score: float
    motivo: list[str]


class EntradaPrevisao(BaseModel):
    generos: list[str] = Field(default_factory=list, examples=[["RPG", "Indie"]])
    plataformas: list[Literal["win", "mac", "linux"]] = Field(default_factory=lambda: ["win"])
    preco: float = Field(9.99, ge=0, le=1000)
    ano: int = Field(2025, ge=1997, le=2035)
    idade_minima: int = Field(0, ge=0, le=21)
    conquistas: int = Field(0, ge=0, le=10000)
    multiplayer: bool = False


class Fator(BaseModel):
    nome: str
    valor: float = Field(description="pontos percentuais que essa característica soma/tira da probabilidade")


class Passo(BaseModel):
    tipo: str
    agente: str
    ferramenta: str | None = None
    destino: str | None = None
    detalhe: str = ""
    ms: int = 0


class ResultadoPrevisao(BaseModel):
    probabilidade: float
    bem_avaliado: bool
    definicao: str
    fatores: list[Fator]
    modelo: dict
    passos: list[Passo]


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=1, max_length=2000)
