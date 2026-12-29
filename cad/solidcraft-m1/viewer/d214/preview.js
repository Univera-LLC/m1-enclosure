import * as T from '../d29/hardware-three.js';
import {STLLoader} from 'three/addons/loaders/STLLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

const el=id=>document.getElementById(id);
const stage=el('stage'), data=JSON.parse(el('models').textContent);
const revs=[...el('revisions').children],modes=[...el('modes').children];
const keys=['base','lid','panel'];
const latest=revs[1].textContent, lips=latest==='D2.15';
let revision=latest,mode=lips?3:0,renderer;
if(lips)el('spread').value=0;
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,1500);
camera.up.set(0,0,1);
try{renderer=new T.WebGLRenderer({antialias:true,alpha:true});}catch{
  stage.hidden=true;el('plate').hidden=false;el('controls').hidden=true;
  el('modes').hidden=true;el('revisions').hidden=true;
  el('intro').textContent='Апаратне прискорення недоступне. Показано перерізи з файлів STL.';
}
if(renderer){
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));
  stage.append(renderer.domElement);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.minZoom=.45;orbit.maxZoom=14;
  const loader=new STLLoader(), meshes={};
  for(const [rev,parts] of Object.entries(data)){
    meshes[rev]={};
    for(const [key,row] of Object.entries(parts)){
      const geom=loader.parse(Uint8Array.from(atob(row.data),s=>s.charCodeAt(0)).buffer);
      geom.translate(...row.shift.map(x=>-x));geom.rotateX(-row.angle*Math.PI/180);geom.computeVertexNormals();
      const pos=geom.getAttribute('position'), colors=new Float32Array(pos.count*3);
      const main=new T.Color(key==='panel'?(lips?0xe5a348:0x138575):0x87969c), seat=new T.Color(key==='panel'?0x53e6bf:0x008578);
      // Highlight only whole triangles in the registered feature.
      for(let i=0;i<pos.count;i+=3){
        let accent=rev===latest;
        for(let j=i;j<i+3&&accent;j++){
          const x=pos.getX(j),y=pos.getY(j),z=pos.getZ(j);
          accent=lips?key!=='panel'&&y>=57.539&&y<=58.411&&
            (key==='base'?x>=-84.101&&x<=72.101&&z>=8.699&&z<=9.501:
              x>=-83.741&&x<=71.741&&z>=33.299&&z<=34.301):
            x>=-77.351&&x<=65.351&&y>=55.979&&y<=57.541&&
            (key==='panel'?z<=8.701||z>=34.099:key==='base'?z>=7.399&&z<=8.701:z>=34.299&&z<=35.601);
        }
        for(let j=i;j<i+3;j++)(accent?seat:main).toArray(colors,3*j);
      }
      geom.setAttribute('color',new T.BufferAttribute(colors,3));
      const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.72,metalness:.18});
      // The new outer lid face is coplanar with the old roof. Its triangles
      // can span both regions, so shade the lip in part coordinates.
      if(lips&&rev===latest&&key==='lid'){
        material.onBeforeCompile=shader=>{
          shader.vertexShader='varying vec3 registered;\n'+shader.vertexShader.replace(
            '#include <begin_vertex>','#include <begin_vertex>\nregistered=position;');
          shader.fragmentShader='varying vec3 registered;\n'+shader.fragmentShader.replace(
            '#include <color_fragment>',`#include <color_fragment>
            if (registered.y>57.539 && registered.z<34.30)
              diffuseColor.rgb=vec3(${seat.r},${seat.g},${seat.b});`);
        };
      }
      const mesh=new T.Mesh(geom,material);meshes[rev][key]=mesh;scene.add(mesh);
      const edges=new T.LineSegments(new T.EdgesGeometry(geom,35),new T.LineBasicMaterial({color:0x142e31,transparent:true,opacity:.40}));
      mesh.add(edges);
    }
  }
  scene.add(new T.HemisphereLight(0xf8fcff,0xe4f0ef,1.45));
  for(const [x,y,z,k] of [[-50,-55,90,1.95],[40,50,-75,1.5],[85,40,32,.65]]){
    const light=new T.DirectionalLight(0xffffff,k); light.position.set(x,y,z);scene.add(light);
  }
  const paint=()=>{if(!stage.hidden)renderer.render(scene,camera);};
  orbit.addEventListener('change',paint);
  const rear=()=>lips&&mode===3&&Number(el('spread').value)===0;
  function resize(){
    if(stage.hidden)return;
    const w=stage.clientWidth,h=stage.clientHeight;
    renderer.setSize(w,h);
    const half=rear()?Math.max(93*h/w,23):Math.max((mode===3?110:94)*h/w,[65,65,28,94][mode]);
    Object.assign(camera,{left:-half*w/h,right:half*w/h,top:half,bottom:-half});
    camera.updateProjectionMatrix();paint();
  }
  function frame(close=false){
    if(mode===4)return;
    const dir=rear()?[0,1,0]:[[0,-.50,.90],[0,-.50,-.90],[.13,.96,.23],[-.34,.92,.4]][mode];
    const focus=rear()?(close?[41.3,57,30.6]:[-6,57,22.45]):close?[[-60,56,8],[-60,56,35],[-65,56,34],[-61,56,23]][mode]:
      [[-6,4,18],[-6,4,36],[-6,56,21],[-6,6,64]][mode];
    orbit.target.set(...focus);camera.position.copy(orbit.target).addScaledVector(new T.Vector3(...dir).normalize(),470);
    camera.zoom=close?(rear()?Math.min(13,camera.top/7.8):[5.5,5.5,3.4,4.8][mode]):1;orbit.update();resize();
  }
  function show(){
    const modern=revision===latest, amount=Number(el('spread').value)/100;
    for(const [rev,group] of Object.entries(meshes))for(const [key,m] of Object.entries(group)){
      m.visible=rev===revision&&(mode===3||key===keys[mode]);
      m.position.z=mode===3?(key==='lid'?Math.min(amount*2,1)*88:key==='panel'?Math.max(amount*2-1,0)*40:0):0;
    }
    el('plate').hidden=mode!==4;stage.hidden=el('controls').hidden=el('revisions').hidden=mode===4;
    el('motion').hidden=mode!==3;
    modes.forEach((b,i)=>b.setAttribute('aria-pressed',i===mode));revs.forEach(b=>b.setAttribute('aria-pressed',b.textContent===revision));
    el('intro').textContent=mode===4?'Обидва перерізи отримано з друкованих деталей у тому самому масштабі.':modern?'Два прямі пази по 142,7 мм. Ширина 1,56 мм, глибина 1,30 мм.':'Попередня конструкція з окремими бортиками різної довжини.';
    el('status').textContent=revision+'   /   '+modes[mode].textContent;
    el('note').textContent=mode===4?'Зазор у пазах розрахунковий. Фактичний прогин після друку ще не виміряно.':(modern?[
      'Бірюзовим виділено суцільний паз у задній полиці. Нижній виступ входить на 1 мм.',
      'Кришка показана зсередини. Верхній виступ входить у паз на 0,8 мм з урахуванням зазору над панеллю.',
      'Два однакові виступи 142 × 1,2 мм продовжують кожен край на 1 мм. Вісім отворів залишилися на своїх місцях.',
      'Панель опускається по бічних напрямних. Після посадки нижнього виступу верхній паз накриває панель.'
    ][mode]:'Перемкніть на D2.14, щоб порівняти деталі в тому самому ракурсі.');
    if(lips&&mode!==4){
      if(modern){
        el('intro').textContent='Зовнішні бортики перекривають по 0,8 мм панелі. Зазор до панелі 0,18 мм.';
        el('note').textContent=[
          'Нижній бортик має однаковий скіс по всій довжині. До засувки тестового штекера Ethernet залишається 0,1 мм.',
          'Виїмка над аудіопортом має радіус 4,8 мм. Номінальний зазор для корпусу штекера Ø9,1 мм становить 0,25 мм.',
          'Панель 02 та сама, що й у D2.13. Вісім отворів залишилися на своїх місцях.',
          'Бірюзовим виділено зовнішні бортики, жовтим — панель 02. Над аудіопортом є кругла виїмка для корпусу штекера Ø9,1 мм.'
        ][mode];
      }else el('note').textContent='Перемкніть на D2.15 для порівняння в тому самому ракурсі.';
    }
    el('zoom').textContent=rear()?'Аудіопорт зблизька':'Зблизька';
    if(lips&&mode===4)el('note').textContent='Зазор розрахунковий. Фактичний прогин після друку ще не виміряно.';
    paint();
  }
  modes.forEach((b,i)=>b.onclick=()=>{mode=i;show();frame();});
  revs.forEach(b=>b.onclick=()=>{revision=b.textContent;show();});
  let closed=rear();
  el('spread').oninput=()=>{show();if(lips&&closed!==rear()){closed=rear();frame();}};el('zoom').onclick=()=>frame(true);el('reset').onclick=()=>frame();
  new ResizeObserver(resize).observe(stage);
  show();frame();document.documentElement.dataset.gpu='ready';
}