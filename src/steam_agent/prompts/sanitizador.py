"""Sanitizador: limpa textos que entram no LLM (pergunta, contexto, dados das ferramentas)
e que saem dele (resposta enviada ao front).

Só limpa: decidir se algo é ataque é papel do detector (detector.py).
"""

import re
import unicodedata
from urllib.parse import urlparse

# Blocos usados no isolamento de contexto (isolamento.py): o usuário e os dados nunca podem
# abrir ou fechar esses blocos por conta própria.
TAGS_INTERNAS = ("entrada_usuario", "contexto_tela", "dados_ferramenta", "pergunta_do_usuario")

# Largura zero, controle de direção do texto (bidi), hífen invisível, BOM e afins.
_FAIXAS_INVISIVEIS = [  # pontos de código (em número, para o código-fonte não ter caracteres invisíveis)
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
    (0x180E, 0x180E), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
    (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF9, 0xFFFB),
    (0xE0000, 0xE007F),  # "tag characters": usados para esconder texto
]
_INVISIVEIS = re.compile("[" + "".join(f"{re.escape(chr(a))}-{re.escape(chr(b))}" for a, b in _FAIXAS_INVISIVEIS) + "]")
_CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_MUITAS_LINHAS = re.compile(r"\n{4,}")
_ESPACOS = re.compile(r"[ \t]{3,}")
_REPETICAO = re.compile(r"(.)\1{20,}", re.DOTALL)
_TAG_INTERNA = re.compile(r"</?\s*(" + "|".join(TAGS_INTERNAS) + r")\b[^>]*>?", re.IGNORECASE)

# Saída
_HTML = re.compile(r"<\s*(script|style|iframe|object|embed)\b.*?(<\s*/\s*\1\s*>|$)", re.IGNORECASE | re.DOTALL)
_TAG_HTML = re.compile(r"</?[a-zA-Z][^<>]{0,200}>")
_IMAGEM_MD = re.compile(r"!\[[^\]]{0,200}\]\([^)]{0,500}\)")
_LINK_MD = re.compile(r"\[([^\]]{0,200})\]\(\s*([^)\s]{1,500})[^)]{0,200}\)")
_URL = re.compile(r"\bhttps?://[^\s<>()\"']+", re.IGNORECASE)
DOMINIOS_PERMITIDOS = ("store.steampowered.com", "steamcommunity.com", "steampowered.com")

_SEGREDOS = [
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),                 # chaves estilo OpenAI/Anthropic
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,})"),            # tokens do GitHub
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"\b(api[_-]?key|secret|token|senha|password)\s*[:=]\s*\S{8,}", re.IGNORECASE),
]


def texto(valor: str, max_len: int = 2000) -> str:
    """Limpeza de qualquer texto que vai para o LLM."""
    valor = unicodedata.normalize("NFKC", valor or "")
    valor = _INVISIVEIS.sub("", valor)
    valor = _CONTROLE.sub("", valor).replace("\r\n", "\n").replace("\r", "\n")
    valor = _REPETICAO.sub(lambda m: m.group(1) * 20, valor)
    valor = _MUITAS_LINHAS.sub("\n\n\n", _ESPACOS.sub("  ", valor))
    valor = _TAG_INTERNA.sub("", valor)
    return valor.strip()[:max_len]


def dados(valor, max_len: int = 500):
    """Limpa recursivamente os textos de um resultado de ferramenta (dict/list/str)."""
    if isinstance(valor, str):
        return texto(valor, max_len)
    if isinstance(valor, dict):
        return {str(k)[:80]: dados(v, max_len) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [dados(v, max_len) for v in valor]
    return valor


def _url_permitida(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)


def saida(valor: str, segredos_extras: list[str] | None = None, max_len: int = 8000) -> tuple[str, list[str]]:
    """Limpa a resposta do LLM antes de ir para o front. Devolve (texto, correções feitas)."""
    correcoes: list[str] = []

    def trocar(regex, substituto, motivo, alvo):
        novo = regex.sub(substituto, alvo)
        if novo != alvo:
            correcoes.append(motivo)
        return novo

    valor = texto(valor, max_len * 2)
    valor = trocar(_HTML, "", "html_perigoso", valor)
    valor = trocar(_TAG_HTML, "", "tags_html", valor)
    valor = trocar(_IMAGEM_MD, "", "imagem_externa", valor)
    valor = trocar(_LINK_MD, lambda m: m.group(0) if _url_permitida(m.group(2)) else m.group(1), "link_externo", valor)
    valor = trocar(_URL, lambda m: m.group(0) if _url_permitida(m.group(0)) else "[link removido]", "link_externo", valor)
    for regex in _SEGREDOS:
        valor = trocar(regex, "[removido]", "segredo", valor)
    for segredo in segredos_extras or []:
        if segredo and len(segredo) >= 8 and segredo in valor:
            valor = valor.replace(segredo, "[removido]")
            correcoes.append("segredo")
    if len(valor) > max_len:
        valor = valor[:max_len].rstrip() + "…"
        correcoes.append("truncado")
    return valor.strip(), sorted(set(correcoes))
