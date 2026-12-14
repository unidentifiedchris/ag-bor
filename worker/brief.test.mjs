import assert from 'node:assert/strict'
import { test } from 'node:test'
import { normalizeBrief } from './brief.js'

const context = {
  facts: [
    {id: 'F-001', text: 'Liquidación deportiva', source: 'promotions:PROMO-003', valid_until: '2099-01-01'},
    {id: 'F-010', text: 'Calzado deportivo', source: 'catalog_items:PRD0215', valid_until: '2099-01-01'},
  ],
}
const brief = {formato:'imagen_unica', fact_ids:['F-001'], item_ids:[], hechos:[{id:'F-001',texto:''}]}

test('acepta el brief de EXE-0070 y toma el hecho del contexto aunque hechos.texto venga vacío', () => {
  assert.deepEqual(normalizeBrief(brief,context),{
    format:'4:5', template:'auto', title_fact_id:'F-001', detail_fact_id:'F-001', theme_fact_id:'F-001',
  })
})
test('resuelve un producto solo a partir del hecho de catálogo citado', () => {
  const input={...brief,fact_ids:['F-001','F-010'],item_ids:['PRD0215']}
  const output=normalizeBrief(input,context)
  assert.equal(output.product_id,'PRD0215')
  assert.equal(output.product_fact_id,'F-010')
  assert.equal(output.theme_fact_id, undefined)
  assert.throws(()=>normalizeBrief({...input,fact_ids:['F-001']},context),/catálogo/)
})
test('rechaza hechos desconocidos y formatos que el agente no puede renderizar', () => {
  assert.throws(()=>normalizeBrief({...brief,fact_ids:['F-999']},context),/ausente/)
  assert.throws(()=>normalizeBrief({...brief,formato:'carrusel'},context),/imagen_unica/)
})
test('conserva el brief original de AG-BOR', () => {
  const legacy={format:'1:1',template:'auto',title_fact_id:'F-001',detail_fact_id:'F-010'}
  assert.equal(normalizeBrief(legacy,context),legacy)
})

test('usa una promoción citada como tema sin seleccionar un artículo del catálogo', () => {
  const output=normalizeBrief({...brief, fact_ids:['F-010','F-001']},context)
  assert.equal(output.theme_fact_id,'F-001')
  assert.equal(output.product_id,undefined)
})
