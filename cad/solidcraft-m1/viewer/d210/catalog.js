import {parts, views, viewKeys, portViews} from '../d29/catalog.js';
export {parts, views, viewKeys, portViews};
export const revision='D2.10';
for(const p of Object.values(parts)) p.source=p.source.replace('D2.9',revision);
for(const v of Object.values(views)) v.code=v.code.replace('D2.9',revision);

const down=pin=>{
  for(const point of [pin.point,pin.pair]) if(point) point[2]=Number((point[2]-1.5).toFixed(3));
};
down(views.overview.pins[0]);
for(const pin of views.inside.pins.filter(p=>p.part!=='trigger'))down(pin);
for(const pin of [...views.board.pins,...views.base.pins,...views.rear.pins.filter(p=>p.part==='ports'),
  ...views.rear.released,...views.rear.moving,...views.rear.seated,...views.rear.separated.slice(0,2)])down(pin);
for(const pin of views.base.pins)pin.point[0]+=2.65; // bearing land, not the empty pilot centre
views.rear.seated[1].point[0]=-49.35;
for(const point of [views.rear.separated[1].point,views.rear.separated[1].pair])point[1]=58.0;
views.rear.pins.find(p=>p.label==='Ethernet').point[2]=21.50;
views.base.pins.push(...[-55,22].map((x,i)=>({part:'chassis',point:[x+.6,31.67,14.6],
  offset:i?[27,18]:[-23,23],label:'Опора '+(i?'D':'C')+' · без різьби'})));

parts.chassis.description='Дно несе дві опори Ø7 мм з пробними отворами Ø3,2 мм під короткі вставки M2,5. Висота посадки над внутрішнім дном — 4,10 мм. Дві інші опори під лапками радіатора мають висоту 6,20 мм і залишаються без різьби.';
parts.rf.description+=' Для порівняння з D2.10 сітку №13 опущено разом із платою на 1,50 мм. №11 і №14 залишено на попередніх місцях.';
parts.panel.description+=' Сім вікон Mac і їхні кишені опущено на 1,50 мм. Окремий вертикальний PD IN лишається на попередній висоті.';
views.overview.text='167 × 109,91 × 33,90 мм без клейких ніжок. Плата Mac, її чотири нижні опори та кришка тепер на 1,50 мм нижчі, ніж у D2.9. Сім отворів на тилу опущено разом із платою; окремий PD IN лишився на місці.';
views.inside.text='До суцільної ділянки дна під найнижчим компонентом Mac — 3,10 мм; від 23 ребер радіатора до перемички кришки — 2,10 мм. Між голим гніздом живлення і стінкою є 5,95 мм після посадки та 3,85 мм під час встановлення. Перепаяного проводу в моделі немає.';
Object.assign(views.base,{title:'Чотири нижчі опори плати',figure:'Дно D2.10 · дві посадки M2,5 і дві опори без різьби',
  text:'Опори A/B під штатні гвинти Mac виступають на 4,10 мм над внутрішнім дном. Між осями — 99,95 мм. Опори C/D під лапками радіатора виступають на 6,20 мм і мають номінальний зазор 0,30 мм до лапок.',
  note:'Пробний отвір Ø3,2 мм завглибшки 4,10 мм лишає 2,40 мм суцільного дна. Випробуйте коротку втулку M2,5 завдовжки 2,5 мм і свій гвинт на зразку 06.'});
views.bottom.text='Корпус без ніжок має висоту 33,90 мм. Для висоти над столом додайте товщину вибраних накладок під навантаженням. Знизу видно прорізи для припливу повітря.';
views.rear.text='Сім гнізд Mac і їхні вікна тепер на 1,50 мм нижчі. Вертикальний USB-C PD IN живиться від окремої плати на дні: його вікно не зсували. Оберіть порт або поверніть панель внутрішнім боком.';
views.rear.note=views.rear.note.replace('D2.9',revision);
views.power.note='Від компонентів PD до стійки кришки у кінцевій посадці — 1,06 мм, на шляху до неї — лише 0,55 мм. Перевірте реальний модуль у русі без живлення. Плати й нижні штифти тримача лишаються на висоті D2.9.';
