import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import boardFinishes from '../../prototype-d2/photo-study/finishes.json';

const views = {
  assembled:['01','У зборі','Нижча кришка й коротша стінка утворюють корпус заввишки 39 мм разом із чотирма ніжками.','39','Висота разом із ніжками',[-.64,-1,.67]],
  open:['02','Без кришки','Позначка показує простір перед гніздом внутрішнього живлення. Після перепаювання дроти треба прокласти заново; фактичного джгута в моделі ще немає.','7,95','Від передніх щік гнізда до внутрішньої стінки',[-.12,-.52,1.35]],
  bottom:['03','Дно й ніжки','Чотири накладні ніжки піднімають дно над столом. Крізь поздовжні пази повітря надходить під плату.','3','Висота зовнішньої ніжки',[.60,-.66,-1.12]],
  rear:['04','Портова панель','Верхню крайку панелі знижено під нову кришку. Осі роз’ємів відносно плати збережені. Крайній USB‑C живить окремий модуль PD.','111,91','Глибина корпусу від передньої до задньої стінки',[.07,1,.16]]
};
const colors={...boardFinishes,shell:['#4d6058',.17,.55],faceplate:['#333f3b',.16,.52],rubber:['#262e2b',.03,.78],screw:['#8a9491',.67,.34],jade:['#4a8368',.08,.48],
  pdfr4:['#386c52',.13,.49],buckfr4:['#365e87',.16,.49],ceramic:['#ba986e',.1,.55],metal:['#b2b8b6',.68,.35],choke:['#666e72',.2,.52],body:['#343d3e',.11,.5]};
const $=id=>document.getElementById(id), stage=$('stage'), poster=$('poster'), surface=$('surface');
const renders=JSON.parse($('renders').textContent);
const params=new URL(location.href).searchParams;
const aliases={overview:'assembled',inside:'open',board:'open',power:'open',base:'bottom',pcb:'open'};
function initial(){const v=new URL(location.href).searchParams.get('view');return Object.hasOwn(views,v)?v:aliases[v]||'assembled';}
let selected=initial(), api=null;
function select(next,write=false){
  if(!(next in views))return;
  selected=next;
  if(write&&location.protocol!=='file:'){const url=new URL(location.href);url.searchParams.set('view',next);history.pushState(null,'',url);}
  const [num,title,copy,number,detail]=views[next];
  $('number').textContent=num+' / 04';$('viewTitle').textContent=title;$('viewText').textContent=copy;$('measure').innerHTML=number+' <small>мм</small>';$('detail').textContent=detail;
  if(renders[next])poster.src=renders[next];
  poster.alt='D2.8 · '+title;
  for(const a of document.querySelectorAll('.views [data-view]')){if(a.dataset.view===next)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');}
  stage.dataset.view=next;
  if(api)api.frame(next);
}
for(const a of document.querySelectorAll('.views [data-view]'))a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();select(a.dataset.view,true);});
window.addEventListener('popstate',()=>select(initial()));
select(selected);

