<script setup>
import Icone from '@/componentes/Icone.vue'
import { AGENTES } from '@/servicos/orquestrador'
import { TOOLS } from '@/paginas/ferramentas/lista'

const agentes = Object.entries(AGENTES).map(([id, a]) => ({ id, ...a }))

const passos = [
  {
    icone: 'banco',
    titulo: '1. Os dados',
    texto: 'Milhares de jogos da Steam com gêneros, preço, plataformas, ano e a porcentagem de avaliações positivas de cada um.',
  },
  {
    icone: 'chip',
    titulo: '2. O modelo de ML',
    texto: 'Um Random Forest treinado nesses dados aprendeu quais características costumam levar um jogo a ter 80% ou mais de avaliações positivas.',
  },
  {
    icone: 'rede',
    titulo: '3. Os agentes',
    texto: 'Quatro agentes de IA dividem o trabalho: um supervisor recebe o pedido e chama o especialista certo (dados, modelo ou recomendação).',
  },
  {
    icone: 'lampada',
    titulo: '4. Os insights',
    texto: 'Você recebe o resultado explicado: o que pesou a favor e contra, o que mudar para melhorar, e pode perguntar mais no chat.',
  },
]
</script>

<template>
  <section class="inicio">
    <header class="heroi cartao">
      <div class="texto">
        <span class="sobre-titulo"><Icone nome="controle" :tamanho="14" /> Projeto de Machine Learning + Agentes de IA</span>
        <h1>Entenda o que faz um jogo ser <b>bem avaliado</b> na Steam</h1>
        <p>
          O <b>STEAM AGENT</b> junta um dataset de jogos da Steam, um modelo de Machine Learning e uma equipe de agentes de IA
          para responder perguntas como: <i>"meu RPG indie de R$ 40 tem chance de agradar?"</i>,
          <i>"qual desses dois jogos tem números melhores?"</i> ou <i>"gostei de Hades, o que mais jogar?"</i>
        </p>
        <div class="acoes">
          <RouterLink to="/ferramentas" class="btn btn-verde"><Icone nome="maleta" :tamanho="16" /> Ver ferramentas</RouterLink>
          <RouterLink to="/jogos" class="btn btn-escuro"><Icone nome="banco" :tamanho="16" /> Explorar jogos</RouterLink>
        </div>
      </div>
      <div class="arte" aria-hidden="true">
        <Icone nome="controle" :tamanho="120" :traco="1.2" />
      </div>
    </header>

    <h2 class="secao"><Icone nome="livro" :tamanho="20" /> Como funciona</h2>
    <div class="passos">
      <article v-for="p in passos" :key="p.titulo" class="passo cartao">
        <span class="icone-passo"><Icone :nome="p.icone" :tamanho="26" /></span>
        <h3>{{ p.titulo }}</h3>
        <p>{{ p.texto }}</p>
      </article>
    </div>

    <h2 class="secao"><Icone nome="maleta" :tamanho="20" /> O que você pode fazer</h2>
    <div class="ferramentas">
      <RouterLink v-for="f in TOOLS" :key="f.rota" :to="f.rota" class="ferramenta cartao" :style="{ '--cor': f.cor }">
        <span class="icone-ferramenta"><Icone :nome="f.icone" :tamanho="24" /></span>
        <span class="dados">
          <strong>{{ f.nome }}</strong>
          <small>{{ f.resumo }}</small>
        </span>
        <Icone nome="seta-dir" :tamanho="18" class="seta" />
      </RouterLink>
    </div>

    <h2 class="secao"><Icone nome="usuarios" :tamanho="20" /> Conheça os agentes</h2>
    <p class="explica">
      Cada pedido passa pelo <b>orquestrador</b>, que mostra ao vivo qual agente está trabalhando e qual ferramenta ele usou.
      Assim dá para ver <i>como</i> a resposta foi construída, não só o resultado.
    </p>
    <div class="agentes">
      <article v-for="a in agentes" :key="a.id" class="agente cartao" :style="{ '--cor': a.cor }">
        <span class="avatar"><Icone :nome="a.icone" :tamanho="22" /></span>
        <div>
          <h3>{{ a.nome }} <small>· {{ a.papel }}</small></h3>
          <p>{{ a.funcao }}</p>
          <div class="tags">
            <span v-for="t in a.ferramentas" :key="t" class="tag">{{ t }}</span>
          </div>
        </div>
      </article>
    </div>

    <p class="nota">
      <Icone nome="info" :tamanho="14" />
      As previsões são estimativas estatísticas baseadas em jogos que já existem, não uma garantia.
      Se a API estiver fora do ar, as telas mostram uma simulação marcada como <span class="selo-demo">DEMO</span>.
    </p>
  </section>
