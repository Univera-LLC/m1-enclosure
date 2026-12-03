"""Two-dimensional sections of the registered D2.11 printable STLs and source CAD gauges."""
from check_fit import BASE,PANEL,LID,SADDLE,frozen,old_print,printed,q,face_rows


def svg(title,desc,content,height):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" lang="uk" role="img" aria-labelledby="t d" viewBox="0 0 1000 {height}">
<title id="t">{title}</title><desc id="d">{desc}</desc><style>text{{font-family:system-ui,sans-serif;fill:#173e36}}.title{{font-weight:700;font-size:26px}}.body{{font-size:16px}}.sub{{font-size:14px;fill:#496962}}.guide{{stroke:#467d73;stroke-width:1.15;stroke-dasharray:4 4}}.line{{stroke:#587d72;fill:none}}</style>
<rect width="1000" height="{height}" rx="14" fill="#f8faf6"/>{content}</svg>
'''


def path(polys,trans):
    return ' '.join('M'+' L'.join(f'{u:.3f},{v:.3f}' for u,v in (trans(x,y) for x,y in p))+' Z' for p in polys)


def label(x,y,value,cls='body',anchor='start'):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{value}</text>'


def drawn(contours,trans,fill,stroke,extra=''):
    return f'<path d="{path(contours,trans)}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="1.4" {extra}/>'


def rear_plate(panel,previous,a):
    face=lambda m:[p*[1,-1] for p in m.rotate([90,0,0]).slice(a['face_section_y_mm']).to_polygons()]
    trans=lambda x,z:(64+(x+86.1)*5.45,260-(z-8.7)*5.45)
    fig=label(52,47,'PD IN та Ethernet: вирівняно видимі центри','title')+label(52,76,'Зовнішня маска з двох файлів для друку • Y = 57,325 мм • однаковий масштаб','sub')
    new,old=face(panel),face(previous)
    fig+=drawn(new,trans,'#dbece3','#156653')+drawn(old,trans,'none','#ad542b','stroke-dasharray="5 4"')
    for x,s in [(-79.925,'PD IN'),(-64.65,'Ethernet'),(-33.7,'TB'),(-19.05,'TB'),(-1.525,'HDMI'),(32.70,'USB-A'),(49.90,'USB-A')]:
        fig+=label(round(trans(x,8.7)[0],1),285,s,'sub','middle')
    fig+=label(758,311,'3,5 мм','sub','middle')
    fig+=label(52,349,'Збільшено: широкий вхід Ethernet без нижньої засувки','body')
    big=lambda x,z:(105+(x+83)*10.8,490-(z-14)*10.8)
    n,pr=face_rows(panel),face_rows(previous)
    fig+=drawn([n['PD'],n['RJ']],big,'#dbece3','#156653')
    fig+=drawn([pr['PD'],pr['RJ']],big,'none','#ad542b','stroke-dasharray="4 3"')
    level=a['revisions']['D2.11']['pd_mouth_center_z_mm'];_,y=big(0,level)
    fig+=f'<path d="M83 {y:.2f}H398" class="guide"/>'
    fig+=label(426,388,'Спільна вісь видимих вікон: Z = 21,04 мм')+label(426,417,'D2.10: PD був на 1,06 мм вище. D2.11: різниця 0,00 мм.')
    fig+=label(426,448,'Висота вікон різна: PD 8,87 мм; Ethernet 9,16 мм.','sub')+label(426,471,'Відповідні краї відрізняються на 0,145 мм.','sub')
    fig+=label(52,526,'Зелений — D2.11; штриховий — D2.10. Вісь роз’єму PD: Z = 21,14 мм.','sub')
    return svg('Задня панель D2.10 і D2.11','Фактичні контури двох STL. Видимий центр PD опущено на 1,06 мм до середини широкого отвору Ethernet. Засувку не включено.',fig,550)


def power_mount(out,rows,cad):
    case={n:printed(out/'print'/n,rows[n]) for n in (BASE,LID,SADDLE)}
    old={n:old_print(n) for n in (LID,SADDLE)}
    gauges={}
    for k in ('boards','socket','socket_insert'):
        gauges.update(q.objects(out/'geometry'/(k+'.glb'),cad['groups'][k]))
    palette={BASE:('#d7e6dd','#577a62'),LID:('#c5d4ec','#385b86'),SADDLE:('#efd6a5','#8e6928'),
        'D2_CMTPD_FR4_GAUGE':('#54ab91','#20694f'),'D2_MINI560_FR4_GAUGE':('#54ab91','#20694f'),
        'D2_USB_C_SHELL_GAUGE':('#b1b9bf','#48545d'),'D24_PD_DIELECTRIC_TONGUE':('#cda2ac','#884e60')}
    def yz(body):return [p[:,[1,0]] for p in body.rotate([0,90,0]).slice(77.5).to_polygons()]
    def xz(body):return [p*[1,-1] for p in body.rotate([90,0,0]).slice(54.90).to_polygons()]
    def section(p,x0,z0,x1,z1,convert):
        low,high=[-89.51,-34.,5.99],[0.,57.95,39.91]
        if convert is yz:low[1],high[1]=x0,x1
        else:low[0],high[0]=x0,x1
        low[2],high[2]=z0,z1
        region=q.box(low,high)
        return convert(p^region)
    fig=label(48,45,'Що змінилось у кріпленні живлення','title')
    fig+=label(48,75,'Перерізи друкованих основи, тримача й кришки та CAD-моделей модулів; розміри в мм.','sub')
    fig+=label(52,115,'Збоку крізь обидві плати: X = −77,50')+label(697,115,'Крізь гніздо: Y = 54,90')
    left=lambda y,z:(72+(y+34)*6.3,388-(z-6)*6.3)
    # The right inset uses one scale on both axes to preserve the bent keeper profiles.
    right=lambda x,z:(727+(x+87)*8.2,388-(z-8)*8.2)
    for convert,proj,coords in [(yz,left,(-34.,6.,57.5,39.9)),(xz,right,(-87.,8.,-73.,38.5))]:
        for n,b in {**case,**gauges}.items():
            polys=section(b,*coords,convert)
            if polys:fig+=drawn(polys,proj,*palette[n])
        # Only the two plastics that actually changed; all coordinates remain registered.
        for n,b in old.items():
            polys=section(b,*coords,convert)
            if polys:fig+=drawn(polys,proj,'none','#a85c36','stroke-dasharray="4 3" opacity=".82"')
    fig+=label(112,169,'Mini-560','sub')+label(388,169,'CMTPD','sub')
    fig+=label(48,434,'Зелений — плати; охра — тримач 01; синій — кришка 04; сірий — метал USB-C.','sub')
    fig+=label(48,462,'Штриховий контур — попередні тримач і кришка D2.10. Основа 03 не змінювалася.','sub')
    fig+=label(48,496,'Нижня частина тримача: та сама форма від Z = 8,40 до 11,15 мм.')
    fig+=label(48,523,'Посадки обох плат і гнізда нижчі на 1,06 мм; верхні упори кришки подовжено.')
    fig+=label(48,552,'Кабелі, припій і фізична посадка не перевірялися. Геометрію модулів подано як наближення.','sub')
    return svg('Тримач живлення та верхні упори D2.11','Компоновка з CAD і STL. Кришка та тримач змінені навколо нижчих модулів; нижня опорна частина тримача не зрушувалася.',fig,578)


def drawings(out):
    fit=q.read(out/'fit-validation.json');cad=q.read(out/'cad-validation.json');rows=q.read(out/'print/stl-checks.json')['parts']
    assert fit['status']=='passed' and fit['revision']==cad['revision']=='D2.11'
    assert q.sha(out/'print'/BASE)==q.sha(frozen(BASE)) and fit['heat_set_post_sections']['print_03'][0]['pocket_depth_mm']==4.1
    panel=printed(out/'print'/PANEL,rows[PANEL])
    # The base and sample are the same bytes. Keep their checked D2.10 section, updating the revision label.
    mounts=frozen('mount-section.svg',kind='reference').read_text(encoding='utf8').replace('D2.10','D2.11')
    return {'rear-panel.svg':rear_plate(panel,old_print(PANEL),fit['pd_alignment']),'mount-section.svg':mounts,
            'power-mount.svg':power_mount(out,rows,cad)}
