import { active } from './context.js'

export function normalizeBrief(brief, context) {
  if (!brief || typeof brief !== 'object' || Array.isArray(brief)) throw Error('Falta el brief de AG-EST')
  if (!('formato' in brief)) return brief
  if (brief.formato !== 'imagen_unica')
    throw Error('AG-BOR solo admite formato imagen_unica del brief de AG-EST')

  if (!Array.isArray(brief.fact_ids) || !brief.fact_ids.length)
    throw Error('AG-EST debe indicar fact_ids del contexto de AG-CTX')
  const ids = [...new Set(brief.fact_ids)]
  const facts = ids.map(id => {
    const fact = context.facts.find(entry => entry.id === id)
    if (!fact || typeof fact.source !== 'string' || !fact.source.trim() ||
        typeof fact.text !== 'string' || !fact.text.trim() || !active(fact))
      throw Error('El brief referencia un hecho de AG-CTX ausente o no vigente: ' + id)
    return fact
  })

  if (!Array.isArray(brief.item_ids) || brief.item_ids.some(id => typeof id !== 'string' || !id.trim()))
    throw Error('AG-EST debe enviar item_ids como lista')
  const items = [...new Set(brief.item_ids)]
  const normalized = {
    format: '4:5',
    template: 'auto',
    title_fact_id: facts[0].id,
    detail_fact_id: (facts[1] ?? facts[0]).id,
  }
  if (items.length === 0) {
    const themeFact = facts.find(fact => fact.source.startsWith('promotions:')) ?? facts[0]
    normalized.theme_fact_id = themeFact.id
  }
  if (items.length === 1) {
    const productFact = facts.find(fact => fact.source === 'catalog_items:' + items[0])
    if (!productFact) throw Error('El ítem elegido requiere un hecho vigente de catálogo en fact_ids')
    normalized.product_id = items[0]
    normalized.product_fact_id = productFact.id
  }
  return normalized
}
