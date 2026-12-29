import {build} from '../viewer/node_modules/esbuild/lib/main.js';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const here=fileURLToPath(new URL('.',import.meta.url)), dest=resolve(process.argv[2],'print');
const viewer=resolve(here,'../viewer'), read=p=>readFile(p,'utf8');
const sha=data=>createHash('sha256').update(data).digest('hex');
const report=JSON.parse(await read(join(dest,'air-checks.json')));
const data={models:[],stats:[report.front,report.lid_main]};
for(const folder of [resolve(here,'../prototype-d215/candidate'),dest]){
  const model={};
  const {parts}=JSON.parse(await read(join(folder,'stl-checks.json')));
  for(const [name,row] of Object.entries(parts)){
    if(!['03','04'].includes(name.slice(0,2)))continue;
    const bytes=await readFile(join(folder,name));
    assert.equal(sha(bytes),row.sha256);
    model[name.slice(0,2)]={shift:row.registered_to_bed_translation_mm,rx:row.rotation_xyz_deg[0],mesh:bytes.toString('base64')};
  }
  data.models.push(model);
}
const atlas=join(viewer,'d215/evidence'), glb=await readFile(join(atlas,'assembly.glb'));
assert.equal(sha(glb),JSON.parse(await read(join(atlas,'geometry.json'))).assembly_sha256);
data.reference=glb.toString('base64');
const bundle=await build({entryPoints:[join(here,'review.js')],nodePaths:[join(viewer,'node_modules')],
  bundle:true,write:false,minify:true,legalComments:'inline',target:'es2021'});
const awaitLicense=await read(join(viewer,'node_modules/three/LICENSE'));
const html=(await read(join(here,'review.html'))).replace('__DATA__',()=>JSON.stringify(data))
  .replace('__THREE__',()=>awaitLicense).replace('__SCRIPT__',()=>bundle.outputFiles[0].text.replaceAll('</script','<\\/script'));
await writeFile(join(dest,'Air.html'),html,{flag:'wx'});
