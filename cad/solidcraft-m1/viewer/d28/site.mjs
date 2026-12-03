// Exercise or serve the same verified directory layout used on GitHub Pages.
import {execFile} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
import {launch} from './browser-lib.mjs';
import {checkAtlas} from './atlas-browser.mjs';
import {startPreview} from '../d26/preview.mjs';

const run=promisify(execFile), [mode,external]=process.argv.slice(2);
if(!['check','preview'].includes(mode) || (external && (mode!=='check'||!/^https?:\/\//.test(external))))throw Error('Usage: node site.mjs preview | check [Pages URL]');
const local=external?null:await startPreview(mode==='preview'?8000:0),url=external||local.url;
if(mode==='preview'){
  console.log('D2.8 · '+url+' (Ctrl+C to stop)');
}else{
  try{
    const browser=await launch();
    try{await checkAtlas(browser,url);}finally{await browser.close();}
    const res=await run(process.execPath,[fileURLToPath(new URL('../d26/browser.mjs',import.meta.url)),new URL('d2.7/',url).href]);
    process.stdout.write(res.stdout);
  }finally{if(local)await new Promise(resolve=>local.server.close(resolve));}
}
