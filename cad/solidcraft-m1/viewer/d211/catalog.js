import {views,parts,viewKeys,portViews} from '../d210/catalog.js';
export {views,parts,viewKeys,portViews};
export const revision='D2.11';
for(const p of Object.values(parts))p.source=p.source.replace('D2.10',revision);
for(const v of Object.values(views))v.code=v.code.replace('D2.10',revision);
const mm=x=>x.toFixed(2).replace('.',',');
const {anchors,post}=__PD_REVIEW__;
for(const [pin,key] of [[views.inside.pins[2],'inside_pd'],[views.power.pins[0],'pd'],[views.power.pins[1],'buck'],[views.power.pins[2],'saddle'],
  [views.power.sectionPins[0],'retainer'],[views.power.sectionPins[1],'saddle_side'],[views.power.sectionPins[2],'floor']]){
  const actual=anchors[key];
  if(pin.part!==actual.part)throw Error('Power label datum differs: '+key);
  pin.point=actual.local_xyz_mm;
}
views.overview.text='167 × 109,91 × 33,90 мм без ніжок, як у D2.10. Вертикальний вхід живлення тепер на 1,06 мм нижчий. Середини видимих отворів PD IN та основної частини Ethernet — на одній висоті.';
parts.panel.description=parts.panel.description.replace(/ Сім вікон Mac[\s\S]+$/,' Від D2.10 сім вікон Mac зберегли положення; отвір, кишеню та вхід для PD перероблено під нижчу посадку.');
parts.saddle.description='Опорні майданчики й нижнє поздовжнє ребро тримача спираються на дно корпуса. Два штифти задають положення тримача й обмежують його бічне зміщення. Посадки обох плат, упори гнізда та обмежувачі кришки змінено під нову висоту. Вийміть тримач перед зняттям панелі.';
parts.socket.description='Вертикальне гніздо живлення на платі CMTPD. В D2.11 корпус і язичок USB-C опущено на 1,06 мм. Середина вікна в панелі збігається з серединою широкої частини Ethernet; два горизонтальні USB-C — це порти Mac.';
views.base.figure='Дно D2.11 · посадки M2,5 та опори без різьби';
views.rear.text='Центр видимого отвору PD IN та центр широкого отвору Ethernet — Z 21,04 мм. Вузький нижній виріз засувки Ethernet не входить у цей розмір. Через різну висоту отворів їхні верхні та нижні краї відрізняються приблизно на 0,15 мм.';
views.rear.note=views.rear.note.replace('D2.10',revision);
views.power.text='Плати CMTPD і Mini‑560, їхні компоненти й саме гніздо PD опущено на 1,06 мм. Нові посадки тримача й обмежувачі кришки утримують їх нижче; штифти в дні та основа тримача залишилися на попередній висоті.';
views.power.note='Від компонентів PD до стійки кришки — '+mm(post.seated_PD_to_post_mm)+' мм після посадки та '+mm(post.min_post_to_loaded_carrier_mm)+' мм у найвужчій точці руху. Пересуньте повзунок, щоб оглянути виймання. Стійкість гнізда та посадку власного кабелю перевірте без живлення.';
views.pcb.note+=' Це окрема історична плата PCB v1. Її не опускали разом із двома комерційними модулями.';
