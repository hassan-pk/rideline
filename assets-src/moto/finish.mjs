// Packs the raw GLB from Blender: joins equal vertices, stores normals, UVs and colours in fewer bytes.
// Positions stay plain floats, so that no node gets a scale of its own and no decoder is needed in the game.
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { KHRONOS_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, quantize, reorder } from '@gltf-transform/functions';

const [src, dst] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(KHRONOS_EXTENSIONS);
const doc = await io.read(src);
await doc.transform(
  dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.TEXTURE] }),
  weld(),
  quantize({ pattern: /^(NORMAL|COLOR_0|TEXCOORD_0)$/, quantizeNormal: 10, quantizeColor: 12, quantizeTexcoord: 14 }),
  prune({ keepLeaves: true, keepAttributes: true }),
);
for (const m of doc.getRoot().listMaterials()) {
  const { factor } = m.getExtras();
  if (factor) m.setBaseColorFactor([...factor, 1]);
  m.setExtras({});
}
doc.getRoot().getAsset().generator = 'assets-src/moto';
await io.write(dst, doc);
