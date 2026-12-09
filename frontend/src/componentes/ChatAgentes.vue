<script setup>
import { computed, nextTick, ref } from 'vue'
import { AGENTES, estado, executarPergunta } from '@/servicos/orquestrador'
import Icone from '@/componentes/Icone.vue'

const aberto = ref(false)
const agenteExpandido = ref(null)
const texto = ref('')
const historico = ref(null)
const naoLidas = ref(0)

const sugestoes = [
  'Quais RPGs são mais bem avaliados?',
  'Qual o preço médio dos indies?',
  'Um RPG indie de US$ 15 tende a ser bem avaliado?',
  'Gostei de Hades, o que mais jogar?',
]

const mensagens = ref([
  {
    autor: 'agente_supervisor',
    texto: 'Fala, jogador! Eu sou o Atlas. Me pergunte qualquer coisa sobre os jogos e eu chamo o agente certo.',
  },
])

const agentes = computed(() =>
  Object.entries(AGENTES).map(([id, a]) => {
    const trabalhando = estado.rodando && estado.agenteAtivo === id
    const passo = [...estado.passos].reverse().find((p) => p.agente === id && p.status === 'rodando')
    return {
      id,
      ...a,
      trabalhando,
      statusTexto: trabalhando ? (passo?.tipo === 'ferramenta' ? passo.titulo.replace('Ferramenta: ', 'Usando ') : 'Trabalhando...') : 'Online',
    }
  }),
)

async function rolar() {
  await nextTick()
  historico.value?.scrollTo({ top: historico.value.scrollHeight, behavior: 'smooth' })
}

function alternar() {
  aberto.value = !aberto.value
  if (aberto.value) {
    naoLidas.value = 0
    rolar()
  }
}

async function enviar(pergunta = texto.value) {
  pergunta = pergunta.trim()
  if (!pergunta || estado.rodando) return
  texto.value = ''
  mensagens.value.push({ autor: 'usuario', texto: pergunta })
  rolar()
  try {
    const resposta = await executarPergunta(pergunta)
    mensagens.value.push({
      autor: 'agente_supervisor',
      texto: resposta || '(sem resposta)',
      demo: estado.modo === 'demo',
      participantes: estado.visitados.filter((a) => a !== 'agente_supervisor'),
    })
  } catch (erro) {
    mensagens.value.push({ autor: 'agente_supervisor', texto: `Falha ao falar com os agentes: ${erro.message}`, erro: true })
  }
  if (!aberto.value) naoLidas.value++
  rolar()
}
</script>

