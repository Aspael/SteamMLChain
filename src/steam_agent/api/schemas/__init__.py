"""Formatos de requisição e resposta da API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
    """Validação de formato; o conteúdo é validado depois em prompts/validacao.py."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    pergunta: str = Field(min_length=1, max_length=2000)
    # Dados da tela (ex.: resultado de uma previsão). Vai isolado da pergunta, em outro bloco.
    contexto: str = Field("", max_length=4000)
    # Idioma do site: os agentes respondem em português (pt) ou inglês (en).
    idioma: Literal["pt", "en"] = "pt"


class RegraNova(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9_]{3,60}$")
    categoria: Literal["injecao", "injecao_indireta", "jailbreak", "extracao_prompt", "vazamento", "outro"]
    alvos: list[Literal["entrada", "saida", "ferramenta"]] = Field(min_length=1)
    padrao: str = Field(min_length=3, max_length=1000, description="regex aplicada ao texto em minúsculas e sem acento")
    modo: Literal["texto", "compacto"] = "texto"
    peso: int = Field(ge=1, le=20)
    descricao: str = Field("", max_length=300)
    ativo: bool = True


class RegraAlteracao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    peso: int | None = Field(None, ge=1, le=20)
    ativo: bool | None = None
    descricao: str | None = Field(None, max_length=300)


class Limiares(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entrada: int | None = Field(None, ge=1, le=100)
    ferramenta: int | None = Field(None, ge=1, le=100)
    saida: int | None = Field(None, ge=1, le=100)


class TextoParaValidar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    texto: str = Field(min_length=1, max_length=8000)
    contexto: str = Field("", max_length=4000)
