import {views,parts,viewKeys,portViews} from '../d211/catalog.js';
export {views,parts,viewKeys,portViews};
export const revision='D2.12';
for(const p of Object.values(parts))p.source=p.source.replace('D2.11',revision);
for(const v of Object.values(views))v.code=v.code.replace('D2.11',revision);

// Power pins already use their D2.12 triangle anchors and service datum.
// The panel shelf and the underside of the enclosure stay at the old height.
for(const pin of [views.overview.pins[0],views.overview.pins[1],...views.inside.pins.filter(p=>p.part!=='trigger'),
  ...views.board.pins,...views.base.pins,...views.rear.pins.filter(p=>p.part==='ports'),...views.rear.released,
  ...views.rear.moving,...views.rear.seated,...views.rear.separated.slice(0,2)]){
  for(const point of [pin.point,pin.pair])if(point)point[2]=Number((point[2]-1).toFixed(3));
}
parts.chassis.description='A/B: дві опори Ø7 мм заввишки 3,10 мм із глухими отворами для коротких вставок M2,5. C/D: опори без різьби заввишки 5,20 мм. Передня стінка без отвору для кнопки.';
parts.panel.description='Вісім вікон і кишень опущено разом із гніздами на 1,00 мм відносно D2.11. Панель входить у бічні пази й утримується кришкою.';
parts.saddle.description='Узгоджений тримач CMTPD і Mini‑560. Посадки обох плат нижчі на 1,00 мм; під Mini‑560 зроблено вибірку, а передній штифт у дні вкорочено. Зазор біля штифта — 0,59 мм.';
parts.socket.description='Вертикальний USB‑C на модулі CMTPD: вісь металевого гнізда Z 20,14 мм. Середина видимого вікна PD IN та середина широкого отвору Ethernet — Z 20,04 мм.';
parts.rf.description='Три необов’язкові референсні антени. №13 і №14 опущено на 1,00 мм відносно D2.11, №11 лишилася на місці. У №13 зберігається перетин вихідних сіток біля кріплення; положення реальної антени не підтверджено.';
views.overview.text='167 × 109,91 × 32,90 мм без ніжок. Чотири опори, плата Mac, обидва модулі живлення та кришка на 1,00 мм нижчі, ніж у D2.11. Усі вісім портів опущено разом із гніздами.';
views.inside.text='Між голою платою й суцільним дном — 5,50 мм; під найнижчим компонентом — 2,10 мм. Над 23 ребрами радіатора залишилося 2,10 мм. Біля гнізда внутрішнього живлення є 5,95 мм після посадки й 3,85 мм під час встановлення.';
Object.assign(views.base,{figure:'Дно D2.12 · чотири опори плати',
  text:'A/B виступають на 3,10 мм від внутрішнього дна; відстань між осями — 99,95 мм. Опори C/D мають висоту 5,20 мм і залишають 0,30 мм до лапок.',
  note:'В обох опорах A/B — отвір Ø3,20 мм завглибшки 3,70 мм із суцільним дном 1,80 мм. Використовуйте короткі вставки M2,5 завдовжки 2,5 мм. На готовій деталі перевірте, що штатний гвинт притискає кільце, не впираючись у дно.'});
views.bottom.text='Корпус заввишки 32,90 мм без ніжок. До висоти на столі додайте товщину вибраних клейких ніжок під навантаженням.';
views.rear.text='Усі вісім вікон на 1,00 мм нижчі, ніж у D2.11. Середини PD IN і широкого отвору Ethernet обидві на Z 20,04 мм; нижній виріз засувки не входить у цей розмір.';
views.rear.note='Від’єднайте кабелі, зніміть кришку, вийміть тримач і плату Mac. Потім піднімайте панель вертикально. Деталі 01–04 для примірки входять у повний комплект D2.12.';
views.power.text='Дві плати та гніздо USB-C опущені на 1,00 мм. Вибірка в тримачі та вкорочений штифт дають 0,59 мм зазору під Mini‑560; обидва краї плати спираються на посадки.';
