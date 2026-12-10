// Progresso de uma geração em etapas (usado pelo componente ProgressoGeracao).
//   const progresso = criarProgresso()
//   progresso.iniciar('api'); ...; progresso.marcar('modelo'); ...; progresso.concluir()
import { reactive } from 'vue'

export function criarProgresso() {
  const estado = reactive({ ativo: false, atual: null, feitas: [], inicio: 0, duracao: 0, erro: '' })

  const fecharAtual = () => {
    if (estado.atual && !estado.feitas.includes(estado.atual)) estado.feitas.push(estado.atual)
  }

  return {
    estado,
    iniciar(etapa) {
      Object.assign(estado, { ativo: true, atual: etapa, feitas: [], inicio: performance.now(), duracao: 0, erro: '' })
    },
    marcar(etapa) {
      fecharAtual()
      estado.atual = etapa
    },
    concluir() {
      fecharAtual()
      Object.assign(estado, { ativo: false, atual: null, duracao: performance.now() - estado.inicio })
    },
    falhar(mensagem) {
      Object.assign(estado, { ativo: false, erro: mensagem, duracao: performance.now() - estado.inicio })
    },
  }
}

// Rola até o elemento só se ele não estiver bem visível (desconta o topo fixo).
export function rolarSeEscondido(elemento, folga = 140) {
  if (!elemento) return
  const { top, bottom } = elemento.getBoundingClientRect()
  if (top < folga || top > window.innerHeight * 0.55 || bottom < folga) {
    window.scrollTo({ top: window.scrollY + top - folga, behavior: 'smooth' })
  }
}

export function rolarAte(id, folga = 130) {
  const elemento = document.getElementById(id)
  if (elemento) window.scrollTo({ top: window.scrollY + elemento.getBoundingClientRect().top - folga, behavior: 'smooth' })
}

export const esperar = (ms) => new Promise((r) => setTimeout(r, ms))
