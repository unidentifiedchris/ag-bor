import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const url = new URL(process.env.AG_BOR_URL)
const sample = JSON.parse(readFileSync(new URL('../examples/orq.json', import.meta.url)))
sample.execution_id = crypto.randomUUID()
if (process.argv.includes('--ai')) sample.input.contexto_previo['AG-EST'].brief.template = 'auto'
async function invoke(body) {
  const start = Date.now()
  const res = await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  assert.equal(res.status,200)
  const result=await res.json()
  assert.ok(Date.now()-start<30000)
  return result
}
assert.equal((await fetch(new URL('/health',url))).status,200)
const result=await invoke(sample)
assert.equal(result.status,'completed',result.error?.message)
const draft=result.output.borrador
const asset=await fetch(draft.asset_url)
assert.equal(asset.headers.get('content-type'),'image/jpeg')
const bytes = Buffer.from(await asset.arrayBuffer())
assert.equal(createHash('sha256').update(bytes).digest('hex'),draft.asset_sha256)
const assetHead = await fetch(draft.asset_url, {method:'HEAD'})
assert.equal(assetHead.status,200)
assert.equal(assetHead.headers.get('content-type'),'image/jpeg')
assert.equal(assetHead.headers.get('content-length'),String(bytes.length))
assert.equal((await assetHead.arrayBuffer()).byteLength,0)
const unknown = new URL('/assets/' + crypto.randomUUID() + '.jpg', url)
assert.equal((await fetch(unknown,{method:'HEAD'})).status,404)
assert.deepEqual(await invoke({...sample,sent_at:new Date().toISOString()}),result)
const flat={...sample.input,execution_id:sample.execution_id,iteration:1,business_profile_id:sample.business_profile_id}
assert.equal((await invoke({...flat,contexto_previo:{}})).status,'error')
assert.equal((await invoke(flat)).status,'ok')
console.log('Salud, contratos, JPEG, integridad y reintento verificados')
