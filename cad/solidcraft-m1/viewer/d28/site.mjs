// Exercise or serve the same verified directory layout used on GitHub Pages.
import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
import {launch} from './browser-lib.mjs';
import {startPreview} from '../d26/preview.mjs';

const run=promisify(execFile), [mode,external]=process.argv.slice(2);
if(!['check','preview'].includes(mode) || (external && (mode!=='check'||!/^https?:\/\//.test(external))))throw Error('Usage: node site.mjs preview | check [Pages URL]');
const local=external?null:await startPreview(mode==='preview'?8000:0),url=external||local.url;
if(mode==='preview'){
  console.log('D2.8 · '+url+' (Ctrl+C to stop)');
}else{
  try{
    for(const [script,route] of [['./browser.mjs','./'],['../d26/browser.mjs','d2.7/']]){
      const res=await run(process.execPath,[fileURLToPath(new URL(script,import.meta.url)),new URL(route,url).href]);
      process.stdout.write(res.stdout);
    }
    const browser=await launch();
    try{
      const page=await browser.newPage();
      await page.goto(new URL('compare/',url).href);
      await page.locator('#compare-stage[data-render="3d"]').waitFor();
      const data=await page.evaluate(()=>({case:JSON.parse(document.querySelector('#compare-data').textContent).enclosure,scene:window.m1Comparison.inspect().objects}));
      assert.equal(data.case.name,'D2.8');
      assert.deepEqual(data.case.size,[170,111.91,39]);
      assert(data.scene[0].size.every((n,i)=>Math.abs(n-data.case.size[i])<.02));
      await page.goto(new URL('d2.8/?view=open#stage',url).href);
      assert.equal(new URL(page.url()).href,new URL('./?view=open#stage',url).href);
      console.log('D2.8 comparison: actual CAD bounds, model and revision alias verified.');
    }finally{await browser.close();}
  }finally{if(local)await new Promise(resolve=>local.server.close(resolve));}
}
