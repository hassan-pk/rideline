// Packs the raw GLB from Blender: joins equal vertices, stores normals, UVs and colours in fewer bytes.
// Positions stay plain floats, so that no node gets a scale of its own and no decoder is needed in the game.
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { KHRONOS_EXTENSIONS, KHRTextureTransform } from '@gltf-transform/extensions';
import { dedup, prune, weld, quantize } from '@gltf-transform/functions';

const [src, dst] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(KHRONOS_EXTENSIONS);
const doc = await io.read(src);

// The tiling pictures of `parts` need U beyond 0..1. Squeezed by 12 it fits into two bytes; the material stretches it back.
const SQUEEZE = 12;
const seen = new Set();
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
  const uv = p.getAttribute('TEXCOORD_0');
  if (p.getMaterial()?.getName() !== 'parts' || !uv || seen.has(uv)) continue;
  seen.add(uv);
  for (let i = 0; i < uv.getCount(); i++) {
    const [u, v] = uv.getElement(i, []);
    const s = u / SQUEEZE + 0.5;
    if (s < 0 || s > 1) throw new Error(`U ${u} does not fit`);
    uv.setElement(i, [s, v]);
  }
}
const ext = doc.createExtension(KHRTextureTransform);
for (const m of doc.getRoot().listMaterials()) {
  if (m.getName() !== 'parts') continue;
  for (const info of [m.getBaseColorTextureInfo(), m.getMetallicRoughnessTextureInfo(), m.getNormalTextureInfo()]) {
    info?.setExtension('KHR_texture_transform', ext.createTransform().setScale([SQUEEZE, 1]).setOffset([-SQUEEZE / 2, 0]));
  }
}
await doc.transform(
  dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.TEXTURE] }),
  weld(),
  quantize({ pattern: /^(NORMAL|COLOR_0|TEXCOORD_0)$/, quantizeNormal: 10, quantizeColor: 8, quantizeTexcoord: 14 }),
  prune({ keepLeaves: true, keepAttributes: true }),
);
for (const m of doc.getRoot().listMaterials()) {
  const { factor } = m.getExtras();
  if (factor) m.setBaseColorFactor([...factor, 1]);
  m.setExtras({});
}
doc.getRoot().getAsset().generator = 'assets-src/moto';
await io.write(dst, doc);
