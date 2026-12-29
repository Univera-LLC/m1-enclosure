// Validate recorded hardware tests for the exact Pages artifact. Only "record" opens a browser.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {mkdtemp,readFile,readdir,rm,writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {isHardwareRenderer} from '../cad/solidcraft-m1/viewer/d28/hardware-renderer.mjs';

const [mode,folder,receipt]=process.argv.slice(2);
assert(['record','verify'].includes(mode)&&folder&&receipt,'Usage: node tools/pages_gpu_check.mjs record|verify STAGED_SITE RECEIPT');
const root=fileURLToPath(new URL('../',import.meta.url)), site=resolve(folder);
const viewer='cad/solidcraft-m1/viewer/';
const tests=['tools/pages_gpu_check.mjs',viewer+'package-lock.json',
  ...['d28/site.mjs','d28/atlas-browser.mjs','d28/browser-lib.mjs','d28/hardware-renderer.mjs',
      'd26/browser.mjs','d26/preview.mjs','d26/catalog.js'].map(name=>viewer+name)];
const sha=buf=>createHash('sha256').update(buf).digest('hex');
async function entries(dir,prefix=''){
  const files=[];
  for(const entry of await readdir(dir,{withFileTypes:true})){
    assert(!entry.isSymbolicLink(),'No symlinks in Pages artifact');
    const name=prefix+entry.name;
    if(entry.isDirectory())files.push(...await entries(join(dir,entry.name),name+'/'));
    else {assert(entry.isFile());files.push(name);}
  }
  return files;
}
async function digest(base,names){
  const h=createHash('sha256');
  for(const name of [...names].sort())h.update(name+'\0'+sha(await readFile(join(base,name)))+'\n','utf8');
  return h.digest('hex');
}
const routes=await entries(site), routeSet=new Set(routes);
const revision=JSON.parse(await readFile(join(root,'project.json'),'utf8')).revision;
const identity={revision,route_count:routes.length,pages_sha256:await digest(site,routes),
  index_sha256:sha(await readFile(join(site,'index.html'))),suite_sha256:await digest(root,tests)};
function checkResult(result){
  assert(isHardwareRenderer(result.renderer),'a physical GPU is required');
  assert.equal(result.d27_archive,'passed');
  assert.deepEqual(result.checks.map(x=>[x.revision,x.shell_mm,x.downloads]),
    [['D2.15',[167,109.91,32.9],11],['D2.13',[167,109.91,32.9],11],['D2.12',[167,109.91,32.9],11],['D2.11',[167,109.91,33.9],11],['D2.10',[167,109.91,33.9],11],
     ['D2.9',[167,109.91,35.4],11],['D2.8',[170,111.91,39],19]].slice(['D2.15','D2.13','D2.12','D2.11','D2.10','D2.9','D2.8'].indexOf(revision)));
  for(const x of result.checks)assert(x.views===8&&x.port_probes===16&&x.mobile&&x.static_gallery&&x.service_motion);
}
if(mode==='verify'){
  const stored=JSON.parse(await readFile(receipt,'utf8'));
  assert.deepEqual(stored.artifact,identity,'staged bytes or GPU suite differ; rerun record on hardware');
  checkResult(stored.result);
}else{
  const scratch=await mkdtemp(join(tmpdir(),'pages-hardware-'));
  const resultPath=join(scratch,'result.json'), prefix='/m1-enclosure/';
  const types={html:'text/html; charset=utf-8',svg:'image/svg+xml',webp:'image/webp',jpg:'image/jpeg',
    json:'application/json',md:'text/plain; charset=utf-8',png:'image/png'};
  const server=createServer((req,res)=>{
    const path=new URL(req.url,'http://localhost').pathname;
    const name=path.slice(prefix.length)+(path.endsWith('/')?'index.html':'');
    if(!path.startsWith(prefix)||!routeSet.has(name)){res.writeHead(404);res.end();return;}
    res.writeHead(200,{'content-type':types[name.split('.').pop()]||'application/octet-stream'});
    createReadStream(join(site,name)).on('error',e=>res.destroy(e)).pipe(res);
  });
  try{
    await new Promise((done,fail)=>server.once('error',fail).listen(0,'127.0.0.1',done));
    const url='http://127.0.0.1:'+server.address().port+prefix;
    const child=spawn(process.execPath,[join(root,viewer,'d28/site.mjs'),'check',url],
      {cwd:root,stdio:'inherit',env:{...process.env,ENCLOSURE_GPU_RESULT:resultPath}});
    const code=await new Promise((done,fail)=>{child.once('error',fail);child.once('exit',done);});
    assert.equal(code,0,'hardware browser suite failed');
    const result=JSON.parse(await readFile(resultPath,'utf8'));
    checkResult(result);
    assert.deepEqual(await entries(site),routes);
    assert.equal(await digest(site,routes),identity.pages_sha256,'artifact changed during test');
    await writeFile(receipt,JSON.stringify({artifact:identity,result},null,2)+'\n');
  }finally{
    server.closeAllConnections();await new Promise(done=>server.close(done));
    await rm(scratch,{recursive:true,force:true});
  }
}
console.log('Hardware test receipt '+(mode==='verify'?'verified for ':'recorded for ')+identity.route_count+' staged files.');
