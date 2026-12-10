<script setup>
// Régua de preço: faixa comum dos lançamentos recentes (25% a 75%), mediana e o seu preço.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import InfoBotao from '@/componentes/InfoBotao.vue'
import { nomeGenero } from '@/i18n'
import { formatarPreco } from '@/servicos/moeda'

const { t } = useI18n()

const props = defineProps({ analise: { type: Object, required: true } })

const escala = computed(() => Math.max(props.analise.maximo, props.analise.preco * 1.15, 1))
const pos = (v) => `${Math.min(100, (v / escala.value) * 100)}%`
const pct = (v) => `${Math.round(v * 100)}%`
</script>

<template>
  <div class="analise cartao" :style="{ '--cor': analise.veredito.cor }">
    <div class="titulo-secao">
      {{ t('precos.titulo') }}
      <InfoBotao :titulo="t('precos.comoFeitaTitulo')" lado="baixo">
        <p v-html="t('precos.comoFeita1', { total: analise.total, genero: analise.genero ? nomeGenero(analise.genero) : t('precos.todos'), anoMin: analise.anoMin, anoMax: analise.anoMax, amostra: analise.amostra })" />
        <p v-html="t('precos.comoFeita2')" />
        <p v-html="t('precos.comoFeita3')" />
        <p v-if="analise.fonte === 'demo'">{{ t('precos.comoFeitaDemo') }}</p>
      </InfoBotao>
    </div>

    <div class="veredito">
      <span class="selo">{{ analise.veredito.titulo }}</span>
      <strong>{{ formatarPreco(analise.preco) }}</strong>
    </div>

    <div class="regua">
      <div class="trilho">
        <div class="faixa" :style="{ left: pos(analise.p25), width: `calc(${pos(analise.p75)} - ${pos(analise.p25)})` }" />
        <div class="mediana" :style="{ left: pos(analise.mediana) }"><small>{{ t('precos.mediana') }}<br />{{ formatarPreco(analise.mediana) }}</small></div>
        <div class="voce" :style="{ left: pos(analise.preco) }"><span>{{ t('precos.voce') }}</span></div>
      </div>
      <div class="legenda">
        <span>{{ formatarPreco(0) }}</span>
        <span class="comum">{{ t('precos.faixaComum', { p25: formatarPreco(analise.p25), p75: formatarPreco(analise.p75) }) }}</span>
        <span>{{ formatarPreco(escala) }}</span>
      </div>
    </div>

    <p class="texto">{{ analise.explicacao }}</p>
    <p
      v-if="analise.bemVizinhos !== null && analise.vizinhos >= 3"
      class="texto fraco"
      v-html="t('precos.vizinhos', { vizinhos: analise.vizinhos, bem: pct(analise.bemVizinhos), geral: pct(analise.bemGeral) })"
    />
  </div>
</template>

<style scoped>
.analise { padding: 1.2rem; border-left: 3px solid var(--cor); }
.titulo-secao :deep(.balao) { left: 0; transform: none; }
.veredito { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; margin-bottom: 1.4rem; }
.selo { font-size: 0.75rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; padding: 0.3rem 0.6rem; border-radius: 2px; color: #0e141b; background: var(--cor); box-shadow: 0 0 14px color-mix(in srgb, var(--cor) 60%, transparent); }
.veredito strong { font-size: 1.6rem; font-weight: 400; color: #fff; }

.regua { padding: 1.6rem 0 0.4rem; }
.trilho { position: relative; height: 10px; background: #0e141b; border-radius: 5px; box-shadow: inset 0 1px 3px #000; }
.faixa { position: absolute; top: 0; bottom: 0; border-radius: 5px; background: linear-gradient(90deg, rgba(164, 208, 7, 0.35), rgba(164, 208, 7, 0.7), rgba(164, 208, 7, 0.35)); animation: carrega 0.8s ease-out both; transform-origin: left; }
@keyframes carrega { from { transform: scaleX(0); } }
.mediana { position: absolute; top: -4px; bottom: -4px; width: 2px; background: #fff; }
.mediana small { position: absolute; top: 18px; left: 50%; transform: translateX(-50%); white-space: nowrap; font-size: 0.65rem; color: var(--texto-fraco); text-align: center; line-height: 1.2; }
.voce { position: absolute; top: 50%; width: 16px; height: 16px; margin-left: -8px; transform: translateY(-50%); border-radius: 50%; background: var(--cor); border: 2px solid #fff; box-shadow: 0 0 0 4px color-mix(in srgb, var(--cor) 30%, transparent), 0 0 16px var(--cor); animation: chega 0.9s cubic-bezier(0.3, 1.4, 0.5, 1) both; }
.voce span { position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%); font-size: 0.62rem; font-weight: 700; letter-spacing: 0.12em; color: var(--cor); }
@keyframes chega { from { left: 0; opacity: 0; } }
.legenda { display: flex; justify-content: space-between; margin-top: 2.2rem; font-size: 0.7rem; color: #5b6875; }
.legenda .comum { color: var(--verde); }
.texto { margin: 0.8rem 0 0; font-size: 0.85rem; line-height: 1.5; }
.texto.fraco { color: var(--texto-fraco); }
.texto b { color: #fff; }
</style>
