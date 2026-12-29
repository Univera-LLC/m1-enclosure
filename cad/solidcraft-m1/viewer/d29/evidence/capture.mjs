// Only capture the D2.9 draft after checking the active GPU and embedded geometry.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
import {launch,hardwareRenderer} from '../../d28/browser-lib.mjs';
import {portViews, viewKeys} from '../catalog.js';

export async function captureAtlas(draft,output,reportBytes,revision){
assert(draft&&output,'Usage: node capture.mjs DRAFT_SITE NEW_OUTPUT_DIR');
const geometry=JSON.parse(reportBytes);
assert.equal(geometry.revision,revision);
const url=pathToFileURL(resolve(draft,'index.html')).href;
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const browser=await launch();
try{
  const session=await browser.newBrowserCDPSession();
  const gpu_renderer=hardwareRenderer((await session.send('SystemInfo.getInfo')).gpu);
  await session.detach();
  const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
  const failures=[], posters={};
  page.on('pageerror',err=>failures.push(err.message));
  const inspect=()=>page.evaluate(()=>window.m1Atlas.inspect());
  const paint=()=>page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  const go=async search=>{await page.goto(url+search);await page.locator('html[data-render="3d"]').waitFor();await paint();};
  await go('');
  for(const [id,key] of [['model-bytes','assembly_sha256'],['atlas-reference-bytes','reference_sha256']]){
    assert.equal(sha(gunzipSync(Buffer.from(await page.locator('#'+id).textContent(),'base64'))),geometry[key]);
  }
  assert.equal(geometry.mount_trial.mesh_count,92);
  if(revision==='D2.12'||revision==='D2.13'||revision==='D2.15'){
    const pd=geometry.port_fit.ports.find(p=>p.id==='PD');
    assert.deepEqual(geometry.size_xyz_mm,[167,109.91,32.9]);
    assert.equal(geometry.mount_trial.dimensions.bearing_z,11.5);
    assert.equal(pd.opening_center_xz_mm[1],20.04);
    assert.equal(pd.axis_xz_mm[1],20.14);
    assert.equal(geometry.service.power_datum_offsets_xyz_mm.socket[2],-2.06);
  }
  if(revision==='D2.10'){
    assert.deepEqual(geometry.size_xyz_mm,[167,109.91,33.9]);
    assert.equal(geometry.mount_trial.dimensions.bearing_z,12.5);
    assert.equal(geometry.port_fit.ports.find(p=>p.id==='PD').axis_xz_mm[1],22.2);
  }
  if(revision==='D2.11'){
    const pd=geometry.port_fit.ports.find(p=>p.id==='PD'),row=geometry.trial_fit.pd_alignment.revisions[revision];
    assert.deepEqual(geometry.size_xyz_mm,[167,109.91,33.9]);
    assert.equal(pd.opening_center_xz_mm[1],21.04);
    assert.equal(pd.axis_xz_mm[1],21.14);
    assert.equal(row.ethernet_main_center_z_mm,pd.opening_center_xz_mm[1]);
    assert.equal(geometry.service.power_datum_offsets_xyz_mm.socket[2],-1.06);
  }
  await mkdir(resolve(output));await mkdir(join(output,'posters'));
  async function capture(id){
    await paint();
    const s=await inspect();assert.equal(s.revision,revision);
    assert(s.visible.length&&s.labels&&!s.visible.some(k=>['feet','pcbscrews','blank','loom'].includes(k)),id);
    const hide=await page.addStyleTag({content:'#pins,#leaders,.stage-head,.stage-foot,#poster{visibility:hidden!important}#stage:focus{outline:none!important;box-shadow:none!important}'});
    try{
      const png=await page.locator('#stage').screenshot({animations:'disabled'});
      const encoded=await page.evaluate(async base64=>{
        const bitmap=await createImageBitmap(await (await fetch('data:image/png;base64,'+base64)).blob());
        const c=document.createElement('canvas');c.width=bitmap.width;c.height=bitmap.height;
        c.getContext('2d').drawImage(bitmap,0,0);bitmap.close();return c.toDataURL('image/webp',.87).split(',')[1];
      },png.toString('base64'));
      const frame=Buffer.from(encoded,'base64');
      assert(frame.length>2000&&frame.toString('ascii',8,12)==='WEBP',id);
      posters[id]=sha(frame);await writeFile(join(output,'posters',id+'.webp'),frame);
    }finally{await hide.evaluate(el=>el.remove());}
  }
  for(const view of viewKeys){
    await page.locator('#tabs [data-view="'+view+'"]').click();await paint();
    const state=await inspect();assert.equal(state.view,view);
    if(view==='inside')assert.equal(state.socketWitness?.distance,5.95);
    if(view==='power'){
      await go('?view=power&mounts=1&spread=40');
      const power=await inspect();
      assert(power.mounts&&power.spread===40&&power.visible.includes('floorDetail')&&!power.visible.includes('lidDetail'));
    }
    await capture(view);
    if(view==='board'){
      await page.locator('#side-back').click();assert.equal((await inspect()).side,'back');
      await capture('board-back');await page.locator('#side-top').click();
    }
    if(view==='rear'){
      for(const kind of Object.keys(portViews).filter(k=>k!=='all')){
        await page.locator('#port-tools [data-port="'+kind+'"]').click();assert.equal((await inspect()).port,kind);
        await capture('rear-'+kind);
      }
      await page.locator('#port-tools [data-port="all"]').click();
      for(const [level,id] of [[36,'rear-lid'],[71,'rear-feed'],[74,'rear-clear'],[100,'rear-open']]){
        await page.locator('#spread').fill(String(level));assert.equal((await inspect()).spread,level);await capture(id);
      }
      await go('?view=rear&part=panel&solo=1&side=back');
      assert.deepEqual((await inspect()).visible,['panel']);await capture('panel-back');
    }
  }
  assert.equal(Object.keys(posters).length,20);assert.equal(new Set(Object.values(posters)).size,20);
  assert.deepEqual(failures,[]);
  const result={revision:geometry.revision,edition:geometry.edition,assembly_sha256:geometry.assembly_sha256,
    reference_sha256:geometry.reference_sha256,base_sha256:geometry.base_sha256,geometry_sha256:sha(reportBytes),gpu_renderer,posters};
  await writeFile(join(output,'posters.json'),JSON.stringify(result,null,2)+'\n');
  console.log(revision+': 20 checked atlas frames bound to assembly '+result.assembly_sha256+' on '+gpu_renderer);
}finally{await browser.close();}
}
if(import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  await captureAtlas(process.argv[2],process.argv[3],await readFile(new URL('./geometry.json',import.meta.url)),'D2.9');
}
