<script setup>
import { nextTick, ref } from 'vue'
import { AGENTES, estado, executarPergunta } from '@/servicos/orquestrador'

const sugestoes = [
  'Quais são os jogos de RPG mais bem avaliados?',
  'Qual o preço médio dos jogos indie?',
  'Quanto deveria custar um jogo de estratégia para Windows e Mac?',
  'Compare jogos de ação e aventura e simule um preço ideal',
]

const mensagens = ref([
  {
    autor: 'agente',
    texto: 'Olá, jogador! Sou o Steam Agent. Pergunte sobre jogos, estatísticas do dataset ou peça uma previsão do modelo.',
  },
])
const texto = ref('')
const historico = ref(null)

async function rolar() {
  await nextTick()
  historico.value?.scrollTo({ top: historico.value.scrollHeight, behavior: 'smooth' })
}

async function enviar(pergunta = texto.value) {
  pergunta = pergunta.trim()
  if (!pergunta || estado.rodando) return
  texto.value = ''
  mensagens.value.push({ autor: 'usuario', texto: pergunta })
  rolar()
  try {
    const resposta = await executarPergunta(pergunta)
    mensagens.value.push({ autor: 'agente', texto: resposta || '(sem resposta)', demo: estado.modo === 'demo' })
  } catch (erro) {
    mensagens.value.push({ autor: 'agente', texto: `Falha ao falar com os agentes: ${erro.message}`, erro: true })
  }
  rolar()
}
</script>

<template>
  <section class="chat">
    <div class="cabecalho">
      <h1>Chat com os agentes</h1>
      <p>O supervisor decide qual agente responde. Acompanhe cada passo no painel do orquestrador ↘</p>
    </div>

    <div class="janela cartao">
      <div ref="historico" class="historico">
        <div v-for="(m, i) in mensagens" :key="i" :class="['msg', m.autor, { erro: m.erro }]">
          <div class="avatar">{{ m.autor === 'usuario' ? 'EU' : '◈' }}</div>
          <div class="balao">
            <div class="autor">
              {{ m.autor === 'usuario' ? 'Você' : 'Steam Agent' }}
              <span v-if="m.demo" class="selo-demo">DEMO</span>
            </div>
            <p>{{ m.texto }}</p>
          </div>
        </div>

        <div v-if="estado.rodando" class="msg agente digitando">
          <div class="avatar">◈</div>
          <div class="balao">
            <div class="autor">Steam Agent</div>
            <p>
              <span class="pontos"><i /><i /><i /></span>
              {{ estado.agenteAtivo ? `${AGENTES[estado.agenteAtivo].nome} trabalhando...` : 'Pensando...' }}
            </p>
          </div>
        </div>
      </div>

      <div class="sugestoes">
        <button v-for="s in sugestoes" :key="s" class="chip" :disabled="estado.rodando" @click="enviar(s)">
          {{ s }}
        </button>
      </div>

      <form class="entrada" @submit.prevent="enviar()">
        <input v-model="texto" placeholder="Digite sua pergunta sobre jogos da Steam..." :disabled="estado.rodando" />
        <button class="btn btn-verde" :disabled="estado.rodando || !texto.trim()">Enviar</button>
      </form>
    </div>
  </section>
</template>

<style scoped>
.cabecalho { margin-bottom: 1.2rem; }
.cabecalho p { color: var(--texto-fraco); margin: 0.3rem 0 0; }
.janela { display: flex; flex-direction: column; height: calc(100vh - 260px); min-height: 420px; max-width: 820px; }
.historico { flex: 1; overflow-y: auto; padding: 1.2rem; display: flex; flex-direction: column; gap: 1rem; }

.msg { display: flex; gap: 0.75rem; max-width: 85%; animation: surge 0.25s ease-out; }
.msg.usuario { align-self: flex-end; flex-direction: row-reverse; }
.avatar {
  flex-shrink: 0;
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 3px;
  font-size: 0.8rem;
  font-weight: 700;
  background: linear-gradient(135deg, #2a475e, #0e141b);
  border: 2px solid var(--destaque);
  color: var(--destaque);
}
.usuario .avatar { border-color: var(--verde); color: var(--verde); }
.balao { background: rgba(0, 0, 0, 0.3); border-radius: 3px; padding: 0.55rem 0.8rem; }
.usuario .balao { background: rgba(102, 192, 244, 0.15); }
.erro .balao { background: rgba(240, 124, 124, 0.12); color: var(--vermelho); }
.autor { font-size: 0.75rem; color: var(--destaque); margin-bottom: 0.2rem; display: flex; gap: 0.4rem; align-items: center; }
.usuario .autor { color: var(--verde); justify-content: flex-end; }
.balao p { margin: 0; line-height: 1.45; white-space: pre-wrap; }

.digitando p { color: var(--texto-fraco); font-style: italic; }
.pontos { display: inline-flex; gap: 3px; margin-right: 0.4rem; }
.pontos i { width: 5px; height: 5px; border-radius: 50%; background: var(--destaque); animation: quica 0.9s infinite; }
.pontos i:nth-child(2) { animation-delay: 0.15s; }
.pontos i:nth-child(3) { animation-delay: 0.3s; }

.sugestoes { display: flex; flex-wrap: wrap; gap: 0.4rem; padding: 0 1.2rem 0.8rem; }
.chip {
  background: rgba(103, 193, 245, 0.1);
  color: var(--destaque);
  border: 1px solid rgba(103, 193, 245, 0.25);
  border-radius: 2px;
  padding: 0.3rem 0.6rem;
  font-size: 0.78rem;
  cursor: pointer;
}
.chip:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.chip:disabled { opacity: 0.4; cursor: not-allowed; }

.entrada { display: flex; gap: 0.6rem; padding: 0.9rem 1.2rem; border-top: 1px solid var(--borda); background: rgba(0, 0, 0, 0.2); }
.entrada input { flex: 1; }

@keyframes surge { from { opacity: 0; transform: translateY(6px); } }
@keyframes quica { 50% { transform: translateY(-4px); opacity: 0.5; } }
</style>
