import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';

export const trialRoute='downloads/d2.8/m25-trial/';
const close = x=>'?view=base&amp;cam=0.18,0.42,0.89,'+x+',-34.35,12,4.8#stage';
export async function trialPage(here,cad,link,sha){
  const source=join(cad,'prototype-d28/m25-trial');
  const read=name=>readFile(join(source,name));
  const [study,style,checks,section,axes]=await Promise.all([
    readFile(join(here,'m25-study.html'),'utf8'),readFile(join(here,'m25.css'),'utf8'),
    read('checks.json').then(JSON.parse),read('mount-section.svg'),read('axes.svg')
  ]);
  assert.equal(checks.physical_status,'NOT TESTED');assert.equal(checks.pilot_diameter_trial_mm,3.2);
  assert.deepEqual(checks.axes,[[-52,-34.35],[47.95,-34.35]]);
  const links=await Promise.all([
    ['board-M25-trial.zip','Комплект для холодної примірки · три STL, схеми та інструкція','trial-kit'],
    ['00-M25-insert-gauge.stl','00 · Калібр для термовставок'],
    ['06-board-M25-trial.stl','06 · Зразок двох опор плати'],
    ['03-base-M25-trial.stl','03 · Повне дно M2,5'],
    ['base-M25-trial.step','Дно M2,5 · STEP'],
    ['base-M25-trial.sc','Дно M2,5 · SolidCraft'],
  ].map(async([name,title,id=''])=>{
    const bytes=await read(name);
    if(!name.endsWith('.zip'))assert.equal(sha(bytes),checks.sha256[name],name);
    return link(trialRoute+name,title,id,bytes);
  }));
  const inlineSvg=bytes=>'data:image/svg+xml;base64,'+bytes.toString('base64');
  const values={MOUNT_AXES:inlineSvg(axes),MOUNT_SECTION:inlineSvg(section),TRIAL_DIR:trialRoute,CLOSE_A:close(-52),CLOSE_B:close(47.95)};
  const sectionHtml=study.replace(/__([A-Z_]+)__/g,(_,k)=>{assert(k in values,k);return values[k];});
  const files='<article class="trial-files" id="trial-files" tabindex="-1"><span class="eyebrow">Дно у в’ювері / M2,5</span>'+
    '<h3>Файли пробного дна під термовставки</h3><p>Фізичну посадку рідних гвинтів і втулок ще не перевірено. Почніть із невеликого калібру.</p>'+
    '<div class="trial-zip">'+links[0]+'</div><ol><li><b>00 — виберіть отвір.</b> Перевірте обидві довжини вставок на Ø3,1 / 3,2 / 3,3 мм. Кількість насічок на крайці калібру позначає колонку.</li>'+
    '<li><b>06 — приміряйте два кріплення.</b> Встановіть втулки без плати та дайте їм охолонути. Перевірте, чи головка притискає кільце, а кінчик гвинта не впирається в глухе дно.</li>'+
    '<li><b>03 — друкуйте дно після примірки.</b> У розміщених тут 06 і 03 отвори Ø3,2 мм. Якщо на калібрі краще підійшов інший Ø, потрібні файли 06 і 03 з цим діаметром.</li></ol>'+
    '<div class="trial-assets">'+links.slice(1).join('')+'</div><p><a href="'+trialRoute+'FIT-FIRST.md">Інструкція до примірки M2,5</a> · <a href="'+trialRoute+'checks.json">Перевірка трьох STL і CAD</a> · <a href="'+trialRoute+'CREDITS.txt">Авторство</a></p></article>';
  return {sectionHtml,files,style};
}
