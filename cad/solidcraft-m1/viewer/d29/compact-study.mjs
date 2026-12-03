import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';

const reference='reference/d2.9/', samples='downloads/d2.8/m25-trial/';
export async function compactStudy({kit,cad,fit,mountPage,link}){
  const diagram=async(name,alt,caption)=>{
    const bytes=await readFile(join(kit,name+'.svg'));
    return '<figure><a href="'+reference+name+'.svg"><img loading="lazy" src="data:image/svg+xml;base64,'+bytes.toString('base64')+'" alt="'+alt+'"></a><figcaption>'+caption+' <a href="'+reference+name+'.svg">Збільшити креслення ↗</a></figcaption></figure>';
  };
  assert.deepEqual(fit.fin_to_roof_mm,[2.1,2.1]);
  assert.deepEqual(fit.front_socket_clearance_mm,{seated:5.95,insertion:3.85});
  assert.equal(fit.power_side_installation.seated_PD_to_post_mm,1.25);
  assert.equal(fit.power_side_installation.min_post_to_loaded_carrier_mm,.55);
  assert.equal(fit.power_side_plane_clearance_mm.D2_POWER_SADDLE,1.45);
  assert.equal(fit.power_side_plane_clearance_mm.D2_CMTPD_POPULATION_GAUGE,4.8);
  const [plan,section,post]=await Promise.all([
    diagram('footprint','Контури двох корпусів зверху; плати USB-C праворуч, порти знизу.','<b>Де посунули стінки.</b> Положення плати Mac, модулів USB-C і їхнього тримача збережено.'),
    diagram('cross-section','Поперечний розріз через радіатор та модуль живлення.','<b>2,10 мм над радіатором.</b> Це відстань від ребер до суцільної перемички в CAD. Товщина даху 2,4 мм.'),
    diagram('post-relief','Переріз стійки кришки біля PD: зазор різний під час опускання та у встановленому стані.','<b>Вузьке місце біля стійки.</b> Коли тримач уже сів, до стійки є 1,25 мм. На початку опускання залишається лише 0,55 мм.'),
  ]);
  const sampleLinks=(await Promise.all([['00-M25-insert-gauge.stl','00 · Калібр посадки M2,5'],['06-board-M25-trial.stl','06 · Зразок двох опор плати']].map(async([name,title])=>link(samples+name,title,'',await readFile(join(cad,'prototype-d28/m25-trial',name)))))).join('');
  const study='<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title">'+
    '<div class="study-heading"><div><span class="eyebrow">D2.8 → D2.9 / Розміри без ніжок</span><h2 id="compact-title">Де корпус став меншим</h2></div><p>Ширина: <b>170 → 167 мм</b>. Глибина: <b>111,91 → 109,91 мм</b>. Висота: <b>36 → 35,4 мм</b>. Обидва корпуси порівняно без ніжок. Для висоти над столом додайте фактичну товщину власних накладок під навантаженням.</p></div>'+
    '<div class="mount-drawings">'+plan+section+'</div><div class="study-heading"><div><span class="eyebrow">USB-C / Траєкторія встановлення</span><h3>Відстань до стінки та стійки</h3></div><p>До пласкої боковини є <b>1,45 мм</b> від тримача й <b>4,80 мм</b> від компонентів PD. На шляху до посадки тримач проходить повз стійку кришки. Перевірте цей прохід по всій траєкторії на справжньому модулі.</p></div>'+
    '<div class="mount-drawings">'+post+'<div><h3>Коротша стінка біля живлення Mac</h3><p>Від голого гнізда до пластику є <b>5,95 мм</b> після посадки й <b>3,85 мм</b> під час встановлення. Перепаяний та ізольований провід ще не приміряли. Перевірте його при опусканні й вийманні плати без живлення.</p><p><a href="?view=inside#stage">Оглянути гніздо Mac у 3D ↗</a> · <a href="?view=power&amp;mounts=1#stage">Показати тримач USB-C ↗</a></p></div></div>'+
    '<p class="mount-foot"><a href="compare/index.html">Порівняти зі штатним Mac mini ↗</a> · <a href="'+reference+'review-geometry.json">Дані креслень</a> · <a href="downloads/d2.9/fit-validation.json">Звіт про зазори</a></p></section>';
  const mount=mountPage.sectionHtml.replace('D2.8 / Опори плати','D2.9 / Опори плати')
    .replace('стали вужчими: підошва тепер має Ø7 замість Ø8,6 мм.','зберегли від пробного дна D2.8: підошва кожної має Ø7 мм.')
    .replace('У координатах D2.8','У координатах плати')
    .replace(/Кріплення кришки лишилося[^<]+/,'Кутові стійки кришки не переобладнано під ці вставки.')
    .replace('href="#trial-files"','href="#downloads"')
    .replace('d2.8-original.html?view=base','d2.8/?view=base').replace('Подивитися попереднє дно D2.8','Відкрити атлас D2.8 з опорами M2,5');
  return {section:study,mount,sampleLinks};
}
