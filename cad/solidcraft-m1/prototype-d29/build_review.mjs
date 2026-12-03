// Assemble a local single-file review from native candidate exports, without drawing a frame.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
const here=dirname(fileURLToPath(import.meta.url)), viewer=join(here,'../viewer');
const {build}=createRequire(join(viewer,'package.json'))('esbuild');
const [src,dest]=process.argv.slice(2).map(p=>resolve(p));
assert(src&&dest,'node build_review.mjs CAD_OUTPUT REVIEW_DIRECTORY');
const report=JSON.parse(await readFile(join(src,'cad-validation.json')));
assert.match(report.revision,/D2\.9/i);
const groups=Object.entries(report.groups).filter(([,names])=>names.length);
const required=['base','lid','panel','saddle','lid_screws','boards','population','socket','socket_insert'];
assert.deepEqual(groups.map(([name])=>name).sort(),required.sort(),'Review must contain the native parts actually in the trial.');
const sha=data=>createHash('sha256').update(data).digest('hex');
async function asset(file,digest){
  const data=await readFile(file);
  assert.equal(sha(data),digest,file);
  return gzipSync(data).toString('base64');
}
const payload=Object.fromEntries(await Promise.all(groups.map(async ([name])=>[name,await asset(join(src,'geometry',name+'.glb'),report.geometry_sha256[name+'.glb'])])));
payload.mac=await asset(join(src,'board-study/mac-board-reference.glb'),report.owner_board_sha256);
const shell=['D2_MONO_BASE','D2_TOP_COVER','D26_PROFILED_IO_PLATE',...report.groups.lid_screws].map(key=>report.bodies[key].bbox);
const limits=[0,1,2].map(i=>Math.max(...shell.map(b=>b.max[i]))-Math.min(...shell.map(b=>b.min[i])));
const dims=limits.map(n=>Math.round(n*100)/100).join(' × ');
const bundle=await build({entryPoints:[join(here,'model.js')],bundle:true,write:false,format:'iife',minify:true,
  legalComments:'none',nodePaths:[join(viewer,'node_modules')],target:'es2022'});
const template=await readFile(join(here,'model.html'),'utf8');
const files={'__SIZE__':dims,'__BUNDLE__':bundle.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'),
  '__ASSETS__':JSON.stringify(payload),'__LICENSE__':await readFile(join(viewer,'node_modules/three/LICENSE'),'utf8')};
const html=template.replace(/__(?:SIZE|BUNDLE|ASSETS|LICENSE)__/g,k=>files[k]);
await mkdir(dest,{recursive:true});await writeFile(join(dest,'model.html'),html,{flag:'wx'});
console.log('Local D2.9 GPU view:',dims,'mm bare shell;',groups.length+1,'verified GLBs.');
