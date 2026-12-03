import {createHash} from 'node:crypto';

// Trace the actual coplanar bed-contact faces of the released, print-oriented STL.
// Shared triangle edges cancel, leaving its outer perimeter and the eight apertures.
export function printFace(stl,record){
  if(record.rotation_xyz_deg.join(',')!=='-90,0,0'||record.sha256!==createHash('sha256').update(stl).digest('hex'))throw Error('Unverified exterior-down STL');
  const n=stl.readUInt32LE(80);if(stl.length!==84+n*50)throw Error('Expected a binary STL');
  const edges=new Map(),xy=new Map();let loX=Infinity,loY=Infinity,hiX=-Infinity,hiY=-Infinity;
  for(let t=0;t<n;t++){
    const at=84+t*50+12,pts=[0,1,2].map(i=>[0,1,2].map(d=>stl.readFloatLE(at+i*12+d*4)));
    if(pts.some(p=>Math.abs(p[2])>.0002))continue;
    const ids=pts.map(([x,y])=>{const a=+x.toFixed(3),b=+(-y).toFixed(3),k=a+','+b;xy.set(k,[a,b]);loX=Math.min(loX,a);hiX=Math.max(hiX,a);loY=Math.min(loY,b);hiY=Math.max(hiY,b);return k;});
    for(let i=0;i<3;i++){const a=ids[i],b=ids[(i+1)%3];if(a===b)continue;const k=[a,b].sort().join(':');if(!edges.delete(k))edges.set(k,[a,b]);}
  }
  const next=new Map(edges.values()),loops=[];
  if(next.size!==edges.size)throw Error('Ambiguous STL face boundary');
  while(next.size){const start=next.keys().next().value;let k=start,path='M';do{
    if(!next.has(k))throw Error('Open STL face boundary');
    path+=xy.get(k).join(' ')+' ';const prior=k;k=next.get(k);next.delete(prior);
  }while(k!==start);loops.push(path+'Z');}
  if(loops.length!==9)throw Error('Expected one contact perimeter and eight port openings; found '+loops.length);
  return '<svg class="print-footprint" role="img" aria-label="Відбиток зовнішньої площини на столі, вісім окремих отворів" data-stl-sha="'+record.sha256+'" viewBox="'+[loX-2,loY-2,hiX-loX+4,hiY-loY+4].join(' ')+'"><path fill="#42594d" fill-rule="evenodd" d="'+loops.join(' ')+'"/></svg>';
}

export function antennaStudy(svg){
  const root=svg.trim().match(/^<svg\b([^>]*)>([\s\S]*)<\/svg>$/);
  if(!root||/<(?:script|image|foreignObject|a)\b|\b(?:href|on\w+)\s*=/i.test(svg))throw Error('Expected self-contained vector antenna outlines');
  const body=root[2].replace(/<(title|desc)\b[^>]*>[\s\S]*?<\/\1>/g,'').trim();
  const panels=[['a','А. Компактний вузол: чорні накладки та вушко з отвором'],['b','Б. Видовжений вузол: зворотний бік, кінцевий відгин та вихід кабелю']];
  const cards=panels.map(([id,label])=>{
    const crop=root[1].match(new RegExp('data-panel-'+id+'="([\\d .-]+)"'))?.[1];
    if(!crop||crop.trim().split(/\s+/).length!==4)throw Error('Missing SVG crop for antenna '+id);
    return '<svg data-antenna="'+id+'" viewBox="'+crop+'" role="img" aria-label="'+label+'"><use href="#owner-antenna-outlines"/></svg>';
  });
  return '<svg class="antenna-defs" aria-hidden="true" focusable="false"><defs><g id="owner-antenna-outlines" font-family="system-ui, Segoe UI, Arial, sans-serif">'+body+'</g></defs></svg><div class="antenna-panels">'+cards.join('')+'</div>';
}
