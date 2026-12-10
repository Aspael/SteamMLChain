import json
import queue
import threading

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from steam_agent.api import limite
from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.schemas import Pergunta
from steam_agent.config.settings import settings
from steam_agent.orchestrator import grafo

router = APIRouter(tags=["chat"])

_FIM = object()


@router.post("/stream")
def conversar(entrada: Pergunta, request: Request, _=Depends(exigir_recursos)):
    """Roda a pergunta no orquestrador (LangGraph) e transmite cada passo como NDJSON
    (uma linha JSON por evento). Formato dos eventos: ver orchestrator/eventos.py.

    Sem login, o uso do LLM é limitado por IP (por minuto e por dia), por um teto diário
    do site inteiro e por quantas perguntas rodam ao mesmo tempo (ver api/limite.py).
    """
    if not settings.llm_configurado():
        raise HTTPException(503, "O modelo de IA não está configurado no servidor.")

    ip = limite.ip_do_cliente(request)
    if motivo := limite.chat_simultaneos.ocupar(ip):
        raise HTTPException(429, motivo, headers={"Retry-After": "5"})
    try:
        limite.chat_por_ip.exigir(ip, "Você atingiu o limite de perguntas aos agentes.")
        limite.chat_global.exigir("site", "O limite diário de perguntas do site foi atingido.")
    except HTTPException:
        limite.chat_simultaneos.liberar(ip)
        raise

    fila: queue.Queue = queue.Queue()

    def trabalhar():
        try:
            grafo.executar_pergunta(entrada.pergunta, fila.put, contexto=entrada.contexto, ip=ip,
                                   idioma_resposta=entrada.idioma)
        except Exception:  # noqa: BLE001 - o erro já foi emitido como evento
            pass
        finally:
            limite.chat_simultaneos.liberar(ip)
            fila.put(_FIM)

    threading.Thread(target=trabalhar, name="chat", daemon=True).start()

    def transmitir():
        while (evento := fila.get()) is not _FIM:
            yield json.dumps(evento, ensure_ascii=False) + "\n"

    return StreamingResponse(
        transmitir(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
