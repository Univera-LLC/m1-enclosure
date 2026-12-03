// Render the atlas itself. The same frames serve as the offline/static gallery.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
import {launch} from '../browser-lib.mjs';
import {portViews,viewKeys} from '../atlas-runtime/catalog.js';

const [site,out]=process.argv.slice(2);
assert(site&&out,'Usage: node capture.mjs DRAFT_SITE OUTPUT_DIRECTORY');
const geom=JSON.parse(await readFile(new URL('./geometry.json',import.meta.url)));
const posterDir=join(out,'posters'), url=pathToFileURL(resolve(site,'index.html')).href;
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const browser=await launch(), posters={}, errors=[];
try {
  const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
  page.on('pageerror',err=>errors.push(err.message));
  const ready=()=>page.waitForFunction(()=>document.documentElement.dataset.render==='3d');
  const state=()=>page.evaluate(()=>window.m1Atlas.inspect());
  const settled=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const navigate=async target=>{await page.goto(target,{waitUntil:'domcontentloaded'});await ready();await settled();};
  await navigate(url);
  for(const [id,key] of [['model-bytes','assembly_sha256'],['atlas-reference-bytes','reference_sha256']]){
    const raw=gunzipSync(Buffer.from(await page.locator('#'+id).textContent(),'base64'));
    assert.equal(hash(raw),geom[key],id+' differs from its geometry report');
  }
  assert.equal((await state()).revision,'D2.8');
  await mkdir(posterDir,{recursive:true});
  async function capture(name){
    await settled();
    const now=await state();assert(now.visible.length>0&&now.labels,'Expected populated scene and enabled geometric annotations: '+name);
    assert(!now.visible.includes('blank')&&!now.visible.includes('loom'),name);
    const style=await page.addStyleTag({content:'#pins,#leaders,.stage-head,.stage-foot,#poster{visibility:hidden!important}#stage:focus{outline:none!important;box-shadow:none!important}'});
    try {
      const png=await page.locator('#stage').screenshot({animations:'disabled'});
      const data=await page.evaluate(async b64=>{
        const bitmap=await createImageBitmap(await (await fetch('data:image/png;base64,'+b64)).blob());
        const c=document.createElement('canvas');c.width=bitmap.width;c.height=bitmap.height;
        c.getContext('2d').drawImage(bitmap,0,0);bitmap.close();return c.toDataURL('image/webp',.87).split(',')[1];
      },png.toString('base64'));
      const frame=Buffer.from(data,'base64');assert(frame.length>2000&&frame.toString('ascii',8,12)==='WEBP',name);
      posters[name]=hash(frame);await writeFile(join(posterDir,name+'.webp'),frame);
    } finally {await style.evaluate(e=>e.remove());}
  }
  for(const view of viewKeys){
    await page.locator('#tabs [data-view="'+view+'"]').click();
    await settled();
    const now=await state();assert.equal(now.view,view);
    if(view==='inside')assert.equal(now.socketWitness?.distance,7.95,'The open D2.8 frame needs the connector witness');
    await capture(view);
    if(view==='board'){
      await page.locator('#side-back').click();assert.equal((await state()).side,'back');await capture('board-back');
      await page.locator('#side-top').click();
    }
    if(view==='rear'){
      for(const kind of Object.keys(portViews).filter(k=>k!=='all')){
        await page.locator('#port-tools [data-port="'+kind+'"]').click();
        assert.equal((await state()).port,kind);await capture('rear-'+kind);
      }
      await page.locator('#port-tools [data-port="all"]').click();
      for(const [spread,name] of [[36,'rear-lid'],[71,'rear-feed'],[74,'rear-clear'],[100,'rear-open']]){
        await page.locator('#spread').fill(String(spread));assert.equal((await state()).spread,spread);await capture(name);
      }
      await navigate(url+'?view=rear&part=panel&solo=1&side=back');
      assert.deepEqual((await state()).visible,['panel']);await capture('panel-back');
    }
  }
  assert.equal(Object.keys(posters).length,20);
  assert.equal(new Set(Object.values(posters)).size,20,'Every frame must be distinct.');
  assert.deepEqual(errors,[]);
  const record={revision:'D2.8',assembly_sha256:geom.assembly_sha256,reference_sha256:geom.reference_sha256,posters};
  await writeFile(join(out,'posters.json'),JSON.stringify(record,null,2)+'\n');
  console.log('20 unique D2.8 atlas frames:',resolve(out));
} finally {await browser.close();}
