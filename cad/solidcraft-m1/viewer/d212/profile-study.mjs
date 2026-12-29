import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';

export async function profileStudy({kit,fit,studies,link,channels=false,lips=false}){
  const s=fit.board_supports,posts=s.posts,mm=n=>n.toFixed(2).replace('.',',');
  assert.equal(studies.mount_trial.dimensions.blind_depth_mm,3.7);
  const revision=lips?'D2.15':channels?'D2.13':'D2.12',previous=lips?'D2.13':channels?'D2.12':'D2.11';
  const sheet=lips?'rear-lips.svg':channels?'rear-channels.svg':'height-comparison.svg';
  const svg=await readFile(join(kit,sheet));
  const ref='reference/'+revision.toLowerCase()+'/'+sheet,files='downloads/'+revision.toLowerCase()+'/';
  const section=lips?`<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title">
    <div class="study-heading"><div><span class="eyebrow">D2.13 → D2.15 / Задня панель 02</span><h2 id="compact-title">Бортики із зовнішнього боку</h2></div>
    <p>Бортики обмежують прогин панелі назовні. Вони перекривають по 0,8 мм її країв. Зсередини прибрали додаткові стінки. Зазор між панеллю та бортиками за моделлю становить 0,18 мм.</p></div>
    <div class="mount-drawings"><figure><a href="${ref}"><img width="1000" height="800" src="data:image/svg+xml;base64,${svg.toString('base64')}" alt="Задня панель і перерізи D2.13 та D2.15. Зовнішні бортики виділено бірюзовим."/></a><figcaption><a href="${ref}">Відкрити перерізи у повному розмірі ↗</a></figcaption></figure>
    <div><h3>03 · Суцільний нижній бортик</h3><p>Бортик завдовжки 156,2 мм з’єднує бічні напрямні. Уздовж усієї кромки є скіс, щоб можна було натиснути на засувку Ethernet. З тестовим штекером тут лишається 0,1 мм.</p>
    <h3>04 · Кругла виїмка над аудіопортом</h3><p>У верхньому бортику одна виїмка радіусом 4,8 мм. Її центр збігається з віссю гнізда. У моделі проходить корпус штекера Ø9,1 мм. Ширший корпус Ø11,4 мм упирається в кришку.</p>
    <p>Посадку, хід засувки та прогин після друку ще не перевірено.</p>
    <div class="mount-actions"><a id="channel-closeup" href="?view=base&amp;cam=0.25,-0.62,0.74,-58,57,9,4.5#stage">Нижній бортик у 3D ↗</a><a id="lid-channel" href="?view=overview&amp;part=lid&amp;solo=1&amp;cam=0.08,0.87,-0.48,41.3,58,33.8,5#stage">Виїмка у 3D ↗</a><a href="?view=rear&amp;spread=100#stage">Підняти панель ↗</a><a id="audio-closeup" href="?view=rear&amp;port=audio#stage">Аудіопорт зблизька ↗</a></div>
    <p class="mount-foot"><a href="d2.13/?view=rear#stage">Тил D2.13 ↗</a> · <a href="#downloads">Комплект D2.15 ↓</a></p></div></div></section>`:channels?`<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title">
    <div class="study-heading"><div><span class="eyebrow">D2.12 → D2.13 / Задня панель 02</span><h2 id="compact-title">Як пази утримують панель</h2></div>
    <p>У D2.12 середина панелі стоїть на плоскій полиці. У D2.13 бортики з обох боків обмежують рух уперед і назад. Розміри деталей та положення портів збережено.</p></div>
    <div class="mount-drawings"><figure><a href="${ref}"><img width="1000" height="780" src="data:image/svg+xml;base64,${svg.toString('base64')}" alt="Переріз по центру задньої панелі. Зеленим позначено нові бортики основи та кришки."/></a><figcaption><a href="${ref}">Відкрити переріз у повному розмірі ↗</a></figcaption></figure>
    <div><h3>03 · Основа</h3><p>Нижній край товщиною 2,40 мм входить у паз шириною 2,76 мм на глибину 2,10 мм. Фаски допомагають вставити панель згори. Під засувкою Ethernet є місце для пальця.</p>
    <h3>04 · Верхня кришка</h3><p>Верхній паз шириною 2,96 мм охоплює панель на 1,60 мм. Біля аудіороз’єму й антени бортики перериваються.</p>
    <p><b>По 0,18 мм з кожного боку</b> на прямих ділянках за CAD. Фактичний люфт і прогин після друку ще не виміряно.</p>
    <div class="mount-actions"><a id="channel-closeup" href="?view=base&amp;cam=0.46,-0.48,0.75,-49,56,9.5,4.5#stage">Нижній паз у 3D ↗</a><a id="lid-channel" href="?view=overview&amp;part=lid&amp;solo=1&amp;cam=-0.32,-0.65,-0.69,31,56,33.5,4.5#stage">Верхній паз у 3D ↗</a><a href="?view=rear&amp;spread=100#stage">Знята панель ↗</a></div>
    <p class="mount-foot"><a href="d2.12/?view=rear#stage">Тил D2.12 ↗</a> · <a href="#downloads">Комплект D2.13 ↓</a></p></div></div></section>`:`<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title">
    <div class="study-heading"><div><span class="eyebrow">D2.11 → D2.12 / без клейких ніжок</span><h2 id="compact-title">Ще один міліметр нижче</h2></div>
    <p>Висота корпуса зменшилася з <b>33,90 до ${mm(fit.bare_size_mm[2])} мм</b>. Ширина й глибина не змінилися: 167 × 109,91 мм. Клейкі ніжки обирають окремо.</p></div>
    <figure><a href="${ref}"><img loading="lazy" style="width:100%;height:auto" src="data:image/svg+xml;base64,${svg.toString('base64')}" alt="Суміщені перерізи задніх портів і опори A: D2.11 пунктиром, D2.12 зеленим."></a><figcaption><a href="${ref}">Відкрити креслення D2.11 / D2.12 ↗</a> · <a href="compare/index.html">Порівняти зі штатним Mac mini у спільному масштабі ↗</a></figcaption></figure>
    <div class="mount-drawings"><div><h3>Скільки місця під платою</h3><p>Від суцільного дна до широкої площини плати — <b>${mm(s.bare_pcb_to_floor_mm)} мм</b>, до найнижчої деталі — <b>${mm(s.lowest_to_solid_floor_mm)} мм</b>. Оцінка «близько 4 мм» для штатного корпуса не уточнює, до якої поверхні її вимірювали. Над усіма ${s.fins} ребрами радіатора залишається ${mm(s.fin_to_roof_mm)} мм.</p><p><a href="?view=inside#stage">Оглянути під кришкою ↗</a></p></div>
    <div><h3>Усі вісім портів опущено разом</h3><p>Вікно PD IN і широка частина вікна Ethernet мають спільну середину Z ${mm(fit.ports.pd_and_ethernet_opening_centers_z_mm[0])} мм. Вісь самого гнізда USB-C — Z ${mm(fit.ports.axes_xz_mm.PD[1])} мм. Під Mini‑560 змінили тримач і передній штифт; номінальний зазор — ${mm(fit.power.mini_peg_clearance_mm)} мм.</p><p><a href="?view=rear&amp;port=pd#stage">PD IN зблизька ↗</a> · <a href="?view=power&amp;mounts=1&amp;spread=40#stage">Тримач обох плат ↗</a></p></div></div></section>`;
  const camera=(k)=>{const [x,y]=posts[k].axis_xy_mm;return '?view=base&amp;cam=0.18,0.42,0.89,'+x+','+y+',11.5,4.8#stage';};
  const mount=`<section id="mount-trial" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="mount-title"><div class="study-heading"><div><span class="eyebrow">${revision} / Дно й опори</span><h2 id="mount-title">Кріплення плати на готовому корпусі</h2></div>
    <p>Опори A/B виступають на <b>${mm(posts.A.height_above_floor_mm)} мм</b> над внутрішнім дном. C/D виступають на <b>${mm(posts.C.height_above_floor_mm)} мм</b>, без різьби, із зазором ${mm(posts.C.gap_to_ring_or_tab_mm)} мм до лапок.</p></div>
    <p>Для A/B використовуйте штатні гвинти та короткі латунні вставки <b>M2,5 × 2,5 мм</b> із зовнішнім Ø3,5 мм. Глухі отвори Ø3,20 мм мають глибину 3,70 мм; під ними 1,80 мм суцільного пластику. Перше складання — на повному знеструмленому корпусі. Переконайтеся, що гвинти притискають кільця до опор.</p>
    <p><a href="${camera('A')}">Наблизити опору A ↗</a> · <a href="${camera('B')}">Наблизити опору B ↗</a> · <a href="?view=base#stage">Усі чотири опори ↗</a></p>
    <p class="mount-foot"><a href="#downloads">Повний комплект 01–04 ↓</a> · <a href="${files}FIT-FIRST.md">Порядок складання ↗</a> · <a href="${previous.toLowerCase()}/">Попередня ${previous} ↗</a></p></section>`;
  const sampleLinks=(await Promise.all([['00-M25-insert-gauge.stl','00 · Калібр вставки (необов’язково)'],['06-lower-mount-sample.stl','06 · Зразок опор A/B (необов’язково)']].map(([n,t])=>link(files+n,t)))).join('');
  return {section,mount,sampleLinks};
}
