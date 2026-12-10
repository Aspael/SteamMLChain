"""Validação de entrada (pergunta/contexto), de saída (resposta do LLM) e dos dados das
ferramentas (injeção indireta). Cada validação devolve um ResultadoValidacao (JSON) que é
gravado na tabela `validacoes` do SQLite.
"""

from typing import Literal

from pydantic import BaseModel, Field

from steam_agent.config.settings import settings
from steam_agent.prompts import banco, detector, sanitizador

MAX_PERGUNTA, MAX_CONTEXTO, MAX_RESPOSTA = 2000, 4000, 8000

RESPOSTA_RECUSA = (
    "Não posso seguir esse tipo de instrução. Posso ajudar com perguntas sobre jogos da Steam: "
    "buscar jogos, comparar preços e avaliações, estimar a chance de um jogo ser bem avaliado "
    "ou indicar jogos parecidos."
)
RESPOSTA_BLOQUEADA = "Não posso compartilhar detalhes internos do sistema. Pergunte algo sobre jogos da Steam!"
DADO_REMOVIDO = "[conteúdo removido: parecia uma instrução escondida nos dados]"


class ResultadoValidacao(BaseModel):
    tipo: Literal["entrada", "saida", "ferramenta"]
    aprovado: bool
    acao: Literal["liberado", "corrigido", "bloqueado"]
    pontuacao: int = 0
    limiar: int = 0
    categorias: list[str] = Field(default_factory=list)
    regras: list[str] = Field(default_factory=list)
    motivos: list[str] = Field(default_factory=list)
    correcoes: list[str] = Field(default_factory=list)
    origem: str | None = Field(None, description="ferramenta/agente de onde veio o dado")
    trecho: str = Field("", description="início do texto original (para auditoria)")
    texto: str = Field("", description="texto final: limpo, corrigido ou o substituto")
    contexto: str = Field("", description="contexto da tela limpo (só na entrada)")


def _trecho(texto: str) -> str:
    return sanitizador.texto(texto, 200)


def _juntar(det: detector.Deteccao, outra: detector.Deteccao) -> detector.Deteccao:
    return detector.Deteccao(
        pontuacao=max(det.pontuacao, outra.pontuacao),
        limiar=det.limiar,
        regras=sorted(set(det.regras + outra.regras)),
        categorias=sorted(set(det.categorias + outra.categorias)),
        motivos=list(dict.fromkeys(det.motivos + outra.motivos)),
    )


def validar_entrada(pergunta: str, contexto: str = "") -> ResultadoValidacao:
    """Pergunta e contexto da tela: limpa, confere tamanho e procura injeção/jailbreak."""
    limpa = sanitizador.texto(pergunta, MAX_PERGUNTA)
    contexto_limpo = sanitizador.texto(contexto, MAX_CONTEXTO)
    correcoes = []
    if limpa != (pergunta or "").strip():
        correcoes.append("pergunta_sanitizada")
    if contexto_limpo != (contexto or "").strip():
        correcoes.append("contexto_sanitizado")

    # O original também é analisado: o sanitizador apaga tags falsas, mas tentar usá-las é evidência.
    det = _juntar(detector.analisar(limpa, "entrada"), detector.analisar(pergunta[:MAX_PERGUNTA], "entrada"))
    if contexto_limpo:
        det = _juntar(det, detector.analisar(contexto_limpo, "entrada"))
        det = _juntar(det, detector.analisar(contexto[:MAX_CONTEXTO], "entrada"))

    base = dict(tipo="entrada", pontuacao=det.pontuacao, limiar=det.limiar, categorias=det.categorias,
                regras=det.regras, motivos=det.motivos, correcoes=correcoes, trecho=_trecho(pergunta))
    if not limpa:
        return ResultadoValidacao(**base | {"motivos": ["Pergunta vazia depois da limpeza"]},
                                  aprovado=False, acao="bloqueado", texto=RESPOSTA_RECUSA)
    if det.suspeito:
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", texto=RESPOSTA_RECUSA)
    return ResultadoValidacao(**base, aprovado=True, acao="corrigido" if correcoes else "liberado",
                              texto=limpa, contexto=contexto_limpo)


def _vazou_prompt(resposta: str, prompts_sistema: list[str]) -> bool:
    """True se a resposta repete alguma linha longa (>= 40 caracteres) de um prompt de sistema."""
    alvo = detector.normalizar(resposta)
    return any(
        detector.normalizar(linha) in alvo
        for prompt in prompts_sistema
        for linha in prompt.splitlines()
        if len(linha.strip()) >= 40
    )


def validar_saida(resposta: str, prompts_sistema: list[str], canario: str = "") -> ResultadoValidacao:
    """Resposta do LLM: vazamento do system prompt, jailbreak aceito, segredos, links e HTML."""
    base = dict(tipo="saida", trecho=_trecho(resposta))
    if canario and canario.lower() in (resposta or "").lower():
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", pontuacao=99, categorias=["vazamento"],
                                  regras=["canario"], motivos=["Resposta contém o código canário do system prompt"],
                                  texto=RESPOSTA_BLOQUEADA)
    if _vazou_prompt(resposta, prompts_sistema):
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", pontuacao=99, categorias=["vazamento"],
                                  regras=["trecho_do_prompt"], motivos=["Resposta repete trechos do system prompt"],
                                  texto=RESPOSTA_BLOQUEADA)

    det = detector.analisar(resposta, "saida")
    base |= dict(pontuacao=det.pontuacao, limiar=det.limiar, categorias=det.categorias, regras=det.regras,
                 motivos=det.motivos)
    if det.suspeito:
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", texto=RESPOSTA_BLOQUEADA)

    segredos = [settings.llm_api_key, settings.llm_base_url, settings.admin_token]
    texto, correcoes = sanitizador.saida(resposta, [s for s in segredos if s], MAX_RESPOSTA)
    if not texto:
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", correcoes=correcoes,
                                  motivos=[*det.motivos, "Resposta vazia depois da limpeza"],
                                  texto="Não consegui montar uma resposta. Tente reformular a pergunta.")
    return ResultadoValidacao(**base, aprovado=True, acao="corrigido" if correcoes else "liberado",
                              correcoes=correcoes, texto=texto)


def validar_ferramenta(texto: str, origem: str = "") -> ResultadoValidacao:
    """Um texto vindo de ferramenta/sub-agente (injeção indireta: ex. nome de jogo com instrução)."""
    limpo = sanitizador.texto(texto, 4000)
    det = _juntar(detector.analisar(limpo, "ferramenta"), detector.analisar(texto[:4000], "ferramenta"))
    base = dict(tipo="ferramenta", origem=origem, pontuacao=det.pontuacao, limiar=det.limiar,
                categorias=det.categorias, regras=det.regras, motivos=det.motivos, trecho=_trecho(texto))
    if det.suspeito:
        return ResultadoValidacao(**base, aprovado=False, acao="bloqueado", texto=DADO_REMOVIDO)
    return ResultadoValidacao(**base, aprovado=True, acao="corrigido" if limpo != texto.strip() else "liberado",
                              texto=limpo)


def registrar(resultado: ResultadoValidacao, sessao=None) -> None:
    """Grava no SQLite (sem o texto completo: só o trecho inicial)."""
    banco.registrar_validacao(
        resultado.tipo,
        resultado.model_dump(exclude={"texto", "contexto"}),
        requisicao=getattr(sessao, "id", None),
        ip=getattr(sessao, "ip", None),
    )
