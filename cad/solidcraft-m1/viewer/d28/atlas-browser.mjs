// Exercise the public atlas itself, including the geometry actually drawn behind each port.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';

const read=async path=>JSON.parse(await readFile(new URL(path,import.meta.url),'utf8'));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const project=await read('../../../../project.json');
const active=await read('../../../../'+project.published_manifest);

export async function checkAtlas(browser,base,manifest=active){
  const lips=manifest.revision==='D2.15',channels=lips||manifest.revision==='D2.13', profile=channels||manifest.revision==='D2.12', aligned=profile||manifest.revision==='D2.11', lower=aligned||manifest.revision==='D2.10', compact=lower||manifest.revision==='D2.9', trial=manifest.atlas_variant==='M2.5';
  const records={...manifest.files,...manifest.companion_files};
  if(manifest.revision==='D2.9'){
    const previous=await read('../../../../release/d2.8-m25-atlas-manifest.json');
    for(const sample of ['00-M25-insert-gauge.stl','06-board-M25-trial.stl']){
      const route='downloads/d2.8/m25-trial/'+sample;
      records[route]=previous.companion_files[route];
    }
  }
  const evidence=await read((lips?'../d215/evidence/':channels?'../d213/evidence/':profile?'../d212/evidence/':aligned?'../d211/evidence/':lower?'../d210/evidence/':compact?'../d29/evidence/':trial?'./m25-evidence/':'./atlas-evidence/')+'geometry.json');
  if(lower){
    const older=await read(lips?'../d213/evidence/geometry.json':channels?'../d212/evidence/geometry.json':profile?'../d211/evidence/geometry.json':'../d29/evidence/geometry.json');
    const baseline=new Map(older.port_fit.ports.map(row=>[row.id,row]));
    assert.equal(baseline.size,8);
    for(const row of evidence.port_fit.ports){
      const before=baseline.get(row.id), dz=channels?0:profile?-1:row.id==='PD'?(aligned?-1.06:0):-1.5;
      const moved=(a,b)=>{assert.equal(a[0],b[0]);assert(Math.abs(a[1]-b[1]-dz)<.001,row.id);};
      moved(row.axis_xz_mm,before.axis_xz_mm);
      for(const [id,probe] of Object.entries(row.probes))moved(probe.xz_mm,before.probes[id].xz_mm);
    }
    assert.deepEqual(evidence.mount_trial.display_probes.map(p=>p.pocket_depth_mm),profile?[3.7,3.7]:[4.1,4.1]);
    assert.deepEqual(evidence.mount_trial.unthreaded_anti_tip.map(p=>p.land_z_mm),profile?[13.6,13.6]:[14.6,14.6]);
  }
  const page=await browser.newPage({viewport:{width:1440,height:960}}), errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  const state=()=>page.evaluate(()=>window.m1Atlas.inspect());
  const ready=()=>page.locator('html[data-render="3d"]').waitFor();
  const painted=()=>page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  const tab=async key=>{
    await page.locator('#tabs [data-view="'+key+'"]').click();
    await painted();
    assert.equal((await state()).view,key);
  };
  const shot=()=>page.locator('#poster').evaluate(el=>[el.complete,el.naturalWidth,el.src]);
  try{
    const home=await page.goto(base);
    assert.equal(sha(await home.body()),manifest.files['index.html'].sha256,'the pinned atlas is served at the site root');
    await ready();
    assert.equal((await state()).revision,manifest.revision);
    assert.equal((await state()).view,'overview');
    if(records['air/D215-Air-01.zip']){
      const banner=page.locator('#air-update');
      await banner.locator('img').evaluate(img=>img.decode());
      await banner.click();
      await page.locator('html[data-gpu="ready"]').waitFor();
      assert.equal(page.url(),new URL('air/',base).href);
      const select=async (id,n)=>{
        const button=page.locator('#'+id+' button').nth(n);
        await button.click();
        assert.equal(await button.getAttribute('aria-pressed'),'true');
      };
      await select('revs',0);
      assert.match(await page.locator('dd').first().innerText(),/^5 ·/);
      await select('revs',1);
      assert.match(await page.locator('dd').first().innerText(),/^43 ·/);
      for(const n of [1,2,3,4,0])await select('views',n);
      await select('colors',1);
      await page.setViewportSize({width:390,height:844});
      await painted();
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      const sample='Air-front-sample.stl';
      const report=await (await page.request.get(new URL('air/air-checks.json',base).href)).json();
      for(const name of ['D215-Air-01.zip',sample]){
        const link=page.locator('#files a[download][href="'+name+'"]');
        const res=await page.request.get(await link.evaluate(a=>a.href));
        assert.equal(sha(await res.body()),name===sample?report.sample[name].sha256:records['air/'+name].sha256);
      }
      await page.goto(new URL('air/?render=static',base).href);
      await page.locator('html[data-gpu="static"] #stage img').evaluate(img=>img.decode());
      await select('revs',0);
      await page.locator('#stage img[src="views/D215.png"]').evaluate(img=>img.decode());
      await page.setViewportSize({width:1440,height:960});
      await page.locator('#back').click();await ready();
      assert.equal(page.url(),new URL(base).href);
      console.log('Air 01: homepage, 5 views, revision switch, mobile, static fallback and both downloads passed.');
    }
    assert.deepEqual(new Set(await page.locator('#tabs [data-view]').evaluateAll(els=>els.map(e=>e.dataset.view))),
      new Set(['overview','inside','rear','power','board','bottom','base','pcb']));
    await tab('inside');
    assert.equal((await state()).socketWitness.distance,compact?5.95:7.95);
    if(compact)assert.equal((await state()).socketWitness.insertion,3.85);
    assert(!(await state()).visible.includes('lid'));
    if(trial||compact)assert(!(await state()).visible.includes('pcbscrews'),'unmeasured screws must not appear installed');
    assert.deepEqual((await state()).sourceAntennas,[]);
    await page.locator('#reference-antennas').click();
    assert.equal((await state()).sourceAntennas.length,3);
    await tab('board');
    await page.locator('#side-back').click();
    assert.equal((await state()).side,'back');
    assert.deepEqual((await state()).sourceAntennas,[]);
    await tab('power');
    assert(!(await state()).visible.includes('lidDetail'));
    if(compact){
      assert((await state()).visible.includes('floorDetail'));
      await page.locator('#spread').press('Home');await painted();
      assert.equal((await state()).spread,0);
    }else await page.locator('#mounts').click();
    for(const id of ['floorDetail','lidDetail'])assert((await state()).visible.includes(id));
    if(compact){
      await page.locator('#mounts').click();
      for(const id of ['floorDetail','lidDetail'])assert(!(await state()).visible.includes(id));
    }
    await tab('pcb');
    assert((await state()).visible.includes('v1'));
    assert(!(await state()).visible.includes('chassis'));
    await tab('base');
    assert.deepEqual((await state()).visible,['chassis']);
    await tab('bottom');
    assert.equal((await state()).visible.includes('feet'),!compact);
    assert.equal((await state()).ground,false);
    await tab('rear');
    for(const part of ['v1','floorDetail','lidDetail','rf','blank','loom'])assert(!(await state()).visible.includes(part));
    const probes=evidence.port_fit.ports.flatMap(p=>[p.probes.masked_bezel,p.probes.open_to_back]);
    assert.equal(probes.length,16);
    const hits=await page.evaluate(rows=>rows.map(p=>window.m1Atlas.frontProbe(...p.xz_mm).hit),probes);
    for(const [i,p] of probes.entries()){
      const hit=hits[i];
      assert.equal([hit.layer,hit.group,hit.finish,hit.source].join('__'),p.first_mesh);
      assert(Math.abs(hit.y_mm-p.y_mm)<.018,p.first_mesh);
    }
    if(aligned){
      await page.locator('#port-tools [data-port="pd"]').click();await painted();
      assert.equal((await state()).port,'pd');
      if(profile){
        assert.deepEqual(evidence.trial_fit.ports.pd_and_ethernet_opening_centers_z_mm,[20.04,20.04]);
        assert.equal(evidence.port_fit.ports.find(p=>p.id==='PD').opening_center_xz_mm[1],20.04);
      }else{
        const center=evidence.trial_fit.pd_alignment.revisions['D2.11'];
        assert(Math.abs(center.pd_mouth_center_z_mm-center.ethernet_main_center_z_mm)<.006);
      }
      for(const sheet of (lips?['rear-lips.svg']:channels?['rear-channels.svg']:profile?['height-comparison.svg']:['rear-panel.svg','power-mount.svg'])){
        const href='reference/'+manifest.revision.toLowerCase()+'/'+sheet;
        assert(await page.locator('a[href="'+href+'"]').count()>0,href);
        const response=await page.request.get(new URL(href,base).href);
        try{assert.equal(sha(await response.body()),records[href].sha256,href);}finally{await response.dispose();}
      }
    }
    await page.locator('#port-tools [data-port="tb"]').click();
    assert.equal((await state()).port,'tb');
    await page.locator('#service-tools [data-state="100"]').click();
    assert.equal((await state()).spread,100);
    assert((await state()).positions.panel[2]>20);
    await page.locator('#to-panel-back').click();await ready();
    assert.deepEqual((await state()).visible,['panel']);
    assert.equal((await state()).side,'back');
    await page.locator('#stage').press('ArrowLeft');
    const pose=(await state()).pose;
    assert(pose);
    await page.locator('#share').click();
    const shared=page.url();
    await page.goto(shared);await ready();
    assert.equal((await state()).pose,pose);
    assert.deepEqual((await state()).visible,['panel']);
    const downloads=await page.locator('#downloads a[download]').evaluateAll(els=>els.map(e=>e.getAttribute('href')));
    const expected=Object.keys(records).filter(k=>/\.(stl|step|sc|zip|glb)$/.test(k) && /^(downloads|reference)\//.test(k));
    assert.deepEqual([...new Set(downloads.filter(k=>/\.(stl|step|sc|zip|glb)$/.test(k)))].sort(),expected.sort());
    for(const href of expected){
      const res=await page.request.get(new URL(href,base).href);
      try{assert.equal(res.status(),200);assert.equal(sha(await res.body()),records[href].sha256,href);}
      finally{await res.dispose();}
    }
    await page.setViewportSize({width:390,height:844});
    await page.locator('#gallery [data-review-frame="inside"]').click();await ready();
    assert.equal((await state()).view,'inside');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth===document.documentElement.clientWidth),'mobile viewport overflows');
    if(trial||compact){
      const details=page.locator('#mount-trial');
      await details.scrollIntoViewIfNeeded();
      const focus=details.locator('a[href*="view=base"][href*="cam="]');
      assert(await focus.count()>=2,'both mounting axes must be reachable');
      await focus.first().click();await ready();await painted();
      const mount=await state();assert.equal(mount.view,'base');assert.deepEqual(mount.visible,['chassis']);
      assert(mount.pose && mount.pose.split(',').at(-1)>2,'show the chosen mount up close');
      if(trial){
        const old=await page.goto(new URL('d2.8-original.html?view=inside',base).href);await ready();
        assert.equal(sha(await old.body()),records['d2.8-original.html'].sha256);
        assert((await state()).visible.includes('pcbscrews'),'old atlas still shows its original CAD');
      }else{
        assert.equal(await page.locator('#compact-fit').count(),1);
        assert.equal(await page.locator('a[href="'+(lips?'d2.13/':channels?'d2.12/':profile?'d2.11/':aligned?'d2.10/':lower?'d2.9/':'d2.8/')+'"]').count()>0,true,'archive is reachable');
      }
    }
    if(channels){
      const study=page.locator('#compact-fit');
      await study.scrollIntoViewIfNeeded();
      await study.locator('img').evaluate(img=>img.decode());
      assert(await page.evaluate(()=>document.documentElement.scrollWidth===document.documentElement.clientWidth));
      await study.locator('#channel-closeup').click();await ready();await painted();
      const groove=await state();
      assert.deepEqual(groove.visible,['chassis']);
      assert.deepEqual(groove.pose.split(',').slice(3).map(Number),lips?[-58,57,9,4.5]:[-49,56,9.5,4.5]);
      await study.locator('#lid-channel').click();await ready();await painted();
      const lid=await state();
      assert.deepEqual(lid.visible,['lid']);
      assert.deepEqual(lid.pose.split(',').slice(3).map(Number),lips?[41.3,58,33.8,5]:[31,56,33.5,4.5]);
      if(lips){
        await study.locator('#audio-closeup').click();await ready();await painted();
        assert.equal((await state()).port,'audio');
      }
    }
    // The embedded screenshots must still provide the selected views when WebGL is unavailable.
    const staticPort=aligned?'pd':'tb';
    await page.goto(new URL('?render=static&view=rear&port='+staticPort+'#stage',base).href);
    await page.locator('html[data-render="static"]').waitFor();
    const poster=async key=>{
      await page.locator('#poster').evaluate(el=>el.decode());
      const [loaded,width,src]=await shot();
      assert(loaded&&width>300);
      assert.equal(src,await page.evaluate(key=>JSON.parse(document.querySelector('#posters').textContent)[key],key));
    };
    await poster('rear-'+staticPort);
    await page.locator('#service-tools [data-state="100"]').click();await poster('rear-open');
    await page.goto(new URL(manifest.revision.toLowerCase()+'/?view=open#stage',base).href);await ready();
    assert.equal(new URL(page.url()).pathname,new URL(base).pathname);assert.equal((await state()).view,'inside');
    await page.locator('#tabs a[href="compare/index.html"]').click();
    await page.locator('#compare-stage[data-render="3d"]').waitFor();
    if(trial)assert.match(await page.locator('#compare-stage').evaluate(()=>JSON.parse(document.querySelector('#compare-data').textContent).enclosure.name),/M2,5/);
    const [enclosure,mac]=await page.evaluate(()=>window.m1Comparison.inspect().objects);
    for(const [model,want] of [[enclosure,profile?[167,109.91,32.9]:lower?[167,109.91,33.9]:compact?[167,109.91,35.4]:[170,111.91,39]],[mac,[197,197,36]]]){
      assert(model.size.every((n,i)=>Math.abs(n-want[i])<.02),model.id);
    }
    assert.deepEqual(errors,[]);
    console.log(manifest.revision+' atlas: 8 views, 16 port probes, service motion, share link, '+expected.length+' downloads, mobile, static screenshots, revision alias and same-scale Mac comparison passed.');
    return {revision:manifest.revision,views:8,port_probes:probes.length,downloads:expected.length,
      shell_mm:enclosure.size.map(n=>Number(n.toFixed(2))),static_gallery:true,mobile:true,service_motion:true};
  }finally{await page.close();}
}
