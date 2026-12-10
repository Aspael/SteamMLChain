<script setup>
// Chat com os agentes, sempre visível na página (não é mais um widget escondido).
// Com `contexto`, cada pergunta vai junto com o resultado da tela (chat de insights).
import { computed, nextTick, ref, watch } from 'vue'
import { AGENTES, estado, executarPergunta } from '@/servicos/orquestrador'

const props = defineProps({
  titulo: { type: String, default: 'Converse com os agentes' },
  descricao: { type: String, default: '' },
  boasVindas: { type: String, default: 'Oi! Eu sou o Atlas. Me pergunte qualquer coisa sobre os jogos e eu chamo o agente certo.' },
  sugestoes: { type: Array, default: () => [] },
  contexto: { type: String, default: '' },
  altura: { type: String, default: '380px' },
})

const texto = ref('')
const historico = ref(null)
const mensagens = ref([{ autor: 'agente_supervisor', texto: props.boasVindas }])

// Resultado novo na tela: recomeça a conversa.
watch(() => props.contexto, (novo, antigo) => {
  if (novo !== antigo) mensagens.value = [{ autor: 'agente_supervisor', texto: props.boasVindas }]
})

// Últimos passos do orquestrador, para a bolha de "pensando" mostrar o que está acontecendo.
const passosRecentes = computed(() => estado.passos.slice(-4))
watch(() => estado.passos.length, () => { if (estado.rodando) rolar() })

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
    const resposta = await executarPergunta(pergunta, { contexto: props.contexto })
    mensagens.value.push({
      autor: 'agente_supervisor',
      texto: resposta || '(sem resposta)',
      participantes: estado.visitados.filter((a) => a !== 'agente_supervisor'),
    })
  } catch (erro) {
    mensagens.value.push({ autor: 'agente_supervisor', texto: `Falha ao falar com os agentes: ${erro.message}`, erro: true })
  }
  rolar()
}
</script>

<template>
  <section class="chat cartao">
    <div class="titulo-secao">{{ titulo }}</div>
    <p v-if="descricao" class="descricao">{{ descricao }}</p>

    <div ref="historico" class="historico" :style="{ height: altura }">
      <div v-for="(m, i) in mensagens" :key="i" :class="['msg', m.autor === 'usuario' ? 'eu' : 'bot', { erro: m.erro }]">
        <div class="autor" :style="{ color: AGENTES[m.autor]?.cor }">
          
          {{ m.autor === 'usuario' ? 'Você' : AGENTES[m.autor].nome }}
        </div>
        <p>{{ m.texto }}</p>
        <div v-if="m.participantes?.length" class="ajuda">
          com ajuda de
          <b v-for="p in m.participantes" :key="p" :style="{ color: AGENTES[p].cor }">{{ AGENTES[p].nome }}</b>
        </div>
      </div>
      <div v-if="estado.rodando && mensagens[mensagens.length - 1]?.autor === 'usuario'" class="msg bot digitando">
        <div class="digitando-topo">
          <span class="pontos"><i /><i /><i /></span>
          {{ estado.agenteAtivo ? `${AGENTES[estado.agenteAtivo].nome} está trabalhando...` : 'Atlas está pensando...' }}
        </div>
        <ol v-if="passosRecentes.length" class="ao-vivo">
          <li v-for="p in passosRecentes" :key="p.id" :class="p.status">
            <span class="marca"><span v-if="p.status === 'rodando'" class="giro" /><template v-else>✓</template></span>
            <span :style="{ color: AGENTES[p.agente]?.cor }">{{ AGENTES[p.agente]?.nome ?? 'Sistema' }}</span>
            {{ p.titulo.replace(AGENTES[p.agente]?.nome ?? '', '').trim() }}
          </li>
        </ol>
      </div>
    </div>

    <div v-if="sugestoes.length" class="sugestoes">
      <span class="rotulo">Sugestões:</span>
      <button v-for="s in sugestoes" :key="s" type="button" :disabled="estado.rodando" @click="enviar(s)">{{ s }}</button>
    </div>

    <form class="entrada" @submit.prevent="enviar()">
      <input v-model="texto" placeholder="Escreva sua pergunta..." :disabled="estado.rodando" maxlength="500" />
      <button class="btn" :disabled="estado.rodando || !texto.trim()">Enviar</button>
    </form>
  </section>
