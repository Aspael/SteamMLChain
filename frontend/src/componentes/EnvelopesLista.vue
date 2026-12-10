<script setup>
// Comunicação entre os agentes: cada mensagem é um envelope JSON (de, para, tipo, modelo, tempo...).
// O formato vem do backend (src/steam_agent/orchestrator/envelope.py).
import { computed, ref } from 'vue'
import { AGENTES } from '@/servicos/orquestrador'
import { t } from '@/i18n'

const props = defineProps({
  envelopes: { type: Array, default: () => [] },
  modelo: { type: String, default: null },
})

const aberto = ref(null)
const copiado = ref(null)

const PARTICIPANTES = {
  usuario: { get nome() { return t('orquestrador.envelopes.voce') }, cor: '#c7d5e0' },
  equipe: { get nome() { return t('orquestrador.envelopes.equipe') }, cor: '#c7d5e0' },
}
const quem = (id) => AGENTES[id] ?? PARTICIPANTES[id] ?? { nome: id, cor: '#8f98a0' }

const TIPOS = ['pergunta', 'plano', 'tarefa', 'resultado', 'analise', 'resposta']
const nomeTipo = (tipo) => (TIPOS.includes(tipo) ? t(`orquestrador.envelopes.tipos.${tipo}`) : tipo)

const totais = computed(() => {
  const tokens = props.envelopes.reduce((t, e) => ({
    entrada: t.entrada + (e.tokens?.entrada ?? 0),
    saida: t.saida + (e.tokens?.saida ?? 0),
  }), { entrada: 0, saida: 0 })
  const bytes = props.envelopes.reduce((n, e) => n + JSON.stringify(e).length, 0)
  return { tokens, bytes }
})

const json = (e) => JSON.stringify(e, null, 2)
const kb = (n) => (n >= 1024 ? `${(n / 1024).toFixed(1)} KB` : `${n} B`)

async function copiar(e) {
  try {
    await navigator.clipboard.writeText(json(e))
    copiado.value = e.id
    setTimeout(() => { if (copiado.value === e.id) copiado.value = null }, 1500)
  } catch { /* sem permissão de área de transferência */ }
}
</script>

<template>
  <div class="envelopes">
    <div class="topo">
      <span class="rotulo">{{ t('orquestrador.envelopes.rotulo') }}</span>
      <span class="info">{{ t('orquestrador.envelopes.info', { n: envelopes.length, tamanho: kb(totais.bytes) }) }}</span>
    </div>

    <div class="chips">
      <span v-if="modelo" class="chip modelo" :title="t('orquestrador.envelopes.modeloTitulo')">
        <i>{{ t('orquestrador.envelopes.modelo') }}</i> {{ modelo }}
      </span>
      <span v-if="envelopes[0]?.conversa" class="chip" :title="t('orquestrador.envelopes.conversaTitulo')">
        <i>{{ t('orquestrador.envelopes.conversa') }}</i> {{ envelopes[0].conversa }}
      </span>
      <span v-if="totais.tokens.entrada || totais.tokens.saida" class="chip" :title="t('orquestrador.envelopes.tokensTitulo')">
        <i>{{ t('orquestrador.envelopes.tokens') }}</i> {{ totais.tokens.entrada }} in · {{ totais.tokens.saida }} out
      </span>
    </div>

    <p v-if="!envelopes.length" class="vazio">{{ t('orquestrador.envelopes.vazio') }}</p>

    <ol v-else class="lista">
      <li v-for="e in envelopes" :key="e.id" :class="['env', e.status, { aberto: aberto === e.id }]">
        <button type="button" class="linha" :aria-expanded="aberto === e.id" @click="aberto = aberto === e.id ? null : e.id">
          <span class="seq">#{{ e.sequencia }}</span>
          <span class="rota">
            <b :style="{ color: quem(e.de).cor }">{{ quem(e.de).nome }}</b>
            <span class="seta">→</span>
            <b :style="{ color: quem(e.para).cor }">{{ quem(e.para).nome }}</b>
          </span>
          <span :class="['tipo', e.tipo]">{{ nomeTipo(e.tipo) }}</span>
          <span v-if="e.status !== 'ok'" class="status">{{ e.status }}</span>
          <span class="meta">
            <template v-if="e.duracao_ms != null">{{ (e.duracao_ms / 1000).toFixed(1) }}s</template>
            <template v-if="e.tokens"> · {{ e.tokens.entrada + e.tokens.saida }} tok</template>
            · {{ kb(e.conteudo?.caracteres ?? 0) }}
          </span>
        </button>
        <p class="previa">
          <span v-if="e.isolado" class="isolado" :title="t('orquestrador.envelopes.isoladoTitulo')">{{ t('orquestrador.envelopes.isolado') }}</span>
          {{ e.conteudo?.texto }}
        </p>
        <div v-if="aberto === e.id" class="json">
          <button type="button" class="copiar" @click="copiar(e)">{{ copiado === e.id ? t('orquestrador.envelopes.copiado') : t('orquestrador.envelopes.copiar') }}</button>
          <pre>{{ json(e) }}</pre>
        </div>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.envelopes { font-size: 0.76rem; }
