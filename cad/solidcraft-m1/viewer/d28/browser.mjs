import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdtemp,mkdir,writeFile,stat} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {gunzipSync} from 'node:zlib';
import {keys,launch} from './browser-lib.mjs';

const {positionals,values}=parseArgs({allowPositionals:true,options:{output:{type:'string'}}});
if(positionals.length!==1)throw Error('Usage: node browser.mjs SITE_URL_OR_PATH [--output RECEIPT_DIR]');
const arg=positionals[0],external=/^https?:\/\//i.test(arg);
let url;
if(external)url=new URL(arg);else {let p=resolve(arg);if((await stat(p)).isDirectory())p=join(p,'index.html');url=pathToFileURL(p);}
const out=values.output?resolve(values.output):await mkdtemp(join(tmpdir(),'d28-viewer-qa-'));
if(values.output)await mkdir(out,{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex');
const browser=await launch(),receipt={revision:'D2.8',views:{},downloads:{},source:external?'http':'file'};
try {
  const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url.href);await page.waitForFunction(()=>window.d28Review,null,{timeout:90000});
  const info=await page.locator('#evidence').textContent().then(JSON.parse);
  assert.deepEqual(info.size_xyz_mm,[170,111.91,39]);assert(info.native_features>=20);assert(info.meshes>info.native_features);
  const model=gunzipSync(Buffer.from(await page.locator('#model-bytes').textContent(),'base64'));
  assert.equal(hash(model),info.model_sha256);receipt.model_sha256=info.model_sha256;
  const tree=JSON.parse(model.subarray(20,20+model.readUInt32LE(12)).toString());
  assert(!tree.nodes.some(n=>/__blank__|__loom__|BLANK_FIXING/.test(n.name)));
  const files=new Set();
  for(const key of keys){
    await page.locator('.views [data-view="'+key+'"]').click();
    const active=await page.locator('#stage').getAttribute('data-view');assert.equal(active,key);
    const {visible,pose,img}=await page.evaluate(()=>({visible:d28Review.visible(),pose:d28Review.pose(),img:d28Review.render()}));
    const lid=visible.some(x=>x.includes('__lid__')),screws=visible.some(x=>x.includes('__lidscrews__'));
    assert.equal(lid,key!=='open');assert.equal(screws,key!=='open');
    assert(visible.some(x=>x.includes('__sink__'))&&visible.some(x=>x.includes('__panel__'))&&visible.some(x=>x.includes('__feet__')));
    assert((await page.locator('.views [data-view="'+key+'"]').getAttribute('aria-current'))==='true');
    assert(img.length>6000);const digest=hash(Buffer.from(img.split(',')[1],'base64'));files.add(digest);
    receipt.views[key]={visible:visible.length,pose,render_sha256:digest};
  }
  assert.equal(files.size,4);await page.locator('.views [data-view="open"]').click();
  const original=await page.evaluate(()=>d28Review.pose());
  await page.locator('#near').click();assert((await page.evaluate(()=>d28Review.pose()))[3]>original[3]);
  await page.locator('#reset').click();assert.deepEqual(await page.evaluate(()=>d28Review.pose()),original);
  await page.locator('#stage').press('ArrowRight');assert.notDeepEqual(await page.evaluate(()=>d28Review.pose()),original);
  const canvas=await page.locator('#surface canvas').boundingBox();
  await page.mouse.move(canvas.x+canvas.width*.4,canvas.y+canvas.height*.45);await page.mouse.down();await page.mouse.move(canvas.x+canvas.width*.57,canvas.y+canvas.height*.55,{steps:7});await page.mouse.up();
  const orbit=await page.evaluate(()=>d28Review.pose());assert.notDeepEqual(orbit,original);
  if(external){
    const base=url.href.replace(/[?#].*$/,'');
    const hrefs=await page.locator('a[data-download]').evaluateAll(all=>all.map(a=>a.getAttribute('href')));
    assert.equal(hrefs.length,new Set(hrefs).size);assert.equal(hrefs.filter(v=>v.endsWith('.stl')).length,7);assert(hrefs.includes('reference/d2.8/mac-board-reference.glb'));
    const checked=await Promise.all(hrefs.map(async href=>{
      const response=await page.request.get(new URL(href,base).href);assert.equal(response.status(),200,href);
      const body=await response.body();assert(body.length>40,href);assert(!/^\s*<!doctype html/i.test(body.subarray(0,100).toString()),href);
      return [href,hash(body)];
    }));receipt.downloads=Object.fromEntries(checked);
    const cad=await page.request.get(new URL('downloads/d2.8/cad-validation.json',base).href);
    const cadBytes=await cad.body();assert.equal(cad.status(),200);assert.equal(hash(cadBytes),info.cad_sha256);
    assert.equal(receipt.downloads['reference/d2.8/mac-board-reference.glb'],JSON.parse(cadBytes).owner_board_sha256);
  }
  await page.locator('.views [data-view="assembled"]').click();await page.screenshot({path:join(out,'assembled.png'),fullPage:true});
  await page.setViewportSize({width:360,height:790});await page.locator('.views [data-view="open"]').click();
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:join(out,'mobile.png'),fullPage:true});
  const fallback=new URL(url);fallback.searchParams.set('render','static');fallback.searchParams.set('view','bottom');await page.goto(fallback.href);
  await page.waitForFunction(()=>document.querySelector('#stage').dataset.render==='static');
  const imgs=new Set();for(const key of keys){await page.locator('.views [data-view="'+key+'"]').click();await page.locator('#poster').evaluate(img=>img.decode());assert(await page.locator('#poster').isVisible());imgs.add(await page.locator('#poster').getAttribute('src'));}
  assert.equal(imgs.size,4);assert.deepEqual(errors,[]);
  Object.assign(receipt,{orbit_zoom_reset:true,mobile_width:360,static_cad_renders:4,errors});
  await writeFile(join(out,'browser.json'),JSON.stringify(receipt,null,2)+'\n');console.log('Verified D2.8: 4 camera presets, orbit + zoom, mobile, 4 no-WebGL renders, '+Object.keys(receipt.downloads).length+' downloads; '+out);
}finally{await browser.close();}
