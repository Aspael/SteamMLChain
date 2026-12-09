// Moeda de exibição (US$ ou R$) compartilhada por todas as telas.
// Os preços do dataset estão em dólar; para real usamos a cotação da API (/cotacao).
import { reactive } from 'vue'
import { api } from './api'

export const moeda = reactive({
  atual: localStorage.getItem('moeda') || 'BRL', // 'USD' | 'BRL'
  cotacao: null, // { usd_brl, fonte, atualizado_em }
  carregando: false,
})

export async function carregarCotacao() {
  if (moeda.cotacao || moeda.carregando) return
  moeda.carregando = true
  try {
    moeda.cotacao = await api.get('/cotacao')
  } catch {
    moeda.cotacao = null // sem cotação: os preços ficam em dólar
  } finally {
    moeda.carregando = false
  }
}

export function definirMoeda(codigo) {
  moeda.atual = codigo
  localStorage.setItem('moeda', codigo)
}

// Real só quando houver cotação; senão mostra em dólar.
export const emReal = () => moeda.atual === 'BRL' && !!moeda.cotacao

export function formatarPreco(valorUsd) {
  if (valorUsd === 0) return 'Gratuito'
  if (emReal()) {
    return (valorUsd * moeda.cotacao.usd_brl).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
  }
  return `US$ ${valorUsd.toFixed(2)}`
}

export const formatarCotacao = () =>
  moeda.cotacao ? `US$ 1 = ${moeda.cotacao.usd_brl.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}` : ''
