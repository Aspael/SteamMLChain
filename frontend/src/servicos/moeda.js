// Formatação de preços. O dataset da Steam traz os preços em dólar (US$) e é assim que mostramos.
export function formatarPreco(valorUsd) {
  if (valorUsd === 0) return 'Gratuito'
  return `US$ ${valorUsd.toFixed(2)}`
}
