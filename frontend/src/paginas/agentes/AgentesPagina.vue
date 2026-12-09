<script setup>
import ChatPainel from '@/componentes/ChatPainel.vue'
import Icone from '@/componentes/Icone.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { AGENTES, FERRAMENTAS, estado } from '@/servicos/orquestrador'

const agentes = Object.entries(AGENTES).map(([id, a]) => ({ id, ...a }))

const sugestoes = [
  'Quais RPGs são mais bem avaliados?',
  'Qual o preço médio dos indies?',
  'Um RPG indie de US$ 15 tende a ser bem avaliado?',
  'Gostei de Hades, o que mais jogar?',
]
</script>

<template>
  <section>
    <h1 class="titulo"><Icone nome="chat" :tamanho="26" /> Conversar com os agentes</h1>
    <p class="sub">
      Pergunte em português, do seu jeito. O <b>Atlas</b> entende o que você quer e chama quem sabe responder:
      o <b :style="{ color: AGENTES.agente_dados.cor }">Scout</b> para dados e estatísticas,
      o <b :style="{ color: AGENTES.agente_modelo.cor }">Oráculo</b> para previsões e
      o <b :style="{ color: AGENTES.agente_recomendacao.cor }">Nexus</b> para recomendações.
    </p>

    <div class="layout">
      <ChatPainel :sugestoes="sugestoes" altura="420px" />

      <div class="coluna">
        <div class="equipe cartao">
          <div class="titulo-secao"><Icone nome="usuarios" :tamanho="14" /> A equipe</div>
          <article
            v-for="a in agentes" :key="a.id" class="agente"
            :class="{ trabalhando: estado.rodando && estado.agenteAtivo === a.id }" :style="{ '--cor': a.cor }"
          >
            <span class="avatar"><Icone :nome="a.icone" :tamanho="18" /></span>
            <div>
              <strong>{{ a.nome }} <small>· {{ a.papel }}</small></strong>
              <p>{{ a.funcao }}</p>
              <div class="tags">
                <span v-for="f in a.ferramentas" :key="f" class="tag" :title="FERRAMENTAS[f]">{{ f }}</span>
              </div>
            </div>
          </article>
        </div>
        <OrquestradorPainel />
      </div>
    </div>
  </section>
</template>

<style scoped>
.titulo { display: flex; align-items: center; gap: 0.6rem; }
.titulo .icone { color: var(--destaque); }
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 820px; margin: 0.4rem 0 1.2rem; }
.sub b { color: var(--texto); }
.layout { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.coluna { display: flex; flex-direction: column; gap: 1.2rem; min-width: 0; }
.equipe { padding: 1.2rem; display: flex; flex-direction: column; gap: 0.6rem; }
.agente { display: flex; gap: 0.7rem; padding: 0.5rem; border-radius: 3px; border-left: 3px solid transparent; transition: background 0.2s; }
.agente.trabalhando { background: rgba(102, 192, 244, 0.08); border-left-color: var(--cor); }
.avatar { display: grid; place-items: center; width: 34px; height: 34px; flex-shrink: 0; border-radius: 4px; color: #fff; background: linear-gradient(135deg, var(--cor), #0e141b); }
.agente strong { color: var(--cor); font-weight: 600; font-size: 0.9rem; }
.agente small { color: var(--texto-fraco); font-weight: 400; }
.agente p { margin: 0.15rem 0 0.35rem; font-size: 0.8rem; line-height: 1.4; }
.tags { display: flex; flex-wrap: wrap; gap: 0.25rem; }
.tags .tag { cursor: help; }
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }
</style>