</template>

<style scoped>
.chat { padding: 1.2rem; display: flex; flex-direction: column; font-size: 0.88rem; }
.descricao { margin: -0.3rem 0 0.8rem; color: var(--texto-fraco); font-size: 0.8rem; line-height: 1.45; }
.historico { overflow-y: auto; padding: 0.7rem; display: flex; flex-direction: column; gap: 0.6rem; background: rgba(0, 0, 0, 0.25); border-radius: 3px; }
.msg { max-width: 88%; padding: 0.5rem 0.7rem; border-radius: 3px; background: #2b3540; animation: surge 0.2s ease-out; }
.msg.eu { align-self: flex-end; background: #2c5274; }
.msg.erro { background: rgba(240, 124, 124, 0.15); color: var(--vermelho); }
.autor { font-size: 0.7rem; font-weight: 600; margin-bottom: 0.15rem; display: flex; gap: 0.35rem; align-items: center; }
.eu .autor { color: var(--verde); justify-content: flex-end; }
.msg p { margin: 0; line-height: 1.45; white-space: pre-wrap; }
.ajuda { margin-top: 0.3rem; font-size: 0.7rem; color: var(--texto-fraco); display: flex; gap: 0.3rem; }
.digitando { color: var(--texto-fraco); font-size: 0.78rem; background: rgba(102, 192, 244, 0.06); border: 1px dashed rgba(102, 192, 244, 0.3); min-width: 60%; }
.digitando-topo { display: flex; align-items: center; font-style: italic; }
.ao-vivo { list-style: none; margin: 0.45rem 0 0; padding: 0.4rem 0 0; border-top: 1px solid rgba(102, 192, 244, 0.15); display: flex; flex-direction: column; gap: 0.25rem; }
.ao-vivo li { display: flex; align-items: center; gap: 0.35rem; font-size: 0.74rem; animation: surge 0.2s ease-out; }
.ao-vivo li span:nth-child(2) { font-weight: 600; }
.ao-vivo .marca { display: grid; place-items: center; width: 14px; color: var(--verde); font-size: 0.7rem; }
.ao-vivo .giro { width: 9px; height: 9px; border: 2px solid var(--destaque); border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }
.pontos { display: inline-flex; gap: 3px; margin-right: 0.3rem; }
.pontos i { width: 5px; height: 5px; border-radius: 50%; background: var(--destaque); animation: quica 0.9s infinite; }
.pontos i:nth-child(2) { animation-delay: 0.15s; }
.pontos i:nth-child(3) { animation-delay: 0.3s; }

.sugestoes { display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem; margin-top: 0.7rem; }
.sugestoes .rotulo { display: inline-flex; align-items: center; gap: 0.3rem; font-size: 0.72rem; color: var(--texto-fraco); }
.sugestoes button {
  background: rgba(103, 193, 245, 0.1); color: var(--destaque);
  border: 1px solid rgba(103, 193, 245, 0.25); border-radius: 2px; padding: 0.3rem 0.55rem; font-size: 0.75rem; cursor: pointer;
}
.sugestoes button:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.sugestoes button:disabled { opacity: 0.4; }

.entrada { display: flex; gap: 0.4rem; margin-top: 0.7rem; }
.entrada input { flex: 1; }
.entrada .btn { padding: 0.4rem 0.9rem; display: flex; align-items: center; }

@keyframes surge { from { opacity: 0; transform: translateY(4px); } }
@keyframes gira { to { transform: rotate(360deg); } }
@keyframes quica { 50% { transform: translateY(-4px); opacity: 0.5; } }
</style>
