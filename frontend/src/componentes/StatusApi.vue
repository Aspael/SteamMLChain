<script setup>
// Indicadores de conexão (dentro de Configurações): a API (globo) e o modelo de IA dos agentes (chip).
// Verde = conectado, vermelho = sem conexão, cinza = testando. Clicar testa de novo.
// No modo demo, a linha do modelo de IA mostra DEMO (laranja) no lugar de online/offline; a da API não muda.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import Icone from '@/componentes/Icone.vue'
import { conexao, testarApi, testarIa } from '@/servicos/conexao'

const { t } = useI18n()

const textoApi = computed(() => {
  const { status, ms } = conexao.api
  if (status === 'online') return t('conexao.apiOnline', { ms })
  return t(status === 'offline' ? 'conexao.apiOffline' : 'conexao.apiVerificando')
})

const textoIa = computed(() => {
  if (conexao.demo) return t('conexao.iaDemo')
  const { status, modelo, detalhe } = conexao.ia
  if (status === 'online') return modelo ? t('conexao.iaOnlineModelo', { modelo }) : t('conexao.iaOnline')
  if (status === 'offline') return detalhe ? t('conexao.iaOfflineDetalhe', { detalhe }) : t('conexao.iaOffline')
  return t('conexao.iaVerificando')
})

const itens = computed(() => [
  { id: 'api', icone: 'globo', nome: t('conexao.api'), status: conexao.api.status, texto: textoApi.value, testar: () => testarApi() },
  { id: 'ia', icone: 'chip', nome: t('conexao.ia'), status: conexao.demo ? 'demo' : conexao.ia.status, texto: textoIa.value, testar: () => testarIa(true) },
])
</script>

<template>
  <ul class="conexoes">
    <li v-for="c in itens" :key="c.id">
      <button
        type="button" class="linha" :class="c.status" :disabled="['verificando', 'demo'].includes(c.status)"
        :title="c.status === 'demo' ? c.texto : t('conexao.testarDeNovo', { texto: c.texto })" @click="c.testar"
      >
        <span class="indicador"><Icone :nome="c.icone" :tamanho="20" /><i class="ponto" /></span>
        <span class="textos">
          <strong>{{ c.nome }}</strong>
          <small>{{ c.texto }}</small>
        </span>
        <span v-if="c.status === 'demo'" class="selo-demo">DEMO</span>
        <span v-else class="testar">{{ t('conexao.testar') }}</span>
      </button>
    </li>
  </ul>
</template>

<style scoped>
.conexoes { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.linha {
  display: flex; align-items: center; gap: 0.75rem; width: 100%; padding: 0.6rem 0.75rem; cursor: pointer; text-align: left;
  color: var(--texto); background: rgba(0, 0, 0, 0.25); border: 1px solid var(--borda); border-radius: 4px; transition: border-color 0.15s, background 0.15s;
}
.linha:hover:not(:disabled) { border-color: currentColor; background: rgba(255, 255, 255, 0.04); }
.linha:disabled { cursor: default; }
.indicador {
  position: relative; display: grid; place-items: center; width: 38px; height: 38px; flex-shrink: 0; border-radius: 50%;
  background: rgba(255, 255, 255, 0.05);
}
.ponto { position: absolute; right: 5px; bottom: 5px; width: 9px; height: 9px; border-radius: 50%; background: currentColor; box-shadow: 0 0 6px currentColor; border: 2px solid #172331; }
.online { color: var(--verde); }
.offline { color: var(--vermelho); }
.demo { color: var(--laranja); }
.verificando { color: var(--texto-fraco); }
.verificando .icone { animation: gira 1.2s linear infinite; }
.textos { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; flex: 1; }
.textos strong { color: #fff; font-weight: 600; font-size: 0.88rem; }
.textos small { color: currentColor; font-size: 0.76rem; line-height: 1.35; overflow-wrap: anywhere; }
.testar { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--texto-fraco); }
.linha:hover:not(:disabled) .testar { color: currentColor; }
.verificando .testar { visibility: hidden; }
@keyframes gira { to { transform: rotate(360deg); } }
</style>
