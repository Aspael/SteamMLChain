<script setup>
// Cabeçalho padrão das ferramentas: trilha, título, descrição curta e as etapas numeradas.
// A barra de etapas fica fixa no topo ao rolar, para a pessoa sempre saber em que ponto está.
import { useI18n } from 'vue-i18n'
import { rolarAte } from '@/servicos/progresso'

const { t } = useI18n()

defineProps({
  titulo: { type: String, required: true },
  trilha: { type: Boolean, default: true },
  // [{ texto, alvo?, acao? }]: alvo = id do elemento para onde a etapa rola; acao = função (ex.: abrir um pop-up)
  etapas: { type: Array, default: () => [] },
  atual: { type: Number, default: 0 },
  gerando: { type: Boolean, default: false },
})
</script>

<template>
  <header class="cabecalho">
    <nav v-if="trilha" class="trilha"><RouterLink to="/ferramentas">{{ t('ferramenta.trilha') }}</RouterLink> <span>/</span> {{ titulo }}</nav>
    <h1 :class="{ sozinho: !$slots.default }">{{ titulo }}</h1>
    <p v-if="$slots.default" class="sub"><slot /></p>
  </header>

  <!-- Fora do <header>: assim o sticky vale para a página toda, não só para o cabeçalho. -->
  <ol v-if="etapas.length" class="etapas" :class="{ gerando }">
      <li
        v-for="(e, i) in etapas" :key="e.texto"
        :class="{ feita: i < atual, atual: i === atual, pendente: i > atual }"
      >
        <button type="button" :disabled="i > atual" @click="e.acao ? e.acao() : e.alvo && rolarAte(e.alvo)">
          <span class="num">{{ i < atual ? '✓' : i + 1 }}</span>
          <span class="texto">{{ e.texto }}</span>
        </button>
      </li>
  </ol>
</template>

<style scoped>
.cabecalho { margin-bottom: 0; }
.trilha { display: flex; align-items: center; gap: 0.35rem; font-size: 0.8rem; color: var(--texto-fraco); margin-bottom: 0.5rem; }
.trilha a { color: var(--destaque); text-decoration: none; }
.trilha a:hover { text-decoration: underline; }
h1.sozinho { margin-bottom: 1.1rem; }
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 760px; margin: 0.4rem 0 1.1rem; }
.sub :deep(b) { color: var(--texto); }

.etapas {
  position: sticky; top: 64px; z-index: 30;
  display: grid; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column;
  list-style: none; margin: 0 0 1.4rem; padding: 0.5rem;
  background: rgba(23, 26, 33, 0.92); backdrop-filter: blur(6px);
  border: 1px solid var(--borda); border-radius: 4px; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
}
li { position: relative; }
li + li::before {
  content: ''; position: absolute; left: -10%; width: 20%; top: 50%; height: 2px; background: #2f3e4e;
}
li.feita + li::before, li.feita + li.atual::before { background: var(--verde); }
button {
  width: 100%; display: flex; align-items: center; justify-content: center; gap: 0.5rem;
  padding: 0.35rem 0.4rem; background: none; border: none; color: var(--texto-fraco); cursor: pointer; border-radius: 3px;
  font-size: 0.82rem;
}
button:hover:not(:disabled) { background: rgba(102, 192, 244, 0.08); }
button:disabled { cursor: default; }
.num {
  display: grid; place-items: center; flex-shrink: 0; width: 24px; height: 24px; border-radius: 50%;
  font-size: 0.75rem; font-weight: 700; border: 2px solid #3d4f63; color: #5b6875; background: #0e141b;
  transition: all 0.3s;
}
.feita .num { border-color: var(--verde); background: var(--verde); color: #0e141b; }
.feita .texto { color: var(--texto); }
.atual .num { border-color: var(--destaque); color: #fff; background: var(--destaque-escuro); box-shadow: 0 0 0 4px rgba(102, 192, 244, 0.2); }
.atual .texto { color: #fff; font-weight: 600; }
.gerando .atual .num { animation: pulsa 1s ease-in-out infinite; }
.pendente .texto { opacity: 0.6; }

@keyframes pulsa { 50% { box-shadow: 0 0 0 8px rgba(102, 192, 244, 0); } }

@media (max-width: 640px) {
  .etapas { position: static; }
  .texto { display: none; }
  .atual .texto { display: inline; font-size: 0.75rem; }
}
</style>
