import {launch,hardwareRenderer} from '../viewer/d28/browser-lib.mjs';
import {pathToFileURL} from 'node:url';
import {join,resolve} from 'node:path';
import {writeFile,mkdir} from 'node:fs/promises';
import assert from 'node:assert/strict';
const root=resolve(process.argv[2],'print'), dest=resolve(process.argv[3]);
await mkdir(dest,{recursive:false});
const browser=await launch();
try{
  const gpu=hardwareRenderer((await (await browser.newBrowserCDPSession()).send('SystemInfo.getInfo')).gpu);
  console.log(gpu);
  const page=await browser.newPage({viewport:{width:1560,height:1050},deviceScaleFactor:1});
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error'){console.log(m.text());errors.push(m.text());}});
  await page.goto(pathToFileURL(join(root,'Air.html')).href);
  await page.waitForSelector('html[data-gpu="ready"]',{timeout:15000});
  async function click(id,n){
    const b=page.locator('#'+id+' button').nth(n);await b.click();
    assert.equal(await b.getAttribute('aria-pressed'),'true');
  }
  async function snap(name){
    await page.locator('#stage').screenshot({path:join(dest,name+'.png')});
  }
  await snap('Air');
  await page.screenshot({path:join(dest,'review.png'),fullPage:true});
  await click('revs',0);await snap('D215');await click('revs',1);
  for(const [i,name] of ['front','top','rear','open'].entries()){
    await click('views',i+1);await snap(name);
  }
  await click('views',0);await click('colors',1);await snap('graphite');
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:join(dest,'mobile.png'),fullPage:true});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  await writeFile(join(dest,'gpu.json'),JSON.stringify({gpu,views:5,variants:2,finishes:2,mobile:true,errors},null,2));
}finally{await browser.close();}
