// Build a standalone atlas from the immutable D2.8 publication and its review evidence.
// Run from any directory. --draft is used only to capture fallback photographs of the 3D scene.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {gunzipSync} from 'node:zlib';
import {gzipSync} from 'three/examples/jsm/libs/fflate.module.js';
import {build} from 'esbuild';
import {views, viewKeys, portViews} from '../atlas-runtime/catalog.js';
import {printFace, antennaStudy} from './illustrations.mjs';
import {trialPage} from './m25.mjs';
import {compactAtlasPlugin} from '../../d29/atlas-plugin.mjs';
import {compactStudy} from '../../d29/compact-study.mjs';
import {lowerAtlasPlugin,makeAtlasPlugin} from '../../d210/atlas-plugin.mjs';
import {lowerStudy} from '../../d210/lower-study.mjs';
import {pdStudy} from '../../d211/pd-study.mjs';
import {profileStudy} from '../../d212/profile-study.mjs';

const {values: args} = parseArgs({options:{output:{type:'string'},draft:{type:'boolean'},m25:{type:'boolean'},d29:{type:'boolean'},d210:{type:'boolean'},d211:{type:'boolean'},d212:{type:'boolean'},d213:{type:'boolean'},d215:{type:'boolean'},kit:{type:'string'},evidence:{type:'string'},posters:{type:'string'}}});
assert(args.output&&[args.m25,args.d29,args.d210,args.d211,args.d212,args.d213,args.d215].filter(Boolean).length<=1,'Choose one revision and a new --output directory.');
const here = dirname(fileURLToPath(import.meta.url)), viewer = resolve(here,'../..'), cad = dirname(viewer), root = resolve(cad,'../..');
const lips=Boolean(args.d215),channels=Boolean(args.d213||lips),profile=Boolean(args.d212||channels),aligned=Boolean(args.d211||profile),lower=Boolean(args.d210||aligned),compact=Boolean(args.d29||lower),trial=Boolean(args.m25);
const current=lips?'d215':channels?'d213':profile?'d212':aligned?'d211':lower?'d210':compact?'d29':'d28';
const out=resolve(args.output), evidenceDir=resolve(args.evidence||join(here,compact?'../../'+current+'/evidence':trial?'../m25-evidence':'../atlas-evidence'));
const json = async path => JSON.parse(await readFile(path,'utf8'));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const mm = n => new Intl.NumberFormat('uk-UA',{maximumFractionDigits:2}).format(n);
const L = n => new Intl.NumberFormat('uk-UA',{minimumFractionDigits:2,maximumFractionDigits:2}).format(n);
const escapeScript = s => s.replace(/<\/script/gi,'<\\/script');
const revision = lips?'D2.15':channels?'D2.13':profile?'D2.12':aligned?'D2.11':lower?'D2.10':compact?'D2.9':'D2.8', dir = 'downloads/'+revision.toLowerCase()+'/', kit=resolve(args.kit||join(cad,'prototype-'+current,profile?'candidate':'published'));
const receipt = await json(join(root,'release/d2.8-manifest.json'));
assert.equal(receipt.revision,'D2.8');
async function verifiedBytes(route) {
  const record = receipt.files[route];
  assert(record,'Missing D2.8 release route '+route);
  const bytes = await readFile(join(root,record.source));
  assert.equal(bytes.length,record.bytes,route); assert.equal(sha(bytes),record.sha256,route);
  return bytes;
}
const original = (await verifiedBytes('index.html')).toString('utf8');
const originalModel = original.match(/<script id="model-bytes" type="application\/octet-stream">([A-Za-z0-9+/=]+)<\/script>/)?.[1];
assert(originalModel,'Missing frozen D2.8 assembly');
const releasedFile=name=>compact?readFile(join(kit,basename(name))):verifiedBytes(dir+name);
const geometry=await json(join(evidenceDir,'geometry.json'));
const plugin=aligned?makeAtlasPlugin(current+'-atlas',new URL('../../'+current+'/catalog.js',import.meta.url)):lower?lowerAtlasPlugin:compactAtlasPlugin;
const post=geometry.trial_fit?.power_side_installation;
const powerReview=aligned?{anchors:geometry.service.power_label_anchors,post:
  {seated_PD_to_post_mm:post.seated_PD_to_post_mm,min_post_to_loaded_carrier_mm:post.min_post_to_loaded_carrier_mm}}:null;
