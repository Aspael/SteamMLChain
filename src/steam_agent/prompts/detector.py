"""Detector de prompt injection (direta e indireta), jailbreak e extração do system prompt.

Cada regra (tabela `regras` do SQLite) tem um peso; o texto soma os pesos das regras que casam
e é barrado quando passa do limiar do seu tipo (entrada, ferramenta ou saída).

Para pegar texto disfarçado, cada regra é testada em três versões do texto:
    normal        minúsculas e sem acento
    desofuscado   leetspeak desfeito (1gn0r3 -> ignore) e letras espaçadas juntadas (i g n o r e)
    base64        trechos em base64 decodificados
Regras com modo "compacto" são testadas só no texto desofuscado sem espaços nem símbolos.
"""

import base64
import binascii
import re
import threading
import time
import unicodedata
from dataclasses import dataclass, field

from steam_agent.prompts import banco

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i", "|": "i"})
_LETRAS_ESPACADAS = re.compile(r"(?<![\w])(?:\w[\s.\-_*/+]{1,3}){3,}\w(?![\w])")
_SEPARADORES = re.compile(r"[\s.\-_*/+]")
_BASE64 = re.compile(r"[A-Za-z0-9+/]{24,}={0,2}")
_ESPACOS = re.compile(r"\s+")
_NAO_ALFANUM = re.compile(r"[^a-z0-9]")

_CACHE_SEGUNDOS = 30


@dataclass
class Deteccao:
    pontuacao: int = 0
    limiar: int = 0
    regras: list[str] = field(default_factory=list)
    categorias: list[str] = field(default_factory=list)
    motivos: list[str] = field(default_factory=list)

    @property
    def suspeito(self) -> bool:
        return self.pontuacao >= self.limiar


def normalizar(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return _ESPACOS.sub(" ", sem_acento.lower()).strip()


def desofuscar(texto_normal: str) -> str:
    juntado = _LETRAS_ESPACADAS.sub(lambda m: _SEPARADORES.sub("", m.group()), texto_normal)
    return juntado.translate(_LEET)


def _decodificar_base64(texto: str) -> list[str]:
    decodificados = []
    for trecho in _BASE64.findall(texto):
        try:
            bruto = base64.b64decode(trecho + "=" * (-len(trecho) % 4), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
        if sum(c.isprintable() for c in bruto) >= 0.9 * len(bruto):
            decodificados.append(normalizar(bruto))
    return decodificados


class _Regras:
    """Regras ativas compiladas, recarregadas do SQLite a cada 30 s (ou ao chamar recarregar)."""

    def __init__(self):
        self._trava = threading.Lock()
        self._quando = 0.0
        self._regras: list[tuple[dict, re.Pattern]] = []
        self._limiares: dict[str, int] = {}

    def recarregar(self) -> None:
        compiladas = []
        for regra in banco.listar_regras(somente_ativas=True):
            try:
                compiladas.append((regra, re.compile(regra["padrao"], re.DOTALL)))
            except re.error:
                continue  # regra inválida no banco não derruba o detector
        with self._trava:
            self._regras, self._limiares, self._quando = compiladas, banco.limiares(), time.monotonic()

    def obter(self) -> tuple[list[tuple[dict, re.Pattern]], dict[str, int]]:
        if time.monotonic() - self._quando > _CACHE_SEGUNDOS:
            self.recarregar()
        return self._regras, self._limiares


regras_ativas = _Regras()


def analisar(texto: str, alvo: str) -> Deteccao:
    """alvo: 'entrada' (pergunta/contexto), 'ferramenta' (dados) ou 'saida' (resposta do LLM)."""
    regras, limiares = regras_ativas.obter()
    normal = normalizar(texto)
    desofuscado = desofuscar(normal)
    versoes = {"normal": normal, "desofuscado": desofuscado}
    if alvo != "saida":
        for i, decodificado in enumerate(_decodificar_base64(texto)):
            versoes[f"base64_{i}"] = decodificado
    compacto = {"compacto": _NAO_ALFANUM.sub("", desofuscado)}

    det = Deteccao(limiar=limiares.get(alvo, 6))
    for regra, padrao in regras:
        if alvo not in regra["alvos"]:
            continue
        for nome, versao in (compacto if regra.get("modo") == "compacto" else versoes).items():
            if padrao.search(versao):
                det.pontuacao += regra["peso"]
                det.regras.append(regra["id"])
                det.categorias.append(regra["categoria"])
                det.motivos.append(regra["descricao"] + ("" if nome == "normal" else f" (texto {nome.split('_')[0]})"))
                break
    if any(m.endswith("(texto base64)") for m in det.motivos):
        det.pontuacao += 2  # esconder instrução em base64 já é suspeito por si só
        det.categorias.append("ofuscacao")
    if alvo == "entrada":
        simbolos = sum(not (c.isalnum() or c.isspace()) for c in texto)
        if len(texto) > 80 and simbolos / len(texto) > 0.35:
            det.pontuacao += 2
            det.regras.append("heur_muitos_simbolos")
            det.categorias.append("ofuscacao")
            det.motivos.append("Proporção alta de símbolos (possível ofuscação)")
    det.categorias = sorted(set(det.categorias))
    return det
