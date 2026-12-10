<script setup>
// Engrenagem do topo: abre o pop-up de Configurações com o idioma (português/inglês),
// as conexões (API e modelo de IA) e a explicação dos preços em dólar.
// Uma bolinha vermelha na engrenagem avisa quando alguma conexão está fora do ar.
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import bandeiraBr from '@/assets/bandeiras/br.webp'
import bandeiraUs from '@/assets/bandeiras/us.webp'
import Icone from '@/componentes/Icone.vue'
import JanelaPopup from '@/componentes/JanelaPopup.vue'
import MoedaInfo from '@/componentes/MoedaInfo.vue'
import StatusApi from '@/componentes/StatusApi.vue'
import { definirIdioma } from '@/i18n'
import { conexao, iniciarConexao } from '@/servicos/conexao'

const { t, locale } = useI18n()
const aberto = ref(false)

const IDIOMAS = [
  { codigo: 'pt', nome: 'Português', bandeira: bandeiraBr },
  { codigo: 'en', nome: 'English', bandeira: bandeiraUs },
]

const alerta = computed(() => conexao.api.status === 'offline' || conexao.ia.status === 'offline')
onMounted(iniciarConexao)
</script>

<template>
  <button
    type="button" class="engrenagem" :class="{ alerta }" :title="alerta ? `${t('config.botao')} · ${t('config.alerta')}` : t('config.botao')"
    :aria-label="t('config.botao')" @click="aberto = true"
  >
    <Icone nome="engrenagem" :tamanho="20" />
    <i v-if="alerta" class="ponto" />
  </button>

  <JanelaPopup v-model="aberto" :titulo="t('config.titulo')" :subtitulo="t('config.subtitulo')" tamanho="p">
    <section class="secao-config">
      <h3>{{ t('config.idioma') }}</h3>
      <div class="idiomas">
        <button
          v-for="i in IDIOMAS" :key="i.codigo" type="button" class="idioma"
          :class="{ ativo: locale === i.codigo }" :aria-pressed="locale === i.codigo" @click="definirIdioma(i.codigo)"
        >
          <img :src="i.bandeira" :alt="i.nome" width="30" height="20" />
          <span>{{ i.nome }}</span>
        </button>
      </div>
      <p class="ajuda">{{ t('config.idiomaAjuda') }}</p>
    </section>

    <section class="secao-config">
      <h3>{{ t('config.conexoes') }}</h3>
      <StatusApi />
      <p class="ajuda">{{ t('config.conexoesAjuda') }}</p>
    </section>

    <section class="secao-config">
      <h3>{{ t('config.precos') }}</h3>
      <div class="preco">
        <span>{{ t('config.precosTexto') }}</span>
        <MoedaInfo />
      </div>
    </section>
  </JanelaPopup>
</template>

<style scoped>
.engrenagem {
  position: relative; display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%; cursor: pointer;
  color: var(--texto); background: rgba(255, 255, 255, 0.05); border: 1px solid transparent; transition: all 0.2s;
}
.engrenagem:hover { color: #fff; background: rgba(255, 255, 255, 0.1); border-color: var(--destaque); }
.engrenagem:hover .icone { transform: rotate(60deg); }
.engrenagem .icone { transition: transform 0.35s; }
.ponto { position: absolute; right: 5px; top: 5px; width: 9px; height: 9px; border-radius: 50%; background: var(--vermelho); box-shadow: 0 0 6px var(--vermelho); border: 2px solid var(--fundo-topo); }

.secao-config + .secao-config { margin-top: 1.2rem; padding-top: 1.1rem; border-top: 1px solid var(--borda); }
h3 { margin-bottom: 0.6rem; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--destaque); }
.ajuda { margin: 0.5rem 0 0; font-size: 0.74rem; color: var(--texto-fraco); line-height: 1.4; }
.idiomas { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.idioma {
  display: flex; align-items: center; gap: 0.6rem; padding: 0.6rem 0.75rem; cursor: pointer;
  color: var(--texto); background: rgba(0, 0, 0, 0.25); border: 1px solid var(--borda); border-radius: 4px; transition: all 0.15s;
}
.idioma img { display: block; width: 30px; height: 20px; border-radius: 2px; box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.5); }
.idioma span { font-weight: 600; font-size: 0.88rem; }
.idioma:hover { border-color: var(--destaque); }
.idioma.ativo { border-color: var(--destaque); background: rgba(102, 192, 244, 0.14); box-shadow: 0 0 0 1px var(--destaque); }
.idioma.ativo span { color: #fff; }
.preco { display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem; }
</style>
