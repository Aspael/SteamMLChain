"""Administração da segurança dos prompts (regras, limiares e registro das validações).

Só funciona com ADMIN_TOKEN definido no servidor, enviado no cabeçalho X-Admin-Token.
Sem o token configurado, todas as rotas respondem 404 (nem aparecem como existentes).
Não são usadas pelo front: chame com curl/Insomnia, ex.:

    curl -H "X-Admin-Token: $ADMIN_TOKEN" https://.../seguranca/validacoes?aprovado=false
"""

import re
import secrets
import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from steam_agent import prompts
from steam_agent.api import limite
from steam_agent.api.schemas import Limiares, RegraAlteracao, RegraNova, TextoParaValidar
from steam_agent.config.settings import settings
from steam_agent.prompts import banco, detector, validacao

_tentativas = limite.Limitador([(10, limite.MINUTO)])  # tentativas erradas de token (força bruta)


def exigir_admin(x_admin_token: str = Header("", alias="X-Admin-Token")) -> None:
    if not settings.admin_token:
        raise HTTPException(404, "Not Found")
    if _tentativas.bloqueado("admin"):  # muitas tentativas erradas: recusa tudo por 1 min
        raise HTTPException(429, "Muitas tentativas.")
    if not secrets.compare_digest(x_admin_token.encode(), settings.admin_token.encode()):
        _tentativas.tentar("admin")
        raise HTTPException(401, "Token inválido")


router = APIRouter(tags=["seguranca"], dependencies=[Depends(exigir_admin)], include_in_schema=False)


@router.get("/resumo")
def resumo() -> dict:
    """Quantas validações, bloqueios e as regras mais acionadas."""
    return {**banco.resumo(), "limiares": banco.limiares()}


@router.get("/validacoes")
def listar_validacoes(
    tipo: Literal["entrada", "saida", "ferramenta"] | None = None,
    aprovado: bool | None = None,
    limite_: int = Query(50, ge=1, le=500, alias="limite"),
    offset: int = Query(0, ge=0),
) -> list[dict]:
    """Registro das validações (resultado completo em JSON), mais recentes primeiro."""
    return banco.listar_validacoes(tipo, aprovado, limite_, offset)


@router.get("/regras")
def listar_regras() -> list[dict]:
    return banco.listar_regras()


@router.post("/regras", status_code=201)
def criar_regra(regra: RegraNova) -> dict:
    try:
        re.compile(regra.padrao)
    except re.error as erro:
        raise HTTPException(400, f"Regex inválida: {erro}") from erro
    try:
        nova = banco.salvar_regra(regra.model_dump())
    except sqlite3.IntegrityError as erro:
        raise HTTPException(409, "Já existe uma regra com esse id") from erro
    detector.regras_ativas.recarregar()
    return nova


@router.patch("/regras/{regra_id}")
def alterar_regra(regra_id: str, campos: RegraAlteracao) -> dict:
    """Campos alterados aqui ficam marcados como editados: o regras_padrao.json não os sobrescreve."""
    try:
        regra = banco.atualizar_regra(regra_id, campos.model_dump())
    except banco.RegraObsoleta as erro:
        raise HTTPException(409, str(erro)) from erro
    if regra is None:
        raise HTTPException(404, "Regra não encontrada")
    detector.regras_ativas.recarregar()
    return regra


@router.post("/regras/{regra_id}/restaurar")
def restaurar_regra(regra_id: str) -> dict:
    """Desfaz as edições de uma regra padrão: volta a seguir o regras_padrao.json."""
    regra = banco.restaurar_regra(regra_id)
    if regra is None:
        raise HTTPException(404, "Regra padrão não encontrada")
    detector.regras_ativas.recarregar()
    return regra


@router.delete("/regras/{regra_id}", status_code=204)
def remover_regra(regra_id: str) -> None:
    if not banco.remover_regra(regra_id):
        raise HTTPException(404, "Regra não encontrada ou é padrão (padrão só pode ser desativada)")
    detector.regras_ativas.recarregar()


@router.get("/limiares")
def obter_limiares() -> dict:
    return banco.limiares()


@router.put("/limiares")
def alterar_limiares(novos: Limiares) -> dict:
    atuais = banco.definir_limiares(novos.model_dump())
    detector.regras_ativas.recarregar()
    return atuais


@router.post("/limiares/restaurar")
def restaurar_limiares() -> dict:
    """Volta os limiares aos valores do regras_padrao.json."""
    atuais = banco.restaurar_limiares()
    detector.regras_ativas.recarregar()
    return atuais


@router.post("/validar/entrada")
def testar_entrada(corpo: TextoParaValidar) -> dict:
    """Testa uma pergunta no validador de entrada (não grava no registro)."""
    return validacao.validar_entrada(corpo.texto, corpo.contexto).model_dump()


@router.post("/validar/saida")
def testar_saida(corpo: TextoParaValidar) -> dict:
    """Testa uma resposta no validador de saída (não grava no registro)."""
    prompts_sistema = [prompts.SUPERVISOR, prompts.DADOS, prompts.MODELO, prompts.RECOMENDACAO]
    return validacao.validar_saida(corpo.texto, prompts_sistema, prompts.CANARIO).model_dump()


@router.post("/validar/ferramenta")
def testar_ferramenta(corpo: TextoParaValidar) -> dict:
    """Testa um texto de dados (injeção indireta) no validador das ferramentas."""
    return validacao.validar_ferramenta(corpo.texto, "teste").model_dump()
