export const escape = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')

const designs = {
  urban: {font: 'Arial,sans-serif', weight: 800, size: 106, position: 'center 60%', shade: 'linear-gradient(180deg,#050807a0,transparent 42%,transparent 77%,#000a)'},
  detail: {font: 'Georgia,serif', weight: 500, size: 116, position: 'center 53%', shade: 'linear-gradient(90deg,#0b0a09bd,transparent 72%),linear-gradient(0deg,#000a,transparent 24%)'},
  everyday: {font: 'Georgia,serif', weight: 500, size: 116, position: 'center 69%', shade: 'linear-gradient(180deg,#131207aa,transparent 43%,transparent 76%,#160e06bf)'},
}

export function campaignHtml({brand, title, dataUrl, composition}) {
  const style = designs[composition]
  const size = title.length > 60 ? 66 : title.length > 32 ? 84 : style.size
  return `<!doctype html><html lang="es"><meta charset="utf-8"><style>
  *{box-sizing:border-box}body{margin:0;background:#131311;color:#fff3dc}
  main{position:relative;width:100vw;height:100vh}
  img,.shade{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:${style.position}}
  .shade{background:${style.shade}}
  h1{position:absolute;left:6%;top:8%;width:60%;margin:0;padding-bottom:10px;font:${style.weight} ${size}px/1.04 ${style.font};letter-spacing:-4px;overflow-wrap:anywhere;text-shadow:0 2px 15px #0009}
  footer{position:absolute;bottom:6%;left:6%;right:6%;display:flex;align-items:end;justify-content:space-between;gap:28px;font:28px Arial,sans-serif}
  small{font-size:16px;letter-spacing:1px;text-transform:uppercase;text-align:right}
  </style><main><img src="${dataUrl}" alt=""><div class="shade"></div>
  <h1>${escape(title)}</h1><footer><strong>${escape(brand.name)}</strong><small>Imagen sintética · Demostración</small></footer></main></html>`
}
