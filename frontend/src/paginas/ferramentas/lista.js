// Ferramentas disponíveis (usadas no hub /ferramentas e na página inicial).
import imgChat from '@/assets/ferramentas/chat.svg'
import imgComparar from '@/assets/ferramentas/comparar.svg'
import imgExplorar from '@/assets/ferramentas/explorar.svg'
import imgPrevisao from '@/assets/ferramentas/previsao.svg'
import { t } from '@/i18n'

// nome é um getter: acompanha o idioma atual.
const ferramenta = (chave, dados) => ({ ...dados, get nome() { return t(`ferramentas.nomes.${chave}`) } })

export const TOOLS = [
  ferramenta('previsao', { rota: '/ferramentas/previsao', imagem: imgPrevisao, icone: 'grafico', cor: '#b77cf2' }),
  ferramenta('comparar', { rota: '/ferramentas/comparar', imagem: imgComparar, icone: 'balanca', cor: '#66c0f4' }),
  ferramenta('agentes', { rota: '/ferramentas/agentes', imagem: imgChat, icone: 'chat', cor: '#a4d007' }),
  ferramenta('explorar', { rota: '/jogos', imagem: imgExplorar, icone: 'banco', cor: '#ff8f4d' }),
]
