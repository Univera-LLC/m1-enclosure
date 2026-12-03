import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {chromium} from 'playwright';
import {isHardwareRenderer} from './hardware-renderer.mjs';

export const keys=['assembled','open','bottom','rear'];
// A physical adapter can be installed while ANGLE is actually using a CPU driver.
// Check the active renderer; intentionally reject unrecognised renderers instead of guessing.
export function hardwareRenderer(gpu){
  const attributes=gpu?.auxAttributes, renderer=attributes?.glRenderer, features=gpu?.featureStatus;
  // Newer Chromium exposes one shared "webgl" status; older versions may also report webgl2.
  const enabled=status=>status==='enabled'||status==='enabled_readback';
  if(!enabled(features?.webgl)||(features.webgl2!==undefined&&!enabled(features.webgl2))||
      !isHardwareRenderer(renderer,attributes?.glVendor,attributes?.glImplementationParts,attributes?.displayType)||
      String(attributes?.softwareRendering)==='true'){
    throw Error('3D requires a verified hardware GPU. Active renderer: '+(renderer||'unknown')+
      '; WebGL: '+(features?.webgl||'unknown')+'. No scene was opened.');
  }
  return renderer;
}

export async function launch(driver=chromium){
  const edge=['PROGRAMFILES(X86)','PROGRAMFILES','LOCALAPPDATA'].map(k=>process.env[k]).filter(Boolean)
    .map(p=>join(p,'Microsoft','Edge','Application','msedge.exe')).find(existsSync);
  // Use full Chromium in headless mode, not Chromium's separate headless-shell build.
  const browser=await driver.launch({channel:edge?'msedge':'chromium',...(edge?{executablePath:edge}:{}),
    ignoreDefaultArgs:['--enable-unsafe-swiftshader'],
    args:['--enable-gpu','--disable-software-rasterizer','--disable-software-compositing-fallback']});
  try{
    const session=await browser.newBrowserCDPSession();
    try{hardwareRenderer((await session.send('SystemInfo.getInfo')).gpu);}
    finally{await session.detach();}
    return browser;
  }catch(error){
    await browser.close();
    throw error;
  }
}
