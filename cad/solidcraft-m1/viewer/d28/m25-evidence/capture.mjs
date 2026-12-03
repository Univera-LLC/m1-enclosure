// Capture the trial page itself; reject the old geometry even in visually identical views.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
import {launch} from '../browser-lib.mjs';
import {portViews, viewKeys} from '../atlas-runtime/catalog.js';

const [draft, output]=process.argv.slice(2);
assert(draft&&output,'Usage: node capture.mjs DRAFT_SITE NEW_OUTPUT_DIR');
const geometry=JSON.parse(await readFile(new URL('./geometry.json',import.meta.url)));
const url=pathToFileURL(resolve(draft,'index.html')).href;
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const browser=await launch();
try{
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
  assert.equal(geometry.edition,'M2.5');assert.equal(geometry.mount_trial.mesh_count,96);
  await mkdir(resolve(output));await mkdir(join(output,'posters'));
  async function capture(id){
    await paint();
    const s=await inspect();assert.equal(s.revision,'D2.8');
    assert(s.visible.length&&s.labels&&!s.visible.some(k=>['pcbscrews','blank','loom'].includes(k)),id);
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
    if(view==='inside')assert.equal(state.socketWitness?.distance,7.95);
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
  const result={revision:'D2.8',edition:geometry.edition,assembly_sha256:geometry.assembly_sha256,
    reference_sha256:geometry.reference_sha256,base_sha256:geometry.base_sha256,posters};
  await writeFile(join(output,'posters.json'),JSON.stringify(result,null,2)+'\n');
  console.log('D2.8 M2.5: 20 checked atlas frames bound to assembly '+result.assembly_sha256);
}finally{await browser.close();}
