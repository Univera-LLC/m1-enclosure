import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {chromium} from 'playwright';

export const keys=['assembled','open','bottom','rear'];
export function launch(){
  const edge=['PROGRAMFILES(X86)','PROGRAMFILES','LOCALAPPDATA'].map(k=>process.env[k]).filter(Boolean)
    .map(p=>join(p,'Microsoft','Edge','Application','msedge.exe')).find(existsSync);
  return chromium.launch({...(edge?{executablePath:edge}:{}),args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox']});
}
