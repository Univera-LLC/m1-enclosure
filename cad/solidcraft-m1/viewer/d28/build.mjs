import {build} from 'esbuild';
import {readFile,mkdir,mkdtemp,writeFile} from 'node:fs/promises';
import {join,resolve,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {tmpdir} from 'node:os';
import {parseArgs} from 'node:util';
import assert from 'node:assert/strict';
import {keys,launch} from './browser-lib.mjs';

const here=dirname(fileURLToPath(import.meta.url));
const {values:a}=parseArgs({options:{packed:{type:'string'},'cad-dir':{type:'string'},output:{type:'string'}}});
if(!a.packed||!a.output)throw Error('Usage: node build.mjs --packed NEW_PACKED_DIR --output NEW_SITE_DIR');
const packed=resolve(a.packed),out=resolve(a.output);
const [model,evidence,template,css,license,js]=await Promise.all([
  readFile(join(packed,'assembly.glb')),readFile(join(packed,'geometry-check.json'),'utf8').then(JSON.parse),
  readFile(join(here,'page.html'),'utf8'),readFile(join(here,'style.css'),'utf8'),readFile(join(here,'../node_modules/three/LICENSE'),'utf8'),
  build({entryPoints:[join(here,'scene.js')],bundle:true,write:false,format:'iife',target:['es2021'],minify:true,legalComments:'inline'})
]);
assert.equal(evidence.revision,'D2.8');assert.deepEqual(evidence.size_xyz_mm,[170,111.91,39]);
assert.equal(createHash('sha256').update(model).digest('hex'),evidence.model_sha256);
if(a['cad-dir'])assert.equal(createHash('sha256').update(await readFile(join(resolve(a['cad-dir']),'cad-validation.json'))).digest('hex'),evidence.cad_sha256);
const compressed=gzipSync(model,{level:9});compressed[9]=255;
const downloadFiles={
  'print/01-power-saddle.stl':'01 · Тримач PD і Mini‑560','print/02-flat-rear-panel.stl':'02 · Задня портова панель',
  'print/03-monolithic-base.stl':'03 · Дно з боковинами','print/04-vented-lid.stl':'04 · Кришка з вентиляцією',
  'print/06-board-datum-strip.stl':'06 · Зразок опор плати','print/07-side-guide-sample.stl':'07 · Зразок напрямної',
  'print/08-lid-stop-sample.stl':'08 · Зразок упора кришки','d28-printable.step':'STEP · Друковані деталі',
  'd28-assembly.step':'STEP · Збірка з модулями','d28-workbench.sc':'SolidCraft · Редагована збірка'};
const downloads=Object.entries(downloadFiles).map(([path,label])=>`<a data-download download href="downloads/d2.8/${path}">${label}</a>`).join('')
  +'<a data-download download href="reference/d2.8/mac-board-reference.glb">GLB · Референс плати D2.8 без джгута (не для друку)</a>';
assert.equal(evidence.connector_to_wall_mm.distance,7.95);
const common={CSS:css,MODEL:compressed.toString('base64'),EVIDENCE:JSON.stringify({revision:evidence.revision,model_sha256:evidence.model_sha256,cad_sha256:evidence.cad_sha256,native_features:Object.keys(evidence.native).length,meshes:evidence.meshes,table_z_mm:evidence.table_z_mm,size_xyz_mm:evidence.size_xyz_mm,connector_to_wall_mm:evidence.connector_to_wall_mm}),DOWNLOADS:downloads,BUNDLE:js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')};
function assemble(posters){const map={...common,FIRST_POSTER:posters.assembled||'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7',POSTERS:JSON.stringify(posters)};return template.replace(/__([A-Z_]+)__/g,(_,k)=>{assert(Object.hasOwn(map,k),k);return map[k];}).replace('</head>',()=>'<!-- Three.js MIT license\n'+license+'\n-->\n</head>').replaceAll('\r\n','\n');}
// Render fallback images from the packed D2.8 assembly in the identical renderer,
// not from an older exhibition model. Only the final HTML is a release artifact.
const tmp=await mkdtemp(join(tmpdir(),'d28-renders-')),draft=join(tmp,'index.html');
await writeFile(draft,assemble({}));const posters={};const browser=await launch();
try {
  const page=await browser.newPage({viewport:{width:1450,height:900},deviceScaleFactor:1});
  await page.goto(pathToFileURL(draft).href);await page.waitForFunction(()=>window.d28Review,{},{timeout:90000});
  for(const key of keys){await page.locator('.views [data-view="'+key+'"]').click();posters[key]=await page.evaluate(()=>window.d28Review.render());
    assert(posters[key].startsWith('data:image/webp;base64,')&&posters[key].length>5000,key);}
  assert.equal(new Set(Object.values(posters)).size,keys.length);
}finally{await browser.close();}
const final=assemble(posters);assert(!/(?:[A-Za-z]:[\\/]Users[\\/]|file:\/\/\/)/i.test(final));
await mkdir(dirname(out),{recursive:true});await mkdir(out);await writeFile(join(out,'index.html'),final);
console.log('D2.8 assembly '+evidence.model_sha256+' · '+Buffer.byteLength(final)+' bytes · four rendered views · '+join(out,'index.html'));
