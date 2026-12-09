from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.schemas import Jogo, ListaJogos, Parecido
from steam_agent.data import catalogo
from steam_agent.data.recursos import Recursos

router = APIRouter(tags=["jogos"])


@router.get("/generos", response_model=list[str])
def listar_generos(rec: Recursos = Depends(exigir_recursos)):
    return catalogo.generos_disponiveis(rec)


@router.get("", response_model=ListaJogos)
def listar_jogos(
    busca: str = "",
    genero: str = "",
    ordem: Literal["avaliacao", "menor_preco", "maior_preco", "recentes", "nome"] = "avaliacao",
    limite: int = Query(24, ge=1, le=100),
    offset: int = Query(0, ge=0),
    rec: Recursos = Depends(exigir_recursos),
):
    try:
        return catalogo.buscar(rec, busca, genero, ordem, limite, offset)
    except ValueError as erro:
        raise HTTPException(400, str(erro)) from erro


@router.get("/{app_id}", response_model=Jogo)
def detalhar_jogo(app_id: int, rec: Recursos = Depends(exigir_recursos)):
    linha = catalogo.obter_jogo(rec, app_id)
    if linha is None:
        raise HTTPException(404, "Jogo não encontrado")
    return catalogo.jogo_para_dict(linha)


@router.get("/{app_id}/parecidos", response_model=list[Parecido])
def jogos_parecidos(app_id: int, limite: int = Query(4, ge=1, le=20), rec: Recursos = Depends(exigir_recursos)):
    linha = catalogo.obter_jogo(rec, app_id)
    if linha is None:
        raise HTTPException(404, "Jogo não encontrado")
    return catalogo.parecidos(rec, linha, limite)
