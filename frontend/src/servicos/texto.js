// Markdown bem simples para as respostas dos agentes: negrito, listas, títulos e separador.
// Escapa o HTML antes, então nada que venha da API vira tag.
const escapar = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])

const inline = (s) => escapar(s)
  .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  .replace(/`([^`]+)`/g, '<code>$1</code>')

export function formatarResposta(texto = '') {
  const html = []
  let lista = null
  const fecharLista = () => { if (lista) { html.push(`</${lista}>`); lista = null } }
  for (const bruta of texto.split('\n')) {
    const linha = bruta.trimEnd()
    const item = linha.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/)
    if (item) {
      const tipo = item[1] ? 'ol' : 'ul'
      if (lista !== tipo) { fecharLista(); html.push(`<${tipo}>`); lista = tipo }
      html.push(`<li>${inline(item[2])}</li>`)
      continue
    }
    fecharLista()
    if (!linha.trim()) continue
    if (/^-{3,}$/.test(linha.trim())) html.push('<hr>')
    else if (/^#{1,4}\s/.test(linha)) html.push(`<h4>${inline(linha.replace(/^#+\s/, ''))}</h4>`)
    else html.push(`<p>${inline(linha)}</p>`)
  }
  fecharLista()
  return html.join('')
}
