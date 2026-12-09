import json
import queue
import threading

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from steam_agent.api.dependencias import exigir_recursos
from steam_agent.api.schemas import Pergunta
from steam_agent.config.settings import settings
from steam_agent.orchestrator import grafo

router = APIRouter(tags=["chat"])

_FIM = object()


@router.post("/stream")
def conversar(entrada: Pergunta, _=Depends(exigir_recursos)):
    """Roda a pergunta no orquestrador (LangGraph) e transmite cada passo como NDJSON
    (uma linha JSON por evento). Formato dos eventos: ver orchestrator/eventos.py.
    """
    if not settings.llm_configurado():
        raise HTTPException(503, f"LLM não configurado: defina a chave do provedor '{settings.llm_provedor}' no .env")

    fila: queue.Queue = queue.Queue()

    def trabalhar():
        try:
            grafo.executar_pergunta(entrada.pergunta, fila.put)
        except Exception:  # noqa: BLE001 - o erro já foi emitido como evento
            pass
        finally:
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
