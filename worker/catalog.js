import one from '../examples/assets/DEMO-SHOE-01.jpg'
import pair from '../examples/assets/DEMO-SHOE-02.jpg'
import urban from '../examples/assets/campaign/foto-urbana.jpg'
import detail from '../examples/assets/campaign/foto-detalle.jpg'
import everyday from '../examples/assets/campaign/foto-cotidiana.jpg'

const footwear = new Map([
  ['DEMO-SHOE-01', {bytes: one}],
  ['DEMO-SHOE-02', {bytes: pair}],
  ['DEMO-SHOE-URBANA', {bytes: urban, composition: 'urban'}],
  ['DEMO-SHOE-DETALLE', {bytes: detail, composition: 'detail'}],
  ['DEMO-SHOE-COTIDIANA', {bytes: everyday, composition: 'everyday'}],
])

export function assetBank(profileId, productId) {
  if (profileId === 'BP-RETAILVENTURE-DEMO' && productId === 'DEMO-CALZADO-01') return footwear
}
