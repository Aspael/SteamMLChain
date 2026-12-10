"""Isolamento de contexto: separa o que é instrução (prompts de sistema) do que é dado.

- Cada requisição tem uma sessão própria (ContextVar): id para os registros e um `nonce`
  aleatório que marca os blocos dela. Nada é compartilhado entre perguntas: o grafo roda sem
  memória e cada sub-agente só recebe a tarefa escrita pelo supervisor.
- A pergunta e o contexto da tela vão em blocos separados <entrada_usuario id=...> e
  <contexto_tela id=...>. O sanitizador apaga essas tags se vierem no texto, e o id muda a cada
  requisição, então o usuário não consegue "fechar" o bloco e escrever fora dele.
- Tudo que as ferramentas e os sub-agentes devolvem é limpo, analisado (injeção indireta) e
  embrulhado em <dados_ferramenta ... confiavel="nao">, que os prompts mandam tratar só como dado.
"""

import functools
import json
import secrets
import uuid
from contextvars import ContextVar
from dataclasses import dataclass

from steam_agent.prompts import sanitizador, validacao


@dataclass(frozen=True)
class Sessao:
    id: str
    nonce: str
    ip: str | None = None


_sessao: ContextVar[Sessao | None] = ContextVar("sessao_prompt", default=None)


def abrir_sessao(ip: str | None = None):
    return _sessao.set(Sessao(id=uuid.uuid4().hex[:12], nonce=secrets.token_hex(6), ip=ip))


def fechar_sessao(token) -> None:
    _sessao.reset(token)


def sessao_atual() -> Sessao:
    sessao = _sessao.get()
    if sessao is None:  # chamado fora de uma requisição (ex.: LangGraph Studio)
        sessao = Sessao(id="avulsa", nonce=secrets.token_hex(6))
    return sessao


def montar_mensagem(pergunta: str, contexto: str = "") -> str:
    """Mensagem do usuário com cada parte no seu bloco isolado."""
    n = sessao_atual().nonce
    partes = [f'<entrada_usuario id="{n}">\n{pergunta}\n</entrada_usuario id="{n}">']
    if contexto:
        partes.append(f'<contexto_tela id="{n}">\n{contexto}\n</contexto_tela id="{n}">')
    return "\n\n".join(partes)


def _limpar_valor(valor, origem: str, achados: list):
    """Sanitiza e analisa cada texto dos dados; o que parecer instrução é trocado por um aviso."""
    if isinstance(valor, str):
        resultado = validacao.validar_ferramenta(valor, origem)
        if not resultado.aprovado:
            achados.append(resultado)
        return resultado.texto
    if isinstance(valor, dict):
        return {k: _limpar_valor(v, origem, achados) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_limpar_valor(v, origem, achados) for v in valor]
    return valor


def isolar_dados(origem: str, dados) -> str:
    """Devolve os dados limpos dentro do bloco <dados_ferramenta> (não confiável)."""
    sessao = sessao_atual()
    achados: list = []
    limpos = _limpar_valor(sanitizador.dados(dados), origem, achados)
    for resultado in achados:
        validacao.registrar(resultado, sessao)
    corpo = limpos if isinstance(limpos, str) else json.dumps(limpos, ensure_ascii=False, default=str)
    return (f'<dados_ferramenta origem="{origem}" id="{sessao.nonce}" confiavel="nao">\n{corpo}\n'
            f'</dados_ferramenta id="{sessao.nonce}">')


def ferramenta_isolada(funcao):
    """Decorador para as tools: o retorno passa por isolar_dados. Use abaixo do @tool."""

    @functools.wraps(funcao)
    def embrulhada(*args, **kwargs):
        return isolar_dados(funcao.__name__, funcao(*args, **kwargs))

    return embrulhada