<template>
  <aside class="chat" :class="{ aberto }">
    <!-- Barra (sempre visível) -->
    <header @click="alternar">
      <div class="avatares-mini">
        <span v-for="a in agentes" :key="a.id" class="mini" :style="{ borderColor: a.trabalhando ? '#a4d007' : '#57cbde' }">
          <Icone :nome="a.icone" :tamanho="13" />
        </span>
      </div>
      <div class="titulo">
        <strong><Icone nome="chat" :tamanho="13" /> AGENTES &amp; CHAT</strong>
        <small>{{ agentes.length }} agentes online</small>
      </div>
      <span v-if="naoLidas" class="badge">{{ naoLidas }}</span>
      <span class="seta"><Icone :nome="aberto ? 'seta-baixo' : 'seta-cima'" :tamanho="16" /></span>
    </header>

    <div v-show="aberto" class="corpo">
      <!-- Lista de agentes (estilo lista de amigos) -->
      <section class="lista">
        <div class="grupo"><Icone nome="usuarios" :tamanho="12" /> Disponíveis ({{ agentes.length }})</div>
        <div v-for="a in agentes" :key="a.id">
          <button
            class="agente" :class="{ trabalhando: a.trabalhando, expandido: agenteExpandido === a.id }"
            @click="agenteExpandido = agenteExpandido === a.id ? null : a.id"
          >
            <span class="avatar" :style="{ background: `linear-gradient(135deg, ${a.cor}, #0e141b)` }"><Icone :nome="a.icone" :tamanho="18" /></span>
            <span class="dados">
              <span class="nome">{{ a.nome }} <em>· {{ a.papel }}</em></span>
              <span class="status">{{ a.statusTexto }}</span>
            </span>
            <span class="info"><Icone nome="info" :tamanho="15" /></span>
          </button>
          <div v-if="agenteExpandido === a.id" class="ficha">
            <p>{{ a.funcao }}</p>
            <div class="ferramentas">
              <span v-for="f in a.ferramentas" :key="f" class="tag">{{ f }}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- Conversa -->
      <section ref="historico" class="historico">
        <div v-for="(m, i) in mensagens" :key="i" :class="['msg', m.autor === 'usuario' ? 'eu' : 'bot', { erro: m.erro }]">
          <div class="autor" :style="{ color: AGENTES[m.autor]?.cor }">
            <Icone :nome="m.autor === 'usuario' ? 'usuario' : AGENTES[m.autor].icone" :tamanho="12" />
            {{ m.autor === 'usuario' ? 'Você' : AGENTES[m.autor].nome }}
            <span v-if="m.demo" class="selo-demo">DEMO</span>
          </div>
          <p>{{ m.texto }}</p>
          <div v-if="m.participantes?.length" class="ajuda">
            com ajuda de
            <b v-for="p in m.participantes" :key="p" :style="{ color: AGENTES[p].cor }">{{ AGENTES[p].nome }}</b>
          </div>
        </div>
        <div v-if="estado.rodando" class="msg bot digitando">
          <span class="pontos"><i /><i /><i /></span>
          {{ estado.agenteAtivo ? `${AGENTES[estado.agenteAtivo].nome} está trabalhando...` : 'Atlas está pensando...' }}
        </div>
      </section>

      <div class="sugestoes">
        <button v-for="s in sugestoes" :key="s" :disabled="estado.rodando" @click="enviar(s)">{{ s }}</button>
      </div>

      <form class="entrada" @submit.prevent="enviar()">
        <input v-model="texto" placeholder="Mensagem para os agentes..." :disabled="estado.rodando" />
        <button class="btn" :disabled="estado.rodando || !texto.trim()" title="Enviar"><Icone nome="enviar" :tamanho="16" /></button>
      </form>
    </div>
  </aside>
</template>

<style scoped>
.chat {
  position: fixed;
  right: 1rem;
  bottom: 0;
  width: 360px;
  z-index: 60;
  background: #1e2329;
  border: 1px solid #000;
  border-bottom: none;
  border-radius: 4px 4px 0 0;
  box-shadow: 0 0 0 1px #2f3a45, 0 -6px 24px rgba(0, 0, 0, 0.6);
  font-size: 0.85rem;
}

