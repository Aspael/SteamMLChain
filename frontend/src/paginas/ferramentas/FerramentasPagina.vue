<script setup>
import Icone from '@/componentes/Icone.vue'
import { TOOLS } from './lista'
</script>

<template>
  <section>
    <h1 class="titulo"><Icone nome="maleta" :tamanho="26" /> Ferramentas</h1>
    <p class="sub">
      Escolha o que você quer fazer. Toda ferramenta mostra o <b>orquestrador</b> trabalhando (quais agentes e funções foram usados)
      e explica o resultado com <b>insights</b>, além de um chat para tirar dúvidas.
    </p>

    <div class="grade">
      <RouterLink v-for="f in TOOLS" :key="f.rota" :to="f.rota" class="card cartao" :style="{ '--cor': f.cor }">
        <div class="topo">
          <span class="icone-card"><Icone :nome="f.icone" :tamanho="30" /></span>
          <h2>{{ f.nome }}</h2>
        </div>
        <p>{{ f.resumo }}</p>
        <ul>
          <li v-for="d in f.detalhes" :key="d"><Icone nome="check" :tamanho="13" :traco="3" /> {{ d }}</li>
        </ul>
        <span class="abrir">Abrir <Icone nome="seta-dir" :tamanho="15" /></span>
      </RouterLink>
    </div>
  </section>
</template>

<style scoped>
.titulo { display: flex; align-items: center; gap: 0.6rem; }
.titulo .icone { color: var(--destaque); }
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 760px; margin: 0.4rem 0 1.5rem; }
.sub b { color: var(--texto); }
.grade { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.2rem; }
.card {
  display: flex; flex-direction: column; gap: 0.7rem; padding: 1.4rem; text-decoration: none; color: inherit;
  border-top: 3px solid var(--cor); transition: transform 0.15s, box-shadow 0.15s;
}
.card:hover { transform: translateY(-3px); box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5), 0 0 0 1px var(--cor); }
.topo { display: flex; align-items: center; gap: 0.9rem; }
.icone-card { display: grid; place-items: center; width: 58px; height: 58px; border-radius: 8px; color: var(--cor); background: color-mix(in srgb, var(--cor) 15%, transparent); }
h2 { font-size: 1.2rem; }
.card p { margin: 0; line-height: 1.5; }
ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.85rem; color: var(--texto-fraco); }
li { display: flex; align-items: center; gap: 0.45rem; }
li .icone { color: var(--cor); }
.abrir { margin-top: auto; align-self: flex-end; display: inline-flex; align-items: center; gap: 0.3rem; color: var(--cor); font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.08em; }
@media (max-width: 760px) { .grade { grid-template-columns: 1fr; } }
</style>