const [originalPrimary,studies,refs,fit,service,stls,slices,panel,outline,oldDiagram,oldComparison,oldContent,rawTemplate,css,license,bundle] = await Promise.all([
  verifiedBytes('downloads/d2.8/geometry-check.json').then(JSON.parse),geometry,readFile(join(trial?join(here,'../atlas-evidence'):evidenceDir,'references.glb')),
  ...['fit-validation.json',compact?'cad-validation.json':'service-checks.json','print/stl-checks.json','print/slice-checks.json'].map(p=>releasedFile(p).then(JSON.parse)),
  releasedFile('print/02-flat-rear-panel.stl'), readFile(join(cad,'prototype-d2/photo-study/antenna_shapes.svg'),'utf8'),
  readFile(join(cad,'prototype-d26/review/d26-connector-section.svg')),readFile(join(cad,'prototype-d26/review/d25-vs-d26-usb-audio-comparison.svg')),
  json(join(viewer,'content.json')),readFile(join(here,'page.html'),'utf8'),
  Promise.all(['d1/style.css','d26/style.css','d28/atlas-page/style.css'].map(p=>readFile(join(viewer,p),'utf8'))).then(p=>p.join('\n')),
  readFile(join(viewer,'node_modules/three/LICENSE'),'utf8'),
  build({entryPoints:[join(here,'../atlas-runtime',trial?'m25-entry.js':'app.js')],plugins:compact?[plugin]:[],define:{__COMPACT_POWER__:String(compact),__FDM_REVISION__:JSON.stringify(revision),...(aligned?{__PD_REVIEW__:JSON.stringify(powerReview)}:{})},bundle:true,write:false,format:'iife',target:['es2021'],minify:true,legalComments:'inline'}),
]);
const template=rawTemplate.replace(/<!--lips-->([\s\S]*?)<!--prior-lips-->([\s\S]*?)<!--end-lips-->/g,(_,a,b)=>lips?a:b)
  .replace(/<!--channels-->([\s\S]*?)<!--old-profile-->([\s\S]*?)<!--end-channels-->/g,(_,a,b)=>channels?a:b)
  .replace(/<!--low-profile-->([\s\S]*?)<!--earlier-->([\s\S]*?)<!--end-profile-->/g,(_,a,b)=>profile?a:b)
  .replace(/<!--aligned-->([\s\S]*?)<!--last-lower-->([\s\S]*?)<!--end-aligned-->/g,(_,a,b)=>aligned?a:b)
  .replace(/<!--lower-->([\s\S]*?)<!--prior-->([\s\S]*?)<!--end-lower-->/g,(_,a,b)=>lower?a:b)
  .replace(/<!--compact-only-->([\s\S]*?)<!--historical-->([\s\S]*?)<!--end-compact-->/g,(_,c,h)=>compact?c:h)
  .replace(/(?:<!--compact-->([\s\S]*?))?<!--trial-->([\s\S]*?)(?:<!--baseline-->([\s\S]*?))?<!--end-trial-->/g,(_,c,t,b)=>compact?(c??b??''):trial?t:(b||''));
assert(!/<!--(?:compact|compact-only|historical|end-compact|trial|baseline|end-trial)-->/.test(template));
const originalGlb = gunzipSync(Buffer.from(originalModel,'base64'));
assert.equal(sha(originalGlb),originalPrimary.model_sha256);
const packGLB=bytes=>{const packed=Buffer.from(gzipSync(bytes,{level:9,mtime:0}));packed[9]=255;return packed.toString('base64');};
let primary=originalPrimary,model=originalModel;
if(trial||compact){
  const bytes=await readFile(join(evidenceDir,'assembly.glb'));
  assert.equal(sha(bytes),studies.assembly_sha256);
  const doc=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));
  if(trial){assert.equal(doc.meshes.length,96);assert.equal(studies.edition,'M2.5');}
  if(compact) assert(!doc.nodes.some(n=>n.name?.includes('__feet__')));
  assert(!doc.nodes.some(n=>n.name?.includes('__pcbscrews__')));
  primary={revision,edition:studies.edition,units:studies.units,size_xyz_mm:studies.size_xyz_mm,table_z_mm:studies.table_z_mm,
    meshes:doc.meshes.length,model_sha256:studies.assembly_sha256,baseline_model_sha256:originalPrimary.model_sha256,
    connector_to_wall_mm:studies.connector_to_wall_mm,mount_trial:studies.mount_trial};
  model=packGLB(bytes);
}
const dimensions=profile?fit.bare_size_mm:compact?fit.bare_shell_size_xyz_mm:fit.assembled_size_xyz_mm;
assert.deepEqual(dimensions,compact?[167,109.91,profile?32.9:lower?33.9:35.4]:[170,111.91,39]); assert.equal(primary.connector_to_wall_mm.distance,compact?5.95:7.95);
assert.equal(studies.revision,revision); assert.equal(studies.assembly_sha256,primary.model_sha256); assert.equal(studies.reference_sha256,sha(refs));
for (const [key,file] of [['cad','cad-validation.json'],['fit','fit-validation.json'],...(compact?[]:[['service','service-checks.json']])])
  assert.equal(studies.sources[key+'_report_sha256'],compact?sha(await releasedFile(file)):receipt.files[dir+file].sha256,file);
