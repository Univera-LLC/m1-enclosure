import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {isHardwareRenderer} from '../viewer/d28/hardware-renderer.mjs';
import boardFinishes from '../prototype-d2/photo-study/finishes.json';
const $=s=>document.querySelector(s), start=$('#start'),stage=$('#stage'),canvas=$('canvas'),photo=$('#stage img'),status=$('#status');
const buttons=[...document.querySelectorAll('[data-mode]')];
const notes={plan:'Вид орієнтовано як на фото: зовнішні порти внизу, плати живлення праворуч.',
  power:'Кришку та плату Mac приховано для огляду стінки, гнізда USB-C і пластикового тримача.',
  shell:'Корпус у зборі; ніжки підбираються окремо.',base:'Дно з двома пробними посадками M2,5. Пілоти Ø3,2 мм — для примірки.'};
const colours={base:'#588073',lid:'#617c71',panel:'#445a50',saddle:'#4a8d71',boards:'#316b53',population:'#7abdba',socket:'#a8b4b5',socket_insert:'#303a42',lid_screws:'#7e888c'};
let live=false;
function fallback(message){live=false;canvas.hidden=true;photo.hidden=false;buttons.forEach(b=>b.disabled=true);start.hidden=true;status.textContent=message;}
start.addEventListener('click',async()=>{
  start.disabled=true;
  try{
    // Probe the same context passed to Three. No geometry is submitted on a software or unknown renderer.
    const gl=canvas.getContext('webgl2',{failIfMajorPerformanceCaveat:true,powerPreference:'high-performance',antialias:true});
    const ext=gl?.getExtension('WEBGL_debug_renderer_info');
    if(!ext||!isHardwareRenderer(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),gl.getParameter(ext.UNMASKED_VENDOR_WEBGL))) {
      gl?.getExtension('WEBGL_lose_context')?.loseContext();return fallback('Апаратний GPU не підтверджено. Доступні креслення та файли CAD.');
    }
    canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();event.stopImmediatePropagation();
      fallback('Зв’язок із GPU втрачено. Креслення залишилося доступним.');},{capture:true,once:true});
    live=true;const renderer=new T.WebGLRenderer({canvas,context:gl});
    renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setClearColor(0xe7eee7);
    const world=new T.Scene(),camera=new T.OrthographicCamera(-.1,.1,.1,-.1,.001,3);
    world.add(new T.HemisphereLight(0xffffff,0x7f9485,2));
    const key=new T.DirectionalLight(0xfff7e5,2.4);key.position.set(-.2,.35,-.2);world.add(key);
    const fill=new T.DirectionalLight(0xffffff,1.2);fill.position.set(.1,.1,.3);world.add(fill);
    const controls=new OrbitControls(camera,canvas);controls.minZoom=.35;controls.maxZoom=12;controls.listenToKeyEvents(canvas);
    const groups={}, materials=new Map();status.textContent='Відкриваємо модель D2.9…';
    for(const [id,encoded] of Object.entries(JSON.parse($('#parts').textContent))){
      const packed=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
      const bytes=await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      const group=(await new GLTFLoader().parseAsync(bytes,'')).scene;groups[id]=group;
      group.traverse(o=>{if(!o.isMesh)return;
        const finish=o.name.split('__')[2],colour=colours[id]||boardFinishes[finish]?.[0]||'#3f4948',gauge=id==='population',tag=colour+gauge;
        if(!materials.has(tag))materials.set(tag,new T.MeshStandardMaterial({color:colour,roughness:.72,metalness:.12,
          transparent:gauge,opacity:gauge?.42:1,depthWrite:!gauge,polygonOffset:id==='mac'&&o.name.startsWith('photo__'),polygonOffsetFactor:-1}));
        o.material=materials.get(tag);
      });world.add(group);
    }
    if(!live)return;
    let mode='plan';
    function draw(){if(live)renderer.render(world,camera);}
    function resize(){const w=stage.clientWidth,h=stage.clientHeight,span=mode==='power'?.114:.137,ratio=w/h;
      const vertical=Math.max(span,(mode==='power'?.10:.183)/ratio);camera.left=-vertical*ratio/2;camera.right=-camera.left;
      camera.top=vertical/2;camera.bottom=-camera.top;camera.updateProjectionMatrix();renderer.setSize(w,h,false);draw();}
    function select(id){mode=id;for(const [g,m] of Object.entries(groups))m.visible=id==='shell'||(id==='base'?g==='base':
      g!=='lid'&&g!=='lid_screws'&&(id!=='power'||g!=='mac'));
      controls.target.set(id==='power'?-.078:-.006,.016,-.002);camera.zoom=1;
      const top=id==='plan';
      camera.up.set(0,top?0:1,top?1:0);camera.position.copy(controls.target).add(top?new T.Vector3(0,.3,0):
        id==='power'?new T.Vector3(.13,.19,-.13):new T.Vector3(-.13,.18,-.22));
      camera.lookAt(controls.target);controls.update();resize();buttons.forEach(b=>b.setAttribute('aria-pressed',String(id===b.dataset.mode)));
      $('#desc').textContent=notes[id];stage.dataset.mode=id;}
    controls.addEventListener('change',draw);buttons.forEach(b=>{b.disabled=false;b.onclick=()=>select(b.dataset.mode);});
    start.hidden=true;photo.hidden=true;canvas.hidden=false;status.textContent='Перетягуйте для повороту. Колесо або два пальці — масштаб.';
    select('plan');new ResizeObserver(resize).observe(stage);stage.dataset.render='3d';
  }catch(e){fallback('Не вдалося відкрити 3D-модель. Креслення та CAD-файли доступні.');console.error(e);}
},{once:true});
