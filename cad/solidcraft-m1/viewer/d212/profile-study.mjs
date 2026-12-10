import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';

export async function profileStudy({kit,fit,studies,link}){
  const s=fit.board_supports,posts=s.posts,mm=n=>n.toFixed(2).replace('.',',');
  assert.equal(studies.mount_trial.dimensions.blind_depth_mm,3.7);
  const svg=await readFile(join(kit,'height-comparison.svg'));
  const ref='reference/d2.12/height-comparison.svg',files='downloads/d2.12/';
  const section=`<section id="compact-fit" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="compact-title">
    <div class="study-heading"><div><span class="eyebrow">D2.11 → D2.12 / без клейких ніжок</span><h2 id="compact-title">Ще один міліметр нижче</h2></div>
    <p>Висота корпуса зменшилася з <b>33,90 до ${mm(fit.bare_size_mm[2])} мм</b>. Ширина й глибина не змінилися: 167 × 109,91 мм. Клейкі ніжки обирають окремо.</p></div>
    <figure><a href="${ref}"><img loading="lazy" style="width:100%;height:auto" src="data:image/svg+xml;base64,${svg.toString('base64')}" alt="Суміщені перерізи задніх портів і опори A: D2.11 пунктиром, D2.12 зеленим."></a><figcaption><a href="${ref}">Відкрити креслення D2.11 / D2.12 ↗</a> · <a href="compare/index.html">Порівняти зі штатним Mac mini у спільному масштабі ↗</a></figcaption></figure>
    <div class="mount-drawings"><div><h3>Скільки місця під платою</h3><p>Від суцільного дна до широкої площини плати — <b>${mm(s.bare_pcb_to_floor_mm)} мм</b>, до найнижчої деталі — <b>${mm(s.lowest_to_solid_floor_mm)} мм</b>. Оцінка «близько 4 мм» для штатного корпуса не уточнює, до якої поверхні її вимірювали. Над усіма ${s.fins} ребрами радіатора залишається ${mm(s.fin_to_roof_mm)} мм.</p><p><a href="?view=inside#stage">Оглянути під кришкою ↗</a></p></div>
    <div><h3>Усі вісім портів опущено разом</h3><p>Вікно PD IN і широка частина вікна Ethernet мають спільну середину Z ${mm(fit.ports.pd_and_ethernet_opening_centers_z_mm[0])} мм. Вісь самого гнізда USB-C — Z ${mm(fit.ports.axes_xz_mm.PD[1])} мм. Під Mini‑560 змінили тримач і передній штифт; номінальний зазор — ${mm(fit.power.mini_peg_clearance_mm)} мм.</p><p><a href="?view=rear&amp;port=pd#stage">PD IN зблизька ↗</a> · <a href="?view=power&amp;mounts=1&amp;spread=40#stage">Тримач обох плат ↗</a></p></div></div></section>`;
  const camera=(k)=>{const [x,y]=posts[k].axis_xy_mm;return '?view=base&amp;cam=0.18,0.42,0.89,'+x+','+y+',11.5,4.8#stage';};
  const mount=`<section id="mount-trial" class="antenna-study mount-trial" tabindex="-1" aria-labelledby="mount-title"><div class="study-heading"><div><span class="eyebrow">D2.12 / Дно й опори</span><h2 id="mount-title">Кріплення плати на готовому корпусі</h2></div>
    <p>Опори A/B виступають на <b>${mm(posts.A.height_above_floor_mm)} мм</b> над внутрішнім дном. C/D виступають на <b>${mm(posts.C.height_above_floor_mm)} мм</b>, без різьби, із зазором ${mm(posts.C.gap_to_ring_or_tab_mm)} мм до лапок.</p></div>
    <p>Для A/B використовуйте штатні гвинти та короткі латунні вставки <b>M2,5 × 2,5 мм</b> із зовнішнім Ø3,5 мм. Глухі отвори Ø3,20 мм мають глибину 3,70 мм; під ними 1,80 мм суцільного пластику. Перше складання — на повному знеструмленому корпусі. Переконайтеся, що гвинти притискають кільця до опор.</p>
    <p><a href="${camera('A')}">Наблизити опору A ↗</a> · <a href="${camera('B')}">Наблизити опору B ↗</a> · <a href="?view=base#stage">Усі чотири опори ↗</a></p>
    <p class="mount-foot"><a href="#downloads">Повний комплект 01–04 ↓</a> · <a href="${files}FIT-FIRST.md">Порядок складання ↗</a> · <a href="d2.11/">Попередня D2.11 ↗</a></p></section>`;
  const sampleLinks=(await Promise.all([['00-M25-insert-gauge.stl','00 · Калібр вставки (необов’язково)'],['06-lower-mount-sample.stl','06 · Зразок опор A/B (необов’язково)']].map(([n,t])=>link(files+n,t)))).join('');
  return {section,mount,sampleLinks};
}
