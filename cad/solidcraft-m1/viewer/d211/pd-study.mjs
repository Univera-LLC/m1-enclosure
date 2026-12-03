import assert from 'node:assert/strict';
const mm=n=>Number(n).toFixed(2).replace('.',',');
export async function pdStudy({fit,studies,diagram,files}){
  const alignment=fit.pd_alignment;
  assert.deepEqual(studies.trial_fit.pd_alignment,alignment);
  const audio=fit.rear_ports.connector_gauges.audio;
  assert.equal(audio.checked_boot_diameter_mm,9.1);
  assert(audio.wide_11p4_boot_lid_overlap_mm3>0);
  const old=alignment.revisions['D2.10'],now=alignment.revisions['D2.11'];
  assert.equal(alignment.shift_from_d210_mm,-1.06);
  assert.equal(now.pd_mouth_center_z_mm,21.04);
  assert.equal(now.ethernet_main_center_z_mm,21.04);
  assert.deepEqual(['D2.9','D2.10','D2.11'].map(r=>alignment.revisions[r].pd_minus_ethernet_center_mm+0),[-.44,1.06,0]);
  const [rear,power]=await Promise.all([
    diagram('rear-panel','Попереднє та нове вікна PD IN поруч із широкою частиною отвору Ethernet.','Відлік висоти — за спільною системою координат CAD. Орієнтир для вирівнювання — широка частина вікна Ethernet, без нижнього вирізу засувки.'),
    diagram('power-mount','Посадка PD і Mini‑560 до та після опускання в переробленому тримачі.','Опорні майданчики й нижнє поздовжнє ребро тримача лежать на дні. Два штифти задають його положення на площині. Нижні опори та ложемент проводу залишилися на місці.'),
  ]);
  const row=(label,a,b)=>'<tr><th scope="row">'+label+'</th><td>'+mm(a)+'</td><td>'+mm(b)+'</td></tr>';
  return '<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title"><div class="study-heading"><div><span class="eyebrow" id="pd-fit">D2.10 → D2.11 / Задні порти</span><h2 id="compact-title">Вхід живлення на рівні Ethernet</h2></div><p>Вертикальний USB‑C PD IN опущено на <b>1,06 мм</b>. Центри видимого отвору живлення та широкої частини отвору Ethernet тепер на одній висоті: <b>Z = 21,04 мм</b>. Положення семи гнізд Mac і габарит корпуса залишилися як у D2.10.</p></div>'+
    '<div class="mount-drawings">'+rear+'<div><h3>Які саме лінії збігаються</h3><table class="fit-table"><caption>Висота від спільного нуля CAD, мм</caption><thead><tr><th scope="col">Середина або вісь</th><th scope="col">D2.10</th><th scope="col">D2.11</th></tr></thead><tbody>'+
    row('Вікно PD IN',old.pd_mouth_center_z_mm,now.pd_mouth_center_z_mm)+row('Широка частина Ethernet',old.ethernet_main_center_z_mm,now.ethernet_main_center_z_mm)+row('Вісь самого гнізда PD',old.pd_socket_axis_z_mm,now.pd_socket_axis_z_mm)+
    '</tbody></table><p>У <a href="d2.9/?view=rear#stage">D2.9</a> середина вікна PD була на 0,44 мм нижче середини Ethernet. У D2.10 — на 1,06 мм вище, а в D2.11 різниця становить 0,00 мм.</p><p>Вікно Ethernet вище, тому край вікна PD відступає приблизно на 0,15 мм з кожного боку по вертикалі. Гнізда мають різні корпуси й осі: порівнюємо те, що видно на лицьовій панелі. Засувка Ethernet має свій нижній виріз.</p><p><a href="?view=rear#stage">Весь тил у 3D ↗</a> · <a href="?view=rear&amp;port=pd#stage">Наблизити PD IN ↗</a> · <a href="d2.10/?view=rear#stage">Попередній тил D2.10 ↗</a></p></div></div>'+
    '<div class="study-heading"><div><span class="eyebrow">Тримач / Кришка / Панель</span><h3>Що змінилося за гніздом</h3></div><p>Плати CMTPD і Mini‑560, припій, корпус та язичок гнізда тепер нижчі на 1,06 мм. Для цього перероблено посадки й упори у тримачі, обмежувачі на кришці та кишеню PD зі входом у задній панелі.</p></div>'+
    '<div class="mount-drawings">'+power+'<div><h3>Зазори для примірки</h3><p>Між компонентами PD та стійкою кришки в CAD — <b>'+mm(fit.power_side_installation.seated_PD_to_post_mm)+' мм</b> у посадці й <b>'+mm(fit.power_side_installation.min_post_to_loaded_carrier_mm)+' мм</b> у найвужчому місці при встановленні. Реальний модуль із припоєм та штекером треба приміряти без живлення.</p><p>Корпус без ніжок: 167 × 109,91 × 33,90 мм. Над 23 ребрами радіатора залишається 2,10 мм, під найнижчим компонентом Mac — 3,10 мм. Дві посадки M2,5 та дві опори без різьби мають висоту D2.10.</p><p><a href="?view=power&amp;mounts=1&amp;spread=40#stage">Оглянути тримач у 3D ↗</a> · <a href="#mount-trial">Опори Mac ↓</a></p></div></div>'+
    '<p class="mount-foot"><a href="compare/index.html">Порівняти зі штатним Mac mini ↗</a> · <a href="d2.10/">Атлас D2.10 ↗</a> · <a href="'+files+'fit-validation.json">Виміри цифрової моделі ↗</a></p></section>';
}