async function setup(){
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});
  renderer.setClearColor(0,0);renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
  renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.03;
  const world=new T.Scene(),camera=new T.OrthographicCamera(-100,100,100,-100,.1,2000);
  camera.up.set(0,0,1);
  const pm=new T.PMREMGenerator(renderer),room=new RoomEnvironment(),env=pm.fromScene(room,.04);world.environment=env.texture;world.environmentIntensity=.57;room.dispose();pm.dispose();
  world.add(new T.HemisphereLight(0xf4f6ed,0x9aa9a0,1.55));
  for(const [intensity,vec,color] of [[2.35,[-85,-90,160],0xfff7e9],[1.15,[40,80,115],0xe6f1ff],[.65,[35,-35,-90],0xe3eae6]]){
    const d=new T.DirectionalLight(color,intensity);d.position.set(...vec);world.add(d);
    if(intensity===2.35){d.castShadow=true;d.shadow.mapSize.set(1024,1024);Object.assign(d.shadow.camera,{left:-120,right:120,top:120,bottom:-120,far:450});d.shadow.normalBias=.1;d.shadow.bias=-.0004;d.shadow.camera.updateProjectionMatrix();}
  }
  const bytes=Uint8Array.from(atob($('model-bytes').textContent.trim()),c=>c.charCodeAt(0));
  const decoded=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const source=(await new GLTFLoader().parseAsync(decoded,'')).scene,materials=new Map(),meshes=[];
  const toDesk=new T.Matrix4().makeRotationX(Math.PI/2).scale(new T.Vector3(1000,1000,1000));
  source.updateMatrixWorld(true);source.traverse(o=>{
    if(!o.isMesh)return;
    const [layer,part,finish]=o.name.split('__');
    if(layer==='gauge')return;
    const look=colors[finish];
    if(!look)throw Error('Unrecognised mesh material: '+finish);
    const key=layer+':'+part+':'+finish,faceOnly=layer==='photo'&&['logic','coax','studmarks'].includes(part);
    if(!materials.has(key))materials.set(key,new T.MeshStandardMaterial({color:look[0],metalness:look[1],roughness:look[2],side:faceOnly?T.FrontSide:T.DoubleSide,flatShading:['logic','sink','ports'].includes(part),polygonOffset:faceOnly,polygonOffsetFactor:faceOnly?-1:0}));
    const geo=o.geometry.clone().applyMatrix4(toDesk.clone().multiply(o.matrixWorld));geo.computeBoundingBox();
    const m=new T.Mesh(geo,materials.get(key));m.userData.part=part;m.name=o.name;m.castShadow=!faceOnly;m.receiveShadow=true;meshes.push(m);world.add(m);
  });
  const ground=new T.Mesh(new T.PlaneGeometry(1200,1200),new T.ShadowMaterial({opacity:.15,depthWrite:false}));ground.position.z=2.98;ground.receiveShadow=true;world.add(ground);
  // Measured on registered CAD, mm, in the socket centreline. The vertical
  // witness edges project to a higher annotation plane; the metal stays put.
  const evidence=JSON.parse($('evidence').textContent),gap=evidence.connector_to_wall_mm;
  const witness=new T.Group(),[cx,lip,wall,z]=gap.stations;
  function line(points,color){const geo=new T.BufferGeometry().setFromPoints(points.map(p=>new T.Vector3(...p)));
    const m=new T.Line(geo,new T.LineBasicMaterial({color,depthTest:false,depthWrite:false,toneMapped:false}));m.renderOrder=8;witness.add(m);}
  const floor=z+5,dim=0x9c4410;
  for(const y of [lip,wall]){line([[cx,y,z],[cx,y,floor]],dim);line([[cx-1.35,y,floor],[cx+1.35,y,floor]],dim);}
  line([[cx,lip,floor],[cx,wall,floor]],dim);
  const mid=(lip+wall)/2;
  line([[cx,mid,floor],[cx-7,mid-1,floor+5],[cx-14,mid-1,floor+5]],dim);
  const label=document.createElement('canvas');label.width=300;label.height=96;
  const ctx=label.getContext('2d');ctx.fillStyle='#71380e';ctx.beginPath();ctx.roundRect(4,8,292,80,20);ctx.fill();ctx.font='bold 48px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle='#fff';ctx.fillText('7,95 мм',150,48);
  const tex=new T.CanvasTexture(label);tex.colorSpace=T.SRGBColorSpace;
  const tag=new T.Sprite(new T.SpriteMaterial({map:tex,depthTest:false,depthWrite:false,toneMapped:false}));tag.position.set(cx-23,mid-1,floor+5);tag.scale.set(19,6.08,1);tag.renderOrder=9;witness.add(tag);world.add(witness);
  const canvas=renderer.domElement;canvas.setAttribute('aria-label','Інтерактивна модель D2.8');surface.append(canvas);
  const controls=new OrbitControls(camera,canvas);controls.enablePan=false;controls.enableDamping=false;controls.minZoom=.5;controls.maxZoom=5;controls.rotateSpeed=.8;
  const draw=()=>{ground.visible=camera.position.z>controls.target.z+12;renderer.render(world,camera);};controls.addEventListener('change',draw);
  let width=1,height=1,halfX=90,halfY=70;
  function size(){const b=surface.getBoundingClientRect();width=Math.max(1,b.width);height=Math.max(1,b.height);renderer.setSize(width,height,false);const as=width/height;const half=Math.max(halfY,halfX/as);camera.left=-half*as;camera.right=half*as;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();draw();}
  function frame(k){
    const box=new T.Box3(),delta=new T.Vector3(...views[k][5]).normalize(),up=new T.Vector3(0,0,1);
    witness.visible=k==='open';for(const m of meshes){m.visible=k!=='open'||!['lid','lidscrews'].includes(m.userData.part);if(m.visible)box.union(m.geometry.boundingBox);}
    const target=box.getCenter(new T.Vector3()),right=new T.Vector3().crossVectors(up,delta).normalize(),screenUp=new T.Vector3().crossVectors(delta,right).normalize();
    // Frame the actual projection, not the empty corners of an axis-aligned
    // assembly box. Different presets share margins, including in portrait.
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;const p=new T.Vector3();
    for(const m of meshes){if(!m.visible)continue;const pos=m.geometry.getAttribute('position');
      for(let i=0;i<pos.count;i++){p.fromBufferAttribute(pos,i).sub(target);const x=p.dot(right),y=p.dot(screenUp);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}}
    target.addScaledVector(right,(x0+x1)/2).addScaledVector(screenUp,(y0+y1)/2);
    halfX=(x1-x0)*.555;halfY=(y1-y0)*.61;
    controls.target.copy(target);camera.position.copy(target).addScaledVector(delta,410);camera.up.set(0,0,1);camera.zoom=1;camera.lookAt(target);controls.update();size();
  }
  function zoom(n){camera.zoom=T.MathUtils.clamp(camera.zoom*n,controls.minZoom,controls.maxZoom);camera.updateProjectionMatrix();draw();}
  new ResizeObserver(size).observe(surface);
  $('near').onclick=()=>zoom(1.2);$('far').onclick=()=>zoom(1/1.2);$('reset').onclick=()=>frame(selected);
  stage.addEventListener('keydown',e=>{
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','=','-','0'].includes(e.key)||e.ctrlKey||e.metaKey)return;
    e.preventDefault();
    if(e.key==='0')return frame(selected);
    if(['+','=','-'].includes(e.key))return zoom(e.key==='-'?1/1.2:1.2);
    const r=camera.position.clone().sub(controls.target),a=Math.atan2(r.y,r.x)+(e.key==='ArrowLeft'?.13:e.key==='ArrowRight'?-.13:0),h=T.MathUtils.clamp(Math.asin(r.z/r.length())+(e.key==='ArrowUp'?.13:e.key==='ArrowDown'?-.13:0),-1.52,1.52),d=r.length();
    camera.position.set(d*Math.cos(h)*Math.cos(a),d*Math.cos(h)*Math.sin(a),d*Math.sin(h)).add(controls.target);controls.update();draw();
  });
  return {frame,pose:()=>[...camera.position.toArray(),camera.zoom],visible:()=>meshes.filter(m=>m.visible).map(m=>m.name),
    render:()=>{draw();return canvas.toDataURL('image/webp',.9);}};
}
(async()=>{try{
  if(params.get('render')==='static')throw Error('Static URL requested');
  api=await setup();api.frame(selected);
  poster.hidden=true;$('mode').textContent='Інтерактивна модель';$('help').textContent='Потягніть, щоб обернути. Колесо чи два пальці змінюють масштаб.';document.querySelector('.tools').hidden=false;stage.dataset.render='3d';
  window.d28Review={view:()=>selected,pose:api.pose,visible:api.visible,render:api.render};
}catch(e){surface.querySelector('canvas')?.remove();poster.hidden=false;$('mode').textContent='Статичні ракурси';$('help').textContent='Чотири зображення цієї CAD-збірки доступні без 3D.';stage.dataset.render='static';if(params.get('render')!=='static')console.warn('3D unavailable:',e);}})();
