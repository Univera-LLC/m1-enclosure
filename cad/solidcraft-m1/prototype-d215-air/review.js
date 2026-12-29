import * as T from '../viewer/d29/hardware-three.js';
import {STLLoader} from 'three/addons/loaders/STLLoader.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

const el=id=>document.getElementById(id), stage=el('stage');
const {models,stats,reference}=JSON.parse(el('data').textContent);
const binary=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer;
const fmt=(v,d=0)=>v.toLocaleString('uk-UA',{minimumFractionDigits:d,maximumFractionDigits:d});
function values(index){
  const [a,b]=stats.map(r=>r[index?'Air':'D2.15']);
  const labels=[a.holes+' · '+fmt(a.open_mm2)+' мм²',b.holes+' · '+fmt(b.open_mm2)+' мм²',
    fmt(b.over_sink_mm2)+' мм²',fmt(a.min_web_mm,2)+' / '+fmt(b.min_web_mm,2)+' мм'];
  document.querySelectorAll('dd').forEach((x,i)=>x.textContent=labels[i]);
}
function buttons(id,index,fn){
  const group=[...el(id).children];
  function select(i){group.forEach((b,j)=>b.setAttribute('aria-pressed',i===j));fn(i);}
  group.forEach((b,i)=>b.onclick=()=>select(i));select(index);
}
async function start(){
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  stage.append(renderer.domElement);
  const scene=new T.Scene(), camera=new T.OrthographicCamera(-1,1,1,-1,1,1900);
  camera.up.set(0,0,1);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.minZoom=.48;orbit.maxZoom=8;
  const draw=()=>renderer.render(scene,camera);
  const env=new RoomEnvironment();
  const pmrem=new T.PMREMGenerator(renderer);
  scene.environment=pmrem.fromScene(env,.035).texture;
  scene.environmentIntensity=.6;
  env.dispose();pmrem.dispose();
  const finish=new T.MeshStandardMaterial({roughness:.39,metalness:.56});
  finish.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 localPoint;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\nlocalPoint=position;');
    shader.fragmentShader='varying vec3 localPoint;\n'+shader.fragmentShader.replace(
      '#include <color_fragment>',`#include <color_fragment>
      float seam = smoothstep(0.0,0.18,abs(localPoint.z-36.5));
      float outer = max(abs(localPoint.x+6.0)-81.0,abs(localPoint.y-3.455)-52.5);
      diffuseColor.rgb *= mix(1.0, mix(.45,1.,seam),smoothstep(1.8,2.3,outer));
      diffuseColor.rgb *= .94 + .06*fract(sin(dot(floor(localPoint*9.),vec3(17.1,41.7,37.5)))*597.51);
      `);
  };
  const loader=new STLLoader();
  const shells=models.map(parts=>Object.values(parts).map(p=>{
    const geo=loader.parse(binary(p.mesh));
    geo.translate(...p.shift.map(x=>-x)).rotateX(-p.rx*Math.PI/180);
    geo.computeVertexNormals();
    const m=new T.Mesh(geo,finish);
    m.receiveShadow=m.castShadow=true;
    scene.add(m);return m;
  }));
  const ref=(await new GLTFLoader().parseAsync(binary(reference),'')).scene;
  ref.scale.setScalar(1000);ref.rotation.x=Math.PI/2;
  const screws=[];
  ref.traverse(m=>{
    if(!m.isMesh)return;
    if(/__shell__|^gauge__/.test(m.name)){m.visible=false;return;}
    if(m.name.includes('__lidscrews__'))screws.push(m);
    const metal=m.name.includes('metal')||m.name.includes('screw');
    m.material=new T.MeshStandardMaterial({color:metal?0x535657:0x252b2e,metalness:metal?.44:.12,roughness:.65});
    m.castShadow=m.receiveShadow=true;
  });
  scene.add(ref);
  const ground=new T.Mesh(new T.PlaneGeometry(900,900),new T.ShadowMaterial({color:0x32281c,opacity:.13}));
  ground.position.z=4;ground.receiveShadow=true;scene.add(ground);
  const contact=new T.Mesh(new T.PlaneGeometry(265,205),new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 p;void main(){vec2 q=max(abs(p)-vec2(77.,49.),0.);float d=length(q);gl_FragColor=vec4(.12,.10,.085,.28*exp(-d*d/100.)+.09*exp(-d*d/450.));}'
  }));
  contact.position.set(-6,3.455,4.1);scene.add(contact);
  scene.add(new T.HemisphereLight(0xfffcf3,0xe3e0dc,.74));
  const main=new T.DirectionalLight(0xfff8ee,2.10);
  main.position.set(-112,-182,236);main.castShadow=true;
  main.shadow.mapSize.set(2048,2048);
  Object.assign(main.shadow.camera,{left:-120,right:120,top:120,bottom:-120,near:30,far:510});
  main.shadow.normalBias=.065;main.shadow.bias=-.000055;main.shadow.radius=8;
  scene.add(main);
  const rim=new T.DirectionalLight(0xe7f1ff,1.72);
  rim.position.set(57,96,70);scene.add(rim);
  let view=0,revision=1;
  function show(){
    shells.forEach(([base,lid],i)=>{base.visible=i===revision;lid.visible=base.visible&&view!==4;});
    screws.forEach(m=>m.visible=view!==4);
    contact.visible=ground.visible=view===0||view===4;values(revision);draw();
  }
  function size(){
    const w=stage.clientWidth,h=stage.clientHeight;
    renderer.setSize(w,h);
    const half=Math.max([70,25,65,26,97][view],[116,92,94,92,115][view]*h/w);
    Object.assign(camera,{left:-half*w/h,right:half*w/h,top:half,bottom:-half});
    camera.updateProjectionMatrix();draw();
  }
  function frame(i){
    view=i;camera.zoom=1;orbit.target.set(-6,3.45,22.45);
    const dir=[[.43,-1,.57],[0,-1,0],[0,-.0001,1],[0,1,0],[.34,-.54,1]][view];
    camera.position.copy(orbit.target).addScaledVector(new T.Vector3(...dir).normalize(),490);
    orbit.update();size();show();
  }
  buttons('colors',0,i=>{finish.color.set(i?0x686967:0xe6c59a);draw();});
  buttons('revs',1,i=>{revision=i;show();});
  buttons('views',0,frame);
  orbit.addEventListener('change',()=>{
    contact.visible=ground.visible=(view===0||view===4)&&camera.position.z>6;
    draw();
  });
  new ResizeObserver(size).observe(stage);
  document.documentElement.dataset.gpu='ready';
}
function photos(){
  const pic=new Image();
  stage.replaceChildren(pic);
  el('colors').hidden=true;
  el('hint').textContent='Статичні зображення. Для 3D потрібен апаратний WebGL.';
  let revision=1,view=0;
  const show=()=>{
    el('views').hidden=revision===0;
    pic.src='views/'+(revision?['Air','front','top','rear','open'][view]:'D215')+'.png';
    pic.alt=revision?'Air 01 · '+el('views').children[view].textContent:'D2.15';
    values(revision);
  };
  buttons('views',0,i=>{view=i;show();});
  buttons('revs',1,i=>{revision=i;show();});
  document.documentElement.dataset.gpu='static';
}
if(new URLSearchParams(location.search).get('render')==='static')photos();
else start().catch(error=>{console.warn(error.message);photos();});
