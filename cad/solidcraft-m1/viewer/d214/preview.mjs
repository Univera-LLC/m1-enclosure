// Offline review made from the verified print meshes. No rendering during packing.
import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

const here=dirname(fileURLToPath(import.meta.url)), current=resolve(process.argv[2]);
const read=(path)=>readFile(path,'utf8');
const {revision}=JSON.parse(await read(join(current,'fit-validation.json')));
assert(['D2.14','D2.15'].includes(revision));
const models={};
for(const [rev,path] of [['D2.13',resolve(here,'../../prototype-d213/candidate')],[revision,current]]){
  const ledger=JSON.parse(await read(join(path,'stl-checks.json')));
  const report=JSON.parse(await read(join(path,'fit-validation.json')));
  assert(ledger.revision===rev&&report.revision===rev&&report.status==='passed');
  models[rev]={};
  for(const [name,row] of Object.entries(ledger.parts)){
    const key={'02':'panel','03':'base','04':'lid'}[name.slice(0,2)];
    if(!key)continue;
    const bytes=await readFile(join(path,name));
    assert.equal(createHash('sha256').update(bytes).digest('hex'),row.sha256);
    assert.equal(row.sha256,report['measured_print_'+key+'_sha256']);
    models[rev][key]={shift:row.registered_to_bed_translation_mm,angle:row.rotation_xyz_deg[0],data:bytes.toString('base64')};
  }
}
const bundle=await build({entryPoints:[join(here,'preview.js')],bundle:true,write:false,minify:true,legalComments:'inline',target:'es2021'});
const readSection=(await readFile(join(current,revision==='D2.15'?'rear-lips.svg':'rear-channels.svg'))).toString('base64');
const html=(await read(join(here,'preview.html'))).replaceAll('D2.14',revision).replace('__MODELS__',()=>JSON.stringify(models))
  .replace('__SECTIONS__',()=>(readSection)).replace('__SCRIPT__',()=>bundle.outputFiles[0].text.replaceAll('</script','<\\/script'))
  .replace('__THREE__',await read(join(here,'../node_modules/three/LICENSE')));
await writeFile(join(current,revision+'.html'),html,{flag:'wx'});
