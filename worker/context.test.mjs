import assert from 'node:assert/strict'
import {test} from 'node:test'
import {active, displayTitle, normalizeContext} from './context.js'

test('traduce la marca y los hechos de AG-CTX sin inventar un inicio de vigencia', () => {
  const now = Date.parse('2026-12-14T13:00:00Z')
  const context = normalizeContext({
    empresa: {name: 'RetailVenture'},
    identidad_visual: {palette: ['#0A2540', '#FF6B00', '#FFFFFF']},
    facts: [
      {fact_id: 'F-010', valid_until: '2026-12-14'},
      {fact_id: 'F-011', valid_until: null},
      {fact_id: 'F-012', valid_until: '2026-02-30'},
    ],
  })
  assert.deepEqual(context.brand, {name: 'RetailVenture', foreground: '#0A2540', accent: '#FF6B00', background: '#FFFFFF'})
  assert.equal(context.facts[0].id, 'F-010')
  assert.equal(context.facts[0].valid_from, undefined)
  assert.ok(active(context.facts[0], now))
  assert.ok(!active(context.facts[0], Date.parse('2026-12-15T00:00:00Z')))
  assert.ok(!active(context.facts[1], now))
  assert.ok(!active(context.facts[2], now))
})

test('conserva la vigencia exacta del contrato previo', () => {
  const brand = {name: 'Prueba', foreground: '#000000', accent: '#888888', background: '#ffffff'}
  const fact = {id: 'X', valid_from: '2026-12-14T14:00:00Z', valid_until: '2026-12-14T19:00:00Z'}
  const context = normalizeContext({brand, facts: [fact]})
  assert.equal(context.brand, brand)
  assert.deepEqual(context.facts, [{...fact, valid_until: '2026-12-14T19:00:00.000Z'}])
  assert.ok(!active(context.facts[0], Date.parse('2026-12-14T13:00:00Z')))
  assert.ok(!active(context.facts[0], Date.parse('2026-12-14T19:00:00Z')))
})

test('solo acorta títulos de promoción con metadatos del mismo origen y fecha válida', () => {
  const fact = {text: 'Promoción vigente '.repeat(8), source: 'promotions:PROMO-003'}
  const now = Date.parse('2026-12-14T13:00:00Z')
  const promo = {promo_id: 'PROMO-003', title: 'Liquidación deportiva', valid_from: '2026-12-07', valid_to: '2026-12-27'}
  assert.equal(displayTitle({promociones_vigentes:[promo]}, fact, now), promo.title)
  assert.equal(displayTitle({promociones_vigentes:[{...promo, promo_id:'OTRA'}]}, fact, now), fact.text)
  assert.equal(displayTitle({promociones_vigentes:[promo]}, fact, Date.parse('2026-12-28')), fact.text)
})
