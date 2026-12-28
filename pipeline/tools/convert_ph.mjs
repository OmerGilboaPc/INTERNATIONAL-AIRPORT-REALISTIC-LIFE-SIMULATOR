// Convert Poly Haven CC0 models to plain GLB for the bake plus shared runtime textures.
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {dequantize,flatten,join} from '@gltf-transform/functions';import {MeshoptDecoder} from 'meshoptimizer';import sharp from 'sharp';import fs from 'fs';
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const [src,out,tex]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});fs.mkdirSync(tex,{recursive:true});const avg={},mats={};
const use=['bench.painted','chair.arm-modern','chair.dining','chair.lounge-midcentury','decor.books','decor.vase-ceramic','decor.vase-tall','light.pendant-modern','light.pendant-industrial','ottoman.round','plant.floor-02','plant.floor-tall','plant.table','planter.box-long','sofa.three-seat','sofa.two-seat','stool.bar-metal','table.cafe-round','table.coffee-rect','table.side-tall','outdoor.table-set'];
for(const id of use){const d=await io.read(`${src}/${id}.glb`);await d.transform(dequantize());let tris=0;
 let k=0;for(const m of d.getRoot().listMaterials()){const n=`${id}.${k++}`;m.setName(n);const e={rough:m.getRoughnessFactor(),metal:m.getMetallicFactor(),alpha:m.getAlphaMode(),cut:m.getAlphaCutoff(),two:m.getDoubleSided(),c:m.getBaseColorFactor()};
  for(const [s,t] of [['c',m.getBaseColorTexture()],['n',m.getNormalTexture()],['r',m.getMetallicRoughnessTexture()]]) if(t){const f=`${n}_${s}.webp`;await sharp(t.getImage()).resize(1024,1024,{fit:'inside',withoutEnlargement:true}).webp({quality:s==='n'?86:80,alphaQuality:85}).toFile(`${tex}/${f}`);e[s+'t']=f;if(s==='c'){const st=await sharp(t.getImage()).stats();avg[n]=st.channels.slice(0,3).map(c=>Math.pow(c.mean/255,2.2));}t.dispose()}
  mats[n]=e;for(const x of ['setBaseColorTexture','setNormalTexture','setMetallicRoughnessTexture','setOcclusionTexture','setEmissiveTexture'])m[x](null);}
 for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())tris+=p.getIndices().getCount()/3;
 for(const x of d.getRoot().listExtensionsUsed())if(/meshopt/i.test(x.extensionName))x.dispose();await io.write(`${out}/${id}.glb`,d);console.log(id,Math.round(tris),k);}
fs.writeFileSync(`${out}/avg.json`,JSON.stringify(avg));fs.writeFileSync(`${tex}/ph.json`,JSON.stringify(mats));