const portData=studies.port_fit, motion=studies.service;
assert.equal(portData.ports.length,8); assert.deepEqual(motion.board_install_xyz_mm,profile?fit.assembly_motions['Mac insertion'].steps_xyz_mm:compact?fit.continuous_motion['Mac installation with rear panel seated'].steps_xyz_mm:fit.board_install_xyz_offsets_mm);
assert.equal(refs.toString('ascii',0,4),'glTF'); assert.equal(refs.readUInt32LE(8),refs.length);
// Lock the encoder as well as the input: native zlib can produce different
// valid DEFLATE bytes between Node distributions. mtime=0 removes wall time.
const refsPacked = packGLB(refs);

const poster = {}, families = Object.entries(portViews).filter(([k])=>k!=='all');
const keys = [...viewKeys,'board-back','panel-back','rear-lid','rear-feed','rear-clear','rear-open',...families.map(([k])=>'rear-'+k)];
assert.deepEqual([viewKeys.length,keys.length],[8,20]); assert(new Set(keys).size===keys.length);
const posterDir=resolve(args.posters || join(evidenceDir,'posters'));
const frameReceipt = args.draft ? null : await json(join(dirname(posterDir),'posters.json'));
if (frameReceipt) {
  assert.equal(frameReceipt.revision,revision); assert.equal(frameReceipt.assembly_sha256,primary.model_sha256);
  assert.equal(frameReceipt.reference_sha256,studies.reference_sha256); assert.deepEqual(Object.keys(frameReceipt.posters).sort(),[...keys].sort());
  if(lower){assert.equal(frameReceipt.geometry_sha256,sha(await readFile(join(evidenceDir,'geometry.json'))));assert.equal(frameReceipt.base_sha256,studies.base_sha256);}
}
for (const key of keys) {
  if (args.draft) {
    poster[key]='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 2 1%22%3E%3C/svg%3E';
  } else {
    const data=await readFile(join(posterDir,key+'.webp'));
    assert(data.length>1000 && data.toString('ascii',0,4)==='RIFF' && data.toString('ascii',8,12)==='WEBP',key);
    assert.equal(sha(data),frameReceipt.posters[key],key);
    poster[key]='data:image/webp;base64,'+data.toString('base64');
  }
}
if (!args.draft) assert.equal(new Set(Object.values(poster)).size,keys.length,'duplicate posters');
const tabs=viewKeys.map((key,i)=>'<a href="?view='+key+'#stage" data-view="'+key+'"'+(i?'':' aria-current="page"')+'><svg aria-hidden="true"><use href="#i-'+views[key].icon+'"/></svg>'+views[key].tab+'</a>').join('');
const gallery=[
  ['overview','overview','Корпус у зборі','Порти, кришка й боковина'],
  ['inside','inside','Що під кришкою','Плата Mac, радіатор і гніздо біля стінки'],
  ['bottom','bottom','Нижня поверхня',compact?'Повітрозабір без накладних ніжок':'Чотири ніжки по 3 мм і повітрозабір'],
  ['base','base',profile?'Чотири опори плати':trial||compact?'Пробне дно M2,5':'Порожнє шасі',profile?'Дві посадки M2,5 і дві опори без різьби':trial||compact?'Дві стійки Ø7 мм з боку внутрішнього живлення':'Опори плати та суцільна ділянка замість кнопки'],
  ['board-back','board&amp;side=back','Плата зі звороту','Кріплення й контур плати без корпуса'],
  ['panel-back','rear&amp;part=panel&amp;solo=1&amp;side=back','Кишені портів','Внутрішня поверхня задньої панелі'],
  ...(compact?[['power','power&amp;mounts=1&amp;spread=40','Тримач USB-C','Плати в посадці біля стійки кришки']]:[]),
].map(([key,query,title,caption])=>'<a data-review-frame="'+key+'" href="?view='+query+'#stage"><img loading="lazy" src="'+poster[key]+'" alt=""><strong>'+title+' ↗</strong><small>'+caption+'</small></a>').join('');
const buttons=Object.entries(portViews).map(([k,v])=>'<button type="button" data-port="'+k+'" aria-pressed="'+(k==='all')+'">'+v.label+'</button>').join('');
const familyFrames=families.map(([k,v])=>'<figure><a href="?view=rear&amp;port='+k+'#stage"><img loading="lazy" src="'+poster['rear-'+k]+'" alt="'+v.label+' за вікном зібраного корпуса. Оглянути в 3D."></a><figcaption>'+v.label+'</figcaption></figure>').join('');
const steps=[
  ['rear-open',100,'Заведіть панель','У порожньому шасі сумістіть її краї з двома вертикальними пазами.'],
  ['rear-clear',74,'Опустіть на полицю','Притримуйте верх панелі біля упорів, доки кришку знято.'],
  ['rear-feed',71,'Підведіть плату','Опустіть плату, подайте гнізда до вікон і посадіть монтажні кільця.'],
  ['rear',0,'Закріпіть і закрийте','Закріпіть плату, заведіть тримач із PD та Mini‑560, поверніть кришку.'],
].map(([key,v,title,caption])=>'<li><div class="step-frame"><a href="?view=rear&amp;spread='+v+'#stage"><img loading="lazy" src="'+poster[key]+'" alt="'+title+': відкрити цей стан D2.8 у 3D"></a></div><h3>'+title+'</h3><p>'+caption+'</p></li>').join('');
const pathFacts=points=>points.map(p=>'('+p.map(mm).join('; ')+')').join(' → ');
const offsets='<p><b>Плата Mac.</b> Зсуви від кінцевої посадки (X; Y; Z), мм: '+pathFacts(motion.board_install_xyz_mm)+'. Перед затягуванням виставте плату по портах. Ці положення перевірено в CAD для D2.8.</p><p><b>PD і Mini‑560.</b> Заведіть завантажений тримач з відкритою кришкою, посадіть на обидва штифти. Під час зняття спочатку звільніть гнізда, потім виймайте панель із пазів. <a href="'+dir+'FIT-FIRST.md">Порядок фізичної примірки</a></p>';
const ports={A1:'USB‑A 1',A2:'USB‑A 2',HDMI:'HDMI',TB1:'TB / USB‑C 1',TB2:'TB / USB‑C 2',audio:'Аудіо',RJ:'Ethernet',PD:'PD IN'};
const rows=portData.ports.map(p=>{
  const w=compact?{mask_witness_thickness_mm:studies.rear_panel.wall_sections[p.id].thickness_mm}:fit.port_witnesses[p.id];
  assert(w && Object.hasOwn(ports,p.id)); assert.equal(w.mask_witness_thickness_mm,p.skin_mm,p.id);
  assert(p.axial_clearance_mm>0 && Math.abs(p.skin_mm+p.axial_clearance_mm-p.recess_mm)<0.008,p.id);
  const opening=p.id==='audio'?'Ø '+L(p.opening_xz_mm[0]):p.opening_xz_mm.map(L).join(' × ');
  return '<tr data-port="'+p.id+'"><th scope="row">'+ports[p.id]+'</th><td>'+opening+'</td><td>'+L(w.mask_witness_thickness_mm)+'</td><td>'+L(p.axial_clearance_mm)+'</td><td>'+L(p.recess_mm)+'</td></tr>';
}).join('');
const table='<table class="fit-table"><caption>Задня панель та референс гнізд · номінальні розміри, мм</caption><thead><tr><th scope="col">Гніздо</th><th scope="col">Вікно: Ш × В</th><th scope="col">Тонка стінка</th><th scope="col">До кромки після стінки</th><th scope="col">Заглиблення від лиця</th></tr></thead><tbody>'+rows+'</tbody></table><p class="fit-caption">Товщину маски на восьми ділянках перевірено в панелі D2.8. Обриси й положення гнізд спираються на референс попередніх ревізій; розміри є номінальними. Для аудіо заглиблення подано до прямокутної рамки. <a href="reference/d2.8/atlas/geometry.json">Геометричні перевірки атласу D2.8</a>.</p>';
const panelName='02-flat-rear-panel.stl', record=stls.parts[panelName], slice=slices.parts[panelName];
assert.equal(slice.input_sha256,record.sha256); assert.equal(slice.bridge_regions,0);
const printNote='Панель має '+record.size_xyz_mm.map(mm).join(' × ')+' мм. У PrusaSlicer вийшло '+slice.layers+' шарів по '+mm(slices.panel_layer_height_mm)+' мм без підтримок і мостів; усі вісім центрів отворів вільні на кожному шарі.';
const names={
  kits:{'d2.8-first-fit.zip':'Перша примірка · 2 деталі та 3 зразки','d2.8-cold-fit-kit.zip':'Повний корпус · 4 деталі'},
  steps:{'d28-printable.step':'Чотири друковані деталі','d28-assembly.step':'Збірка з кріпленням і модулями'},
  native:{'d28-workbench.sc':'Редагована збірка SolidCraft'},
  stls:{'print/01-power-saddle.stl':'01 · Тримач PD і Mini‑560','print/02-flat-rear-panel.stl':'02 · Задня панель','print/03-monolithic-base.stl':'03 · Дно з боковинами','print/04-vented-lid.stl':'04 · Вентильована кришка','print/06-board-datum-strip.stl':'06 · Зразок опор плати','print/07-side-guide-sample.stl':'07 · Зразок бічної напрямної','print/08-lid-stop-sample.stl':'08 · Зразок упора кришки'},
};
async function link(url,label,id='',supplied){
  const data=supplied ?? (compact&&url.startsWith(dir)?await releasedFile(url):await verifiedBytes(url)), name=basename(url);
  if(compact&&url.startsWith(dir)){
    const expected=stls.parts[name]?.sha256??service.files_sha256[name];
    if(expected) assert.equal(sha(data),expected,name);
  }
  const weight=data.length>=1e6?mm(data.length/1e6)+' МБ':mm(data.length/1e3)+' КБ';
  return '<a class="file-link" data-download data-sha256="'+sha(data)+'"'+(id?' id="'+id+'"':'')+' href="'+url+'" download="'+name+'"><span>'+label+'</span><small>'+name.split('.').pop().toUpperCase()+' · '+weight+'</small><svg aria-hidden="true"><use href="#i-download"/></svg></a>';
}
if(compact){
  names.kits={'d29-compact-cold-fit.zip':'Комплект D2.9 · чотири деталі та два зразки M2,5'};
  names.steps={'d29-printable.step':'Чотири друковані деталі','d29-assembly.step':'Збірка з кріпленням і модулями'};
  names.native={'d29-workbench.sc':'Редагована збірка SolidCraft'};
  if(lower){
    names.kits=lips?{'d215-rear-lips.zip':'Повний корпус D2.15 · деталі 01–04'}:channels?{'d213-rear-channels.zip':'Повний корпус D2.13 · деталі 01–04'}:{[current+(profile?'-low-profile':aligned?'-pd':'-lower')+'-cold-fit.zip']:profile?'Повний корпус D2.12 · деталі 01–04':('Комплект '+revision+' · чотири деталі корпуса та два зразки M2,5')};
    names.steps={[current+'-printable.step']:'Чотири друковані деталі',[current+'-assembly.step']:'Збірка з кріпленням і модулями'};
    names.native={[current+'-workbench.sc']:'Редагована збірка SolidCraft'};
  }
  names.stls=Object.fromEntries(Object.keys(stls.parts).map(f=>[f,names.stls['print/'+f]]));
}
const links=Object.fromEntries(await Promise.all(Object.entries(names).map(async ([type,group])=>[type,(await Promise.all(Object.entries(group).map(([f,l])=>link(dir+f,l)))).join('\n')])));
const boardBytes=lower?await releasedFile('mac-board-reference.glb'):compact?await verifiedBytes('reference/d2.8/mac-board-reference.glb'):undefined;
if(lower)assert.equal(sha(boardBytes),studies.sources.board_sha256);
const board=await link('reference/'+revision.toLowerCase()+'/mac-board-reference.glb','Референс плати Mac '+revision+' без джгута','board-model-download',boardBytes);
const svgBox=data=>{const box=data.toString().match(/\bviewBox="0 0 ([\d.]+) ([\d.]+)"/);assert(box);return box.slice(1);};
const srcSVG=bytes=>'data:image/svg+xml;base64,'+bytes.toString('base64');
const mountPage=lower?{style:await readFile(join(here,'m25.css'),'utf8')}:trial||compact?await trialPage(here,cad,link,sha):null;
const compactInfo=profile?await profileStudy({kit,fit,studies,link,channels,lips}):lower?await lowerStudy({kit,fit,studies,link,alignedStudy:aligned?pdStudy:null}):compact?await compactStudy({kit,cad,fit,mountPage,link}):null;
const slots={
  REV:revision, CSS:css+(trial||compact?'\n'+mountPage.style:''), MODEL:model, REFERENCES:refsPacked, EVIDENCE:JSON.stringify(primary), PORT_DATA:JSON.stringify(portData), SERVICE_DATA:JSON.stringify(motion),
  POSTERS:JSON.stringify(poster), POSTER:poster.overview, GALLERY:gallery, TABS:tabs, BUNDLE:escapeScript(bundle.outputFiles[0].text), LEGACY_MODES:JSON.stringify(Object.keys(oldContent.modes)),
  DIMENSIONS:dimensions.map(mm).join(' <i>×</i> '), PANEL_TRAVEL:studies.rear_panel.mount.travel_mm, FIT_COUNT:mm(fit.comparisons), AIR_COUNT:mm(service.air_comparisons),
  FACADE_FRAMES:familyFrames, FACADE_POSTER:poster.rear, PANEL_BACK:poster['panel-back'], PORT_BUTTONS:buttons, ASSEMBLY_STEPS:steps, ASSEMBLY_OFFSETS:offsets, PORT_TABLE:trial?table.replace('reference/d2.8/atlas/','reference/d2.8/m25/'):table,
  WALL_NOTE:'Товщина пластини — '+mm(record.size_xyz_mm[2])+' мм. На дні кишень перед гніздами залишається від 0,4 до 0,9 мм пластику.',
  PRINT_NOTE:printNote, PRINT_FACE:printFace(panel,record), ANTENNA_STUDY:antennaStudy(outline),
  SECTION_WIDTH:svgBox(oldDiagram)[0], SECTION_HEIGHT:svgBox(oldDiagram)[1], PORT_SECTION:srcSVG(oldDiagram),
  COMP_WIDTH:svgBox(oldComparison)[0], COMP_HEIGHT:svgBox(oldComparison)[1], TB_COMPARISON:srcSVG(oldComparison),
  SOCIAL_IMAGE:trial?'d28-m25-overview.webp':'d28-overview.webp', DOWNLOAD_DIR:dir.slice(0,-1), CAD_FOLDER:'prototype-d28', KIT_NOTE:'У D2.8 чотири друковані деталі корпуса та три зразки. Ніжки 3 мм встановлюються окремо.',
  MOUNT_STUDY:mountPage?.sectionHtml||'', MOUNT_FILES:mountPage?.files||'',
  BOARD_DOWNLOAD:board, KITS:links.kits, STEPS:links.steps, NATIVE:links.native, STLS:links.stls,
};
if(compact)Object.assign(slots,{
  SOCIAL_IMAGE:current+'-overview.webp',CAD_FOLDER:'prototype-'+current,KIT_NOTE:'Клейкі ніжки підбирають окремо.',
  COMPACT_STUDY:compactInfo.section,MOUNT_STUDY:compactInfo.mount,STLS:links.stls+compactInfo.sampleLinks,
  ASSEMBLY_STEPS:steps.replaceAll('стан D2.8','стан '+revision),ASSEMBLY_OFFSETS:offsets.replace('для D2.8','для '+revision),
  PORT_TABLE:table.replaceAll('D2.8',revision).replace('reference/d2.8/atlas/','reference/'+revision.toLowerCase()+'/'),
});
const html=template.replace(/__([A-Z_]+)__/g,(_,key)=>{assert(Object.hasOwn(slots,key) && slots[key]!=null,key);return slots[key];})
  .replace('</head>',()=>'<!-- Three.js MIT license\n'+license+'\n-->\n</head>').replaceAll('\r\n','\n');
assert(!/(?:[a-z]:[\\/]Users[\\/]|file:\/\/\/)/i.test(html),'Local path in bundle');
await mkdir(dirname(out),{recursive:true}); await mkdir(out); await writeFile(join(out,'index.html'),html);
console.log((args.draft?'Draft':'Atlas')+' '+revision+' · '+Buffer.byteLength(html)+' bytes · SHA-256 '+sha(html)+' · '+join(out,'index.html'));
