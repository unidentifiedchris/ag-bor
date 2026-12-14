import { DurableObject } from 'cloudflare:workers'
import { build } from './post.js'

const json = Response.json.bind(Response)

export class Drafts extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env)
    this.running = new Map()
  }

  async invoke(id, body, origin) {
    if (!this.running.has(id)) {
      const work = this.create(id, body, origin).finally(() => this.running.delete(id))
      this.running.set(id, work)
    }
    return this.running.get(id)
  }

  async create(id, body, origin) {
    const db = this.ctx.storage
    const cached = await db.get('draft:' + id)
    if (cached && Date.now() < cached.until) return cached.response
    const started_at = new Date().toISOString()
    const {draft, image, sources, until, decision} = await build(body, this.env, db)
    const filename = crypto.randomUUID() + '.jpg'
    draft.asset_url = origin + '/assets/' + filename
    draft.asset_sha256 = await hash(image)
    const response = {agent_id:'AG-BOR', contract_version:'1.0', execution_id:body.execution_id,
      status:'completed', output:{borrador:draft}, data_sources:sources, warnings:draft.synthetic ? ['Imagen sintética'] : [],
      error:null, started_at, finished_at:new Date().toISOString()}
    await db.put({['file:'+filename]:image, ['draft:'+id]:{until,response},
      ['trace:'+body.execution_id+':'+id]:{step:4,iteration:body.iteration,input_hash:id,decision,response}})
    return response
  }

  async image(name) { return this.ctx.storage.get('file:'+name) }
  async traces(id) {
    return [...(await this.ctx.storage.list({prefix:'trace:'+id+':',limit:50})).values()]
  }
}

async function hash(bytes) {
  return Buffer.from(await crypto.subtle.digest('SHA-256',bytes)).toString('hex')
}

export default {
  async fetch(req, env) {
    const {pathname:path,origin} = new URL(req.url)
    if (path === '/health' && req.method === 'GET')
      return json({agent_id:'AG-BOR',status:env.ORQ_TOKEN?'ok':'unconfigured',step:4},{status:env.ORQ_TOKEN?200:503})
    const db = env.DRAFTS.getByName('ag-bor')
    if (['GET', 'HEAD'].includes(req.method) && /^\/assets\/[a-f0-9-]{36}\.jpg$/.test(path)) {
      const bytes = await db.image(path.slice(8))
      if (!bytes) return new Response(null, {status: 404})
      return new Response(req.method === 'HEAD' ? null : bytes, {headers: {
        'Content-Type': 'image/jpeg',
        'Content-Length': String(bytes.byteLength),
        'Cache-Control': 'private, max-age=300',
      }})
    }
    if (env.ADMIN_TOKEN && req.headers.get('Authorization') === 'Bearer '+env.ADMIN_TOKEN && /^\/traces\/[\w-]{1,80}$/.test(path))
      return json(await db.traces(path.slice(8)))
    if (!env.ORQ_TOKEN || req.method !== 'POST' || !(path === '/orq/'+env.ORQ_TOKEN+'/invoke' ||
        (path === '/invoke' && req.headers.get('Authorization') === 'Bearer '+env.ORQ_TOKEN)))
      return new Response(null,{status:404})
    let flat = false
    try {
      const raw = await req.text()
      if(raw.length>250000) throw Error('Entrada demasiado grande')
      const body = JSON.parse(raw)
      flat = !body.input
      if (!/^[\w-]{1,80}$/.test(body.execution_id || '') || !body.business_profile_id || !Number.isInteger(body.iteration) || body.iteration<1 ||
          (!flat && (body.step!==4 || body.agent_id!=='AG-BOR' || body.contract_version!=='1.0'))) throw Error('Sobre inválido para el paso 4')
      const {sent_at,...identity}=body
      const id=await hash(new TextEncoder().encode(JSON.stringify([origin,identity])))
      const result=await Promise.race([db.invoke(id,body,origin),new Promise((_,reject)=>setTimeout(()=>reject(Error('Tiempo de espera agotado')),26000))])
      if (!flat) return json(result)
      const {output,error,...rest}=result
      return json({...rest,status:'ok',data:output})
    } catch(e) {
      const message=String(e.message).split('Error: ').pop().slice(0,220)
      return json(flat ? {status:'error',message} : {status:'failed',agent_id:'AG-BOR',error:{code:'BOR_ERROR',message}})
    }
  }
}
