import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';

const camera=(x,y,z)=>'?view=base&amp;cam=0.18,0.42,0.89,'+x+','+y+','+z+',4.8#stage';
export async function lowerStudy({kit,fit,studies,link,alignedStudy}){
  const rev=alignedStudy?'d2.11':'d2.10',ref='reference/'+rev+'/',files='downloads/'+rev+'/';
  assert.equal(studies.mount_trial.dimensions.blind_depth_mm,4.1);
  assert.deepEqual(fit.fin_to_roof_mm,[2.1,2.1]);assert.equal(fit.fin_crests,23);
  if(!alignedStudy){
    assert.equal(fit.power_side_installation.min_post_to_loaded_carrier_mm,.55);
    assert(Math.abs(fit.power_side_installation.seated_PD_to_post_mm-1.0607)<.006);
  }
  const diagram=async(name,alt,caption)=>{
    const bytes=await readFile(join(kit,name+'.svg'));
    return '<figure><a href="'+ref+name+'.svg"><img loading="lazy" src="data:image/svg+xml;base64,'+bytes.toString('base64')+'" alt="'+alt+'"></a><figcaption>'+caption+' <a href="'+ref+name+'.svg">Збільшити креслення ↗</a></figcaption></figure>';
  };
  const [rear,section]=await Promise.all([
    alignedStudy?'':diagram('rear-panel','Суміщені профілі задніх панелей D2.9 і D2.10: сім гнізд Mac опущено відносно нерухомого PD IN.','Сім вікон плати Mac разом із внутрішніми кишенями зміщено на 1,50 мм. Вертикальний USB‑C належить окремому модулю.'),
    diagram('mount-section','Переріз нижчої опори з глухим отвором Ø3,20 мм завглибшки 4,10 мм та пробною короткою вставкою M2,5.','У розрізі показано номінальне положення вставки. Від кінця втулки до дна кишені й від кінця штатного гвинта до дна — різні відстані.'),
  ]);
  const sampleLinks=(await Promise.all([['00-M25-insert-gauge.stl','00 · Калібр посадки M2,5'],['06-lower-mount-sample.stl','06 · Зразок двох нижчих опор A/B']].map(([name,title])=>link(files+name,title)))).join('');
  const study='<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title"><div class="study-heading"><div><span class="eyebrow">D2.9 → D2.10 / Розміри без ніжок</span><h2 id="compact-title">Корпус нижчий на 1,50 мм</h2></div><p>Висота від дна до верху кришки зменшилася з <b>35,40 до 33,90 мм</b>. Ширина й глибина ті самі: 167 × 109,91 мм. Клейкі ніжки обирають окремо.</p></div>'+
    '<div class="mount-drawings">'+rear+'<div><h3>Плата та кришка опустилися разом</h3><p>Під найнижчим компонентом Mac до суцільного дна є <b>3,10 мм</b>. Над кожним із 23 ребер радіатора збережено <b>2,10 мм</b> до перемички кришки. Перевірено 21 повітряний прохід у CAD; температура зібраного корпуса ще не вимірювалася.</p><p><a href="?view=inside#stage">Під кришкою ↗</a> · <a href="?view=rear#stage">Порти в новій панелі ↗</a></p><h3>Окремий тримач живлення</h3><p>До пласкої боковини лишається 1,45 мм від тримача та 4,80 мм від компонентів PD. Біля стійки кришки зазор менший: <b>1,06 мм</b> після посадки та <b>0,55 мм</b> під час встановлення. Від голого гнізда Mac до стінки — 5,95 мм після посадки й 3,85 мм при встановленні; перепаяний провід не змодельовано.</p><p><a href="?view=power&amp;mounts=1&amp;spread=40#stage">Оглянути прохід тримача ↗</a></p></div></div>'+
    '<p class="mount-foot">З нижчим Ethernet перевірте доступ до засувки кабелю: модель пальця виходить до площини столу при товщині ніжок 4,10 мм під навантаженням. Потрібний реальний зазор залежить від штекера й хвату. <a href="compare/index.html">Порівняти зі штатним Mac mini ↗</a> · <a href="d2.9/">Попередня D2.9 ↗</a> · <a href="'+files+'fit-validation.json">Перевірки в CAD</a></p></section>';
  const mount='<section id="mount-trial" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="mount-title"><div class="study-heading"><div><span class="eyebrow">D2.10 / Дно й чотири опори</span><h2 id="mount-title">Дві посадки M2,5 і дві опори без різьби</h2></div><p>Опори A/B біля внутрішнього живлення виступають на <b>4,10 мм</b> над внутрішнім дном (було 5,60 мм). Пара C/D під лапками радіатора — <b>6,20 мм</b> замість 7,70 мм; до лапок збережено зазор 0,30 мм.</p></div>'+
    '<div class="mount-drawings">'+section+'<div><h3>Коротка вставка для першої примірки</h3><p>В опорі Ø7 мм — глухий отвір Ø3,2 мм завглибшки 4,10 мм із суцільним дном завтовшки 2,40 мм. Для зразка 06 виберіть <b>M2,5 завдовжки 2,5 мм</b>. За пробного заглиблення на 0,25 мм під латунню буде 1,35 мм; із втулкою завдовжки 3,5 мм залишилося б лише 0,35 мм.</p><p>Приміряйте рідні гвинти без живлення: виміряйте довжину від головки та переконайтеся, що гвинт притискає кільце, перш ніж кінчик досягне дна. Латунь і гвинти Mac не входять у 3D-модель.</p><p><a href="'+camera(-52,-34.35,11)+'">Наблизити опору A ↗</a> · <a href="'+camera(47.95,-34.35,11)+'">Наблизити опору B ↗</a> · <a href="?view=base#stage">Усі чотири опори ↗</a></p></div></div>'+
    '<p class="mount-foot">Спочатку калібр 00, потім зразок 06 під коротку вставку і лише тоді повне дно 03. <a href="#downloads">Завантажити комплект ↓</a> · <a href="'+files+'FIT-FIRST.md">Порядок примірки ↗</a></p></section>';
  return {section:alignedStudy?await alignedStudy({fit,studies,diagram,files}):study,
    mount:alignedStudy?mount.replace('D2.10 /','D2.11 /').replace('(було 5,60 мм)','(як у D2.10)').replace('замість 7,70 мм','над дном'):mount,sampleLinks};
}