</template>

<style scoped>
.inicio { display: flex; flex-direction: column; gap: 1.2rem; }
.heroi { display: flex; align-items: center; gap: 2rem; padding: 2rem; overflow: hidden; position: relative; }
.heroi .texto { flex: 1; }
.sobre-titulo { display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--destaque); }
.heroi h1 { font-size: 2rem; line-height: 1.2; margin: 0.6rem 0 0.8rem; }
.heroi h1 b { color: var(--destaque); font-weight: 600; }
.heroi p { color: var(--texto); line-height: 1.6; max-width: 680px; margin: 0; }
.heroi i { color: #fff; }
.acoes { display: flex; gap: 0.8rem; margin-top: 1.4rem; flex-wrap: wrap; }
.acoes .btn { display: inline-flex; align-items: center; gap: 0.5rem; text-decoration: none; }
.arte { color: var(--destaque); opacity: 0.25; }

.secao { display: flex; align-items: center; gap: 0.5rem; font-size: 1.3rem; margin-top: 1rem; }
.secao .icone { color: var(--destaque); }
.explica { margin: -0.4rem 0 0; color: var(--texto-fraco); line-height: 1.5; max-width: 820px; }
.explica b, .explica i { color: var(--texto); }

.passos { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
.passo { padding: 1.2rem; }
.icone-passo { display: inline-grid; place-items: center; width: 48px; height: 48px; border-radius: 6px; color: var(--destaque); background: rgba(102, 192, 244, 0.12); }
.passo h3 { font-size: 1rem; margin: 0.8rem 0 0.4rem; }
.passo p { margin: 0; font-size: 0.85rem; line-height: 1.5; color: var(--texto-fraco); }

.ferramentas { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 1rem; }
.ferramenta { display: flex; align-items: center; gap: 0.9rem; padding: 1rem 1.1rem; text-decoration: none; color: inherit; transition: border-color 0.15s, transform 0.15s; }
.ferramenta:hover { border-color: var(--cor); transform: translateY(-2px); }
.icone-ferramenta { display: grid; place-items: center; width: 46px; height: 46px; flex-shrink: 0; border-radius: 6px; color: var(--cor); background: color-mix(in srgb, var(--cor) 15%, transparent); }
.ferramenta .dados { flex: 1; display: flex; flex-direction: column; gap: 0.2rem; }
.ferramenta strong { color: #fff; font-weight: 600; }
.ferramenta small { color: var(--texto-fraco); font-size: 0.8rem; line-height: 1.4; }
.seta { color: var(--texto-fraco); }

.agentes { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
.agente { display: flex; gap: 1rem; padding: 1.1rem; border-left: 3px solid var(--cor); }
.avatar { display: grid; place-items: center; width: 44px; height: 44px; flex-shrink: 0; border-radius: 6px; color: #fff; background: linear-gradient(135deg, var(--cor), #0e141b); }
.agente h3 { font-size: 1rem; color: var(--cor); }
.agente h3 small { color: var(--texto-fraco); font-size: 0.8rem; }
.agente p { margin: 0.35rem 0 0.5rem; font-size: 0.85rem; line-height: 1.5; }
.tags { display: flex; flex-wrap: wrap; gap: 0.3rem; }

.nota { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; font-size: 0.8rem; color: var(--texto-fraco); margin-top: 0.5rem; }

@media (max-width: 900px) {
  .passos { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .agentes { grid-template-columns: 1fr; }
  .arte { display: none; }
}
@media (max-width: 560px) { .passos { grid-template-columns: 1fr; } .heroi h1 { font-size: 1.5rem; } }
</style>