.topo { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.35rem; }
.rotulo { font-size: 0.66rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--destaque); font-weight: 600; }
.info { color: var(--texto-fraco); font-size: 0.68rem; font-family: var(--mono, monospace); }
.chips { display: flex; flex-wrap: wrap; gap: 0.3rem; margin-bottom: 0.45rem; }
.chip { font-family: var(--mono, monospace); font-size: 0.68rem; padding: 0.12rem 0.45rem; border-radius: 2px; background: rgba(255, 255, 255, 0.05); color: var(--texto); }
.chip i { font-style: normal; color: var(--texto-fraco); margin-right: 0.2rem; }
.chip.modelo { background: rgba(183, 124, 242, 0.14); color: #d4b2f7; }
.vazio { margin: 0; color: var(--texto-fraco); line-height: 1.45; }
.lista { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.3rem; max-height: 360px; overflow-y: auto; }
.env { background: rgba(0, 0, 0, 0.22); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 3px; animation: surge 0.2s ease-out; }
.env.falhou, .env.bloqueado { border-color: rgba(240, 124, 124, 0.4); }
.linha { width: 100%; display: flex; align-items: center; gap: 0.45rem; background: none; border: 0; color: inherit; padding: 0.35rem 0.5rem 0.1rem; cursor: pointer; text-align: left; font: inherit; }
.linha:hover .rota b { text-decoration: underline; }
.seq { font-family: var(--mono, monospace); color: var(--texto-fraco); font-size: 0.66rem; min-width: 1.4rem; }
.rota { display: flex; gap: 0.25rem; align-items: center; white-space: nowrap; }
.seta { color: var(--texto-fraco); }
.tipo { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.05em; padding: 0.05rem 0.35rem; border-radius: 2px; background: rgba(102, 192, 244, 0.14); color: var(--destaque); }
.tipo.resultado, .tipo.analise { background: rgba(164, 208, 7, 0.14); color: var(--verde); }
.tipo.plano { background: rgba(255, 143, 77, 0.14); color: #ff8f4d; }
.tipo.resposta { background: rgba(255, 255, 255, 0.1); color: #fff; }
.status { font-size: 0.6rem; text-transform: uppercase; color: var(--vermelho); }
.meta { margin-left: auto; font-family: var(--mono, monospace); font-size: 0.64rem; color: var(--texto-fraco); white-space: nowrap; }
.previa { margin: 0; padding: 0 0.5rem 0.35rem 2.35rem; color: var(--texto-fraco); line-height: 1.35; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
.isolado { font-size: 0.58rem; text-transform: uppercase; padding: 0 0.3rem; margin-right: 0.25rem; border-radius: 2px; background: rgba(240, 124, 124, 0.14); color: var(--vermelho); }
.json { position: relative; margin: 0 0.5rem 0.5rem; }
.json pre { margin: 0; padding: 0.55rem; background: #0b0f14; border-radius: 3px; font-size: 0.68rem; line-height: 1.4; color: #b9d7a1; overflow-x: auto; max-height: 260px; white-space: pre-wrap; word-break: break-word; }
.copiar { position: absolute; top: 0.35rem; right: 0.35rem; font-size: 0.64rem; padding: 0.15rem 0.45rem; background: rgba(102, 192, 244, 0.15); color: var(--destaque); border: 1px solid rgba(102, 192, 244, 0.3); border-radius: 2px; cursor: pointer; }
@keyframes surge { from { opacity: 0; transform: translateY(3px); } }
</style>
