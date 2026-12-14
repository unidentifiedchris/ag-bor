const hexColor = /^#[0-9a-f]{6}$/i
const dateOnly = /^\d{4}-\d{2}-\d{2}$/

function expiration(value) {
  if (typeof value !== 'string') return NaN
  const timestamp = Date.parse(value)
  if (!dateOnly.test(value)) return timestamp
  if (!Number.isFinite(timestamp) || new Date(timestamp).toISOString().slice(0, 10) !== value) return NaN
  return timestamp + 86_400_000
}

export function active(fact, now = Date.now()) {
  return (fact.valid_from === undefined || Date.parse(fact.valid_from) <= now) &&
    now < expiration(fact.valid_until)
}

export function normalizeContext(context) {
  const {empresa, identidad_visual, brand} = context
  const native = brand === undefined && Boolean(empresa && identidad_visual)
  let colors = brand
  if (native) {
    const palette = identidad_visual.palette
    if (Array.isArray(palette) && palette.length === 3) {
      const [foreground, accent, background] = palette
      colors = {name: empresa.name, foreground, accent, background}
    }
  }
  if (typeof colors?.name !== 'string' || !colors.name.trim() ||
      ![colors.foreground, colors.background, colors.accent].every(color => typeof color === 'string' && hexColor.test(color))) {
    throw Error('AG-CTX debe entregar brand o empresa.name e identidad_visual.palette con tres colores hexadecimales')
  }
  if (!Array.isArray(context.facts)) throw Error('AG-CTX debe entregar facts')
  const facts = context.facts.map(fact => {
    const id = fact.id ?? fact.fact_id
    if (fact.id && fact.fact_id && fact.id !== fact.fact_id) throw Error('AG-CTX entregó identificadores de hecho contradictorios')
    const until = expiration(fact.valid_until)
    return {...fact, id, valid_until: Number.isFinite(until) ? new Date(until).toISOString() : null}
  })
  const ids = facts.map(fact => fact.id)
  if (ids.some(id => typeof id !== 'string' || !id.trim()) || new Set(ids).size !== ids.length)
    throw Error('AG-CTX debe entregar identificadores de hechos únicos')
  return {...context, brand: colors, facts}
}

export function displayTitle(context, fact, now = Date.now()) {
  if (fact.text.length <= 100 || !fact.source.startsWith('promotions:')) return fact.text
  const promotion = context.promociones_vigentes?.find(item => 'promotions:' + item.promo_id === fact.source)
  const title = promotion?.title
  return typeof title === 'string' && title.trim() &&
    active({valid_from: promotion.valid_from, valid_until: promotion.valid_to}, now) ? title : fact.text
}
