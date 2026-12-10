// Formatação de preços. O dataset da Steam traz os preços em dólar (US$) e é assim que mostramos.
import { t } from '@/i18n'

export function formatarPreco(valorUsd) {
  if (valorUsd === 0) return t('comum.gratuito')
  return `US$ ${valorUsd.toFixed(2)}`
}