header {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.5rem 0.7rem;
  background: linear-gradient(90deg, #2b3d52, #1e2329);
  cursor: pointer;
  user-select: none;
}
.titulo { display: flex; flex-direction: column; flex: 1; line-height: 1.15; }
.titulo strong { display: flex; align-items: center; gap: 0.35rem; color: #fff; font-size: 0.75rem; letter-spacing: 0.1em; }
.titulo small { color: #57cbde; font-size: 0.72rem; }
.avatares-mini { display: flex; }
.mini {
  width: 24px; height: 24px; margin-left: -6px; display: grid; place-items: center;
  font-size: 0.7rem; font-weight: 700; color: #fff; background: #2a475e; border: 2px solid; border-radius: 3px;
}
.mini:first-child { margin-left: 0; }
.badge { background: var(--verde-escuro); color: #fff; font-size: 0.7rem; font-weight: 700; padding: 0.05rem 0.45rem; border-radius: 9px; }
.seta { color: var(--texto-fraco); display: flex; }

.corpo { display: flex; flex-direction: column; height: min(560px, 75vh); }

.lista { border-bottom: 1px solid #0b0e11; padding: 0.3rem 0 0.4rem; background: #191d22; max-height: 45%; overflow-y: auto; }
.grupo { display: flex; align-items: center; gap: 0.35rem; font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--texto-fraco); padding: 0.3rem 0.8rem; }
.agente {
  width: 100%; display: flex; align-items: center; gap: 0.6rem; padding: 0.35rem 0.8rem;
  background: none; border: none; color: inherit; text-align: left; cursor: pointer;
}
.agente:hover, .agente.expandido { background: #2b3540; }
.avatar {
  width: 34px; height: 34px; flex-shrink: 0; display: grid; place-items: center; border-radius: 3px;
  font-weight: 700; color: #fff; border: 2px solid #57cbde; text-shadow: 0 1px 3px #000;
}
.trabalhando .avatar { border-color: var(--verde); box-shadow: 0 0 8px rgba(164, 208, 7, 0.6); }
.dados { display: flex; flex-direction: column; flex: 1; min-width: 0; line-height: 1.25; }
.nome { color: #57cbde; font-weight: 600; }
.nome em { color: var(--texto-fraco); font-weight: 400; font-style: normal; font-size: 0.75rem; }
.status { font-size: 0.72rem; color: #57cbde; opacity: 0.8; }
.trabalhando .nome, .trabalhando .status { color: #90ba3c; }
.info { color: var(--texto-fraco); display: flex; }
.agente:hover .info { color: var(--destaque); }
.ficha { margin: 0 0.8rem 0.4rem 3.4rem; padding: 0.5rem 0.6rem; background: rgba(0, 0, 0, 0.3); border-radius: 3px; }
.ficha p { margin: 0 0 0.4rem; color: var(--texto); font-size: 0.78rem; line-height: 1.4; }
.ferramentas { display: flex; flex-wrap: wrap; gap: 0.25rem; }

.historico { flex: 1; overflow-y: auto; padding: 0.7rem; display: flex; flex-direction: column; gap: 0.6rem; }
.msg { max-width: 88%; padding: 0.45rem 0.65rem; border-radius: 3px; background: #2b3540; animation: surge 0.2s ease-out; }
.msg.eu { align-self: flex-end; background: #2c5274; }
.msg.erro { background: rgba(240, 124, 124, 0.15); color: var(--vermelho); }
.autor { font-size: 0.7rem; font-weight: 600; margin-bottom: 0.15rem; display: flex; gap: 0.35rem; align-items: center; }
.eu .autor { color: var(--verde); justify-content: flex-end; }
.msg p { margin: 0; line-height: 1.4; white-space: pre-wrap; }
.ajuda { margin-top: 0.3rem; font-size: 0.7rem; color: var(--texto-fraco); display: flex; gap: 0.3rem; }
.digitando { color: var(--texto-fraco); font-style: italic; font-size: 0.78rem; background: none; padding-left: 0; }
.pontos { display: inline-flex; gap: 3px; margin-right: 0.3rem; }
.pontos i { width: 5px; height: 5px; border-radius: 50%; background: var(--destaque); animation: quica 0.9s infinite; }
.pontos i:nth-child(2) { animation-delay: 0.15s; }
.pontos i:nth-child(3) { animation-delay: 0.3s; }

.sugestoes { display: flex; gap: 0.3rem; padding: 0 0.7rem 0.5rem; overflow-x: auto; }
.sugestoes button {
  flex-shrink: 0; background: rgba(103, 193, 245, 0.1); color: var(--destaque);
  border: 1px solid rgba(103, 193, 245, 0.25); border-radius: 2px; padding: 0.25rem 0.5rem; font-size: 0.72rem; cursor: pointer;
}
.sugestoes button:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.sugestoes button:disabled { opacity: 0.4; }

.entrada { display: flex; gap: 0.4rem; padding: 0.5rem 0.7rem 0.7rem; border-top: 1px solid #0b0e11; }
.entrada input { flex: 1; padding: 0.5rem 0.6rem; }
.entrada .btn { padding: 0.4rem 0.8rem; display: flex; align-items: center; }

@keyframes surge { from { opacity: 0; transform: translateY(4px); } }
@keyframes quica { 50% { transform: translateY(-4px); opacity: 0.5; } }

@media (max-width: 600px) {
  .chat { left: 0.5rem; right: 0.5rem; width: auto; }
}
</style>
