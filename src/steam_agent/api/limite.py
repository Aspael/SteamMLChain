"""Limite de requisições por IP (janela deslizante, em memória).

O sistema não tem login, então o IP é a única forma de separar quem está usando.
Fica tudo em memória: vale para uma instância só (o plano gratuito do Render) e zera
quando a API reinicia.
"""

import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request

from steam_agent.config.settings import settings

_MAX_CHAVES = 20_000  # teto de IPs guardados, para a memória não crescer sem limite


def ip_do_cliente(request: Request) -> str:
    """IP de quem fez a requisição.

    Atrás do proxy do Render, a conexão vem do proxy; o IP real está no cabeçalho
    X-Forwarded-For. Os itens da esquerda podem ser inventados pelo cliente, por isso
    pegamos o item que o proxy confiável acrescentou (contando da direita).
    """
    if settings.ip_cabecalho:
        bruto = request.headers.get(settings.ip_cabecalho, "")
        ips = [parte.strip() for parte in bruto.split(",") if parte.strip()]
        if ips:
            return ips[-min(settings.proxies_confiaveis, len(ips))]
    return request.client.host if request.client else "desconhecido"


class Limitador:
    """Regras do tipo "no máximo N chamadas a cada X segundos", por chave (IP)."""

    def __init__(self, regras: list[tuple[int, int]]):
        self.regras = [(maximo, janela) for maximo, janela in regras if maximo > 0]
        self._maior_janela = max((janela for _, janela in self.regras), default=0)
        self._maior_maximo = max((maximo for maximo, _ in self.regras), default=0)
        self._historico: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def bloqueado(self, chave: str) -> bool:
        """Consulta sem registrar chamada."""
        agora = time.monotonic()
        with self._trava:
            fila = self._historico.get(chave) or ()
            return any(sum(agora - t < janela for t in fila) >= maximo for maximo, janela in self.regras)

    def tentar(self, chave: str) -> int | None:
        """Registra uma chamada. Devolve None se pode seguir, ou os segundos até liberar."""
        if not self.regras:
            return None
        agora = time.monotonic()
        with self._trava:
            fila = self._historico.get(chave)
            if fila is None:
                if len(self._historico) >= _MAX_CHAVES:
                    self._limpar(agora)
                fila = self._historico[chave] = deque(maxlen=self._maior_maximo)
            while fila and agora - fila[0] >= self._maior_janela:
                fila.popleft()
            espera = 0.0
            for maximo, janela in self.regras:
                recentes = [t for t in fila if agora - t < janela]
                if len(recentes) >= maximo:
                    espera = max(espera, janela - (agora - recentes[-maximo]))
            if espera > 0:
                return max(1, math.ceil(espera))
            fila.append(agora)
            return None

    def exigir(self, chave: str, mensagem: str) -> None:
        espera = self.tentar(chave)
        if espera is not None:
            raise HTTPException(429, f"{mensagem} Tente de novo em {_tempo(espera)}.", headers={"Retry-After": str(espera)})

    def _limpar(self, agora: float) -> None:
        for chave in [c for c, f in self._historico.items() if not f or agora - f[-1] >= self._maior_janela]:
            del self._historico[chave]
        if len(self._historico) >= _MAX_CHAVES:  # ainda cheio: descarta os mais antigos
            for chave in sorted(self._historico, key=lambda c: self._historico[c][-1])[: _MAX_CHAVES // 10]:
                del self._historico[chave]

    def zerar(self) -> None:
        with self._trava:
            self._historico.clear()


class Simultaneos:
    """Quantas execuções podem rodar ao mesmo tempo: por IP e no total."""

    def __init__(self, por_chave: int, total: int):
        self.por_chave, self.total = por_chave, total
        self._ativos: dict[str, int] = {}
        self._trava = threading.Lock()

    def ocupar(self, chave: str) -> str | None:
        """Reserva uma vaga. Devolve None se conseguiu, ou o motivo da recusa."""
        with self._trava:
            if self.total > 0 and sum(self._ativos.values()) >= self.total:
                return "Os agentes estão ocupados com outras perguntas agora."
            if self.por_chave > 0 and self._ativos.get(chave, 0) >= self.por_chave:
                return "Espere a pergunta anterior terminar."
            self._ativos[chave] = self._ativos.get(chave, 0) + 1
            return None

    def liberar(self, chave: str) -> None:
        with self._trava:
            restante = self._ativos.get(chave, 0) - 1
            if restante > 0:
                self._ativos[chave] = restante
            else:
                self._ativos.pop(chave, None)

    def zerar(self) -> None:
        with self._trava:
            self._ativos.clear()


def _tempo(segundos: int) -> str:
    if segundos < 60:
        return f"{segundos} s"
    if segundos < 3600:
        return f"{math.ceil(segundos / 60)} min"
    return f"{math.ceil(segundos / 3600)} h"


MINUTO, DIA = 60, 86_400

# Chat com o LLM (cada pergunta gasta tokens): por IP e um teto diário para todo o site.
chat_por_ip = Limitador([(settings.chat_limite_minuto, MINUTO), (settings.chat_limite_dia, DIA)])
chat_global = Limitador([(settings.chat_limite_global_dia, DIA)])
chat_simultaneos = Simultaneos(por_chave=1, total=settings.chat_max_simultaneos)
# Teste forçado do LLM (/status/llm?forcar=true): também gasta tokens.
teste_llm_por_ip = Limitador([(1, MINUTO)])
# Todas as rotas (dataset, previsão...): folgado, só para barrar abuso.
geral_por_ip = Limitador([(settings.limite_geral_minuto, MINUTO)])


def zerar_tudo() -> None:
    for limitador in (chat_por_ip, chat_global, chat_simultaneos, teste_llm_por_ip, geral_por_ip):
        limitador.zerar()
