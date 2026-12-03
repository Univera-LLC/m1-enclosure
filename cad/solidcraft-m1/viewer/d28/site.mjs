// Exercise or serve the same verified directory layout used on GitHub Pages.
import {execFile} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {readFile,writeFile} from 'node:fs/promises';
import {promisify} from 'node:util';
import {launch,hardwareRenderer} from './browser-lib.mjs';
import {checkAtlas} from './atlas-browser.mjs';
import {manifest,startPreview} from '../d26/preview.mjs';

const run=promisify(execFile), [mode,external]=process.argv.slice(2);
if(!['check','preview'].includes(mode) || (external && (mode!=='check'||!/^https?:\/\//.test(external))))throw Error('Usage: node site.mjs preview | check [Pages URL]');
const local=external?null:await startPreview(mode==='preview'?8000:0),url=external||local.url;
if(mode==='preview'){
  console.log(manifest.revision+' · '+url+' (Ctrl+C to stop)');
}else{
  try{
    const browser=await launch();
    const checks=[];
    let renderer;
    try{
      const cdp=await browser.newBrowserCDPSession();
      try{renderer=hardwareRenderer((await cdp.send('SystemInfo.getInfo')).gpu);}finally{await cdp.detach();}
      checks.push(await checkAtlas(browser,url));
      if(manifest.revision==='D2.10'){
        const old=JSON.parse(await readFile(new URL('../../../../release/d2.9-manifest.json',import.meta.url),'utf8'));
        checks.push(await checkAtlas(browser,new URL('d2.9/',url).href,old));
      }
      if(['D2.9','D2.10'].includes(manifest.revision)){
        const old=JSON.parse(await readFile(new URL('../../../../release/d2.8-m25-atlas-manifest.json',import.meta.url),'utf8'));
        checks.push(await checkAtlas(browser,new URL('d2.8/',url).href,old));
      }
    }finally{await browser.close();}
    const res=await run(process.execPath,[fileURLToPath(new URL('../d26/browser.mjs',import.meta.url)),new URL('d2.7/',url).href]);
    process.stdout.write(res.stdout);
    if(process.env.ENCLOSURE_GPU_RESULT)await writeFile(process.env.ENCLOSURE_GPU_RESULT,
      JSON.stringify({renderer,checks,d27_archive:'passed'})+'\n');
  }finally{if(local)await new Promise(resolve=>local.server.close(resolve));}
}
