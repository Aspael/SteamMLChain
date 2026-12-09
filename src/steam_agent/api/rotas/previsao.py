from fastapi import APIRouter, Depends, HTTPException

from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.schemas import EntradaPrevisao, ResultadoPrevisao
from steam_agent.data.catalogo import GENEROS
from steam_agent.data.previsao import DescricaoJogo, prever
from steam_agent.data.recursos import Recursos

router = APIRouter(tags=["previsão"])


@router.post("", response_model=ResultadoPrevisao)
def prever_avaliacao(entrada: EntradaPrevisao, rec: Recursos = Depends(exigir_recursos)):
    """Chance de um jogo ser bem avaliado (>= 80% positivas), direto no modelo (sem LLM).

    `passos` traz as etapas executadas, para o painel do orquestrador no front.
    """
    desconhecidos = [g for g in entrada.generos if g not in GENEROS]
    if desconhecidos:
        raise HTTPException(400, f"Gêneros desconhecidos: {', '.join(desconhecidos)}")
    resultado = prever(rec, DescricaoJogo(**entrada.model_dump()))
    resultado["passos"] = [
        {"tipo": "agente_inicio", "agente": "agente_supervisor", "detalhe": "Rota /previsao (direto no modelo, sem LLM)", "ms": 0},
        {"tipo": "roteamento", "agente": "agente_supervisor", "destino": "agente_modelo", "detalhe": "Pedido de previsão", "ms": 0},
        {"tipo": "agente_inicio", "agente": "agente_modelo", "detalhe": f"Modelo {rec.info_modelo.get('nome')} v{rec.info_modelo.get('versao')}", "ms": 0},
        *resultado["passos"],
        {"tipo": "agente_fim", "agente": "agente_modelo", "detalhe": "Previsão pronta", "ms": 0},
        {"tipo": "agente_fim", "agente": "agente_supervisor", "detalhe": "Resultado enviado para a tela", "ms": 0},
    ]
    return resultado
