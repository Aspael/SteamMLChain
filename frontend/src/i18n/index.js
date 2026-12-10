// Traduções do site (português e inglês) com vue-i18n.
//
// Cada área tem seu próprio arquivo em i18n/pt/<area>.js e i18n/en/<area>.js; o nome do arquivo
// vira o prefixo da chave: i18n/pt/previsao.js -> t('previsao.titulo').
//
// Nos componentes: const { t } = useI18n()  ->  {{ t('comum.fechar') }}
// Em arquivos .js (serviços):  import { t } from '@/i18n'  (reage à troca de idioma quando
// chamado dentro de um computed ou do template).
import { createI18n } from 'vue-i18n'

const carregar = (arquivos) => Object.fromEntries(
  Object.entries(arquivos).map(([caminho, modulo]) => [caminho.match(/([^/]+)\.js$/)[1], modulo.default]),
)

export const IDIOMAS = ['pt', 'en']
const salvo = localStorage.getItem('idioma')
const inicial = IDIOMAS.includes(salvo) ? salvo : 'pt'

export const i18n = createI18n({
  legacy: false,
  locale: inicial,
  fallbackLocale: 'pt',
  warnHtmlMessage: false, // alguns textos têm <b> e são exibidos com v-html (são nossos, não vêm do usuário)
  messages: {
    pt: carregar(import.meta.glob('./pt/*.js', { eager: true })),
    en: carregar(import.meta.glob('./en/*.js', { eager: true })),
  },
})

export const t = (...args) => i18n.global.t(...args)
export const idiomaAtual = () => i18n.global.locale.value

export function definirIdioma(codigo) {
  if (!IDIOMAS.includes(codigo)) return
  i18n.global.locale.value = codigo
  localStorage.setItem('idioma', codigo)
  document.documentElement.lang = codigo === 'en' ? 'en' : 'pt-BR'
}
document.documentElement.lang = inicial === 'en' ? 'en' : 'pt-BR'

// Formata números no padrão do idioma (1.234,5 em pt; 1,234.5 em en).
export const formatarNumero = (n, opcoes) => Number(n).toLocaleString(idiomaAtual() === 'en' ? 'en-US' : 'pt-BR', opcoes)

// Gêneros e plataformas são chaves fixas (iguais às da API, em português); só o nome exibido muda.
export const nomeGenero = (genero) => {
  const chave = `catalogo.generos.${genero}`
  return i18n.global.te(chave) ? i18n.global.t(chave) : genero
}
