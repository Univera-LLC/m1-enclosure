"""Draw the two 2D fit sheets from sections of the registered print meshes (mm)."""
from check_fit import BASE, PANEL, old_file, printed, q


def drawings(out):
    ledger = q.read(out/'print/stl-checks.json')
    fit = q.read(out/'fit-validation.json')
    before = q.read(old_file('downloads/d2.9/stl-checks.json'))
    panels = [printed(old_file('downloads/d2.9/'+PANEL),before['parts'][PANEL]),
              printed(out/'print'/PANEL,ledger['parts'][PANEL])]
    def contour(panel):
        loops = panel.rotate([90,0,0]).slice(57.325).to_polygons()
        assert len(loops) == 9
        return ' '.join('M'+' L'.join(f'{62+(x+88)*5.18:.2f},{318-(-nz-8.7)*5.18:.2f}' for x,nz in loop)+' Z' for loop in loops)
    old, new = map(contour,panels)
    labels = {'A1':'USB-A','A2':'USB-A','HDMI':'HDMI','RJ':'Ethernet','TB1':'TB','TB2':'TB','audio':'3,5 мм','PD':'PD IN'}
    ports = fit['rear_ports']['ports']
    annotations = ''.join(f'<text x="{62+(v["axis_xz_mm"][0]+88)*5.18:.2f}" y="{363 if k=="audio" else 340}" text-anchor="middle">{labels[k]}</text>'
                          for k,v in ports.items())
    head = '<svg xmlns="http://www.w3.org/2000/svg" lang="uk" role="img" aria-labelledby="t d" '
    style = '<style>text{font-family:system-ui,sans-serif;fill:#183d39}.title{font-size:27px;font-weight:700}.muted{fill:#4a6661}.small{font-size:15px}</style>'
    panel_svg = f'''{head}viewBox="0 0 1000 415"><title id="t">Задня панель D2.9 і D2.10</title>
<desc id="d">Перерізи двох STL в одному масштабі. Сім портів Mac опустилися на 1,50 мм; отвір USB-C PD і нижня кромка збігаються.</desc>{style}
<rect width="1000" height="415" rx="16" fill="#f8faf6"/><text x="62" y="48" class="title">Задня панель: що опустилося на 1,50 мм</text>
<text x="62" y="79" class="muted">Переріз зовнішньої маски з обох файлів для друку · Y = 57,325 мм</text>
<path d="M62 108h42" stroke="#a34f29" stroke-width="2" stroke-dasharray="5 3"/><text x="115" y="114">D2.9</text>
<path d="M210 108h42" stroke="#0b6855" stroke-width="2"/><text x="263" y="114">D2.10</text>
<path d="{new}" fill="#dbece3" fill-rule="evenodd"/><path d="{old}" fill="none" stroke="#a34f29" stroke-width="2" stroke-dasharray="5 3"/>
<path d="{new}" fill="none" stroke="#0b6855" stroke-width="1.5"/><g class="small">{annotations}</g>
<text x="62" y="391" class="muted">USB-C PD має незалежний тримач: його отвір та нижня кромка панелі залишилися на місці.</text></svg>
'''
    a,b = fit['heat_set_post_sections']['print_03']
    assert all(r['plastic_under_mm']==2.4 and r['pocket_depth_mm']==4.1 for r in (a,b))
    base = printed(out/'print'/BASE,ledger['parts'][BASE])
    x0,y0 = a['axis_xy_mm']
    crop = base ^ q.box([x0-5,y0-1,5.9],[x0+5,y0+1,12.7])
    loops = crop.rotate([90,0,0]).slice(y0).to_polygons()
    assert len(loops)==1
    section = ' '.join('M'+' L'.join(f'{x-x0:.4f},{-nz-6:.4f}' for x,nz in loop)+' Z' for loop in loops)
    # Section through a pilot axis, in mm: seat at 12.50, blind end at 8.40, outside at 6.00.
    # The brass silhouette is separately labelled as a trial, not a solid in the released STL.
    depth, floor = a['pocket_depth_mm'], a['plastic_under_mm']
    anti = fit['board_supports']['stations'][2]
    mount_svg = f'''{head}viewBox="0 0 960 462"><title id="t">Переріз опори M2.5 у D2.10</title>
<desc id="d">Стінка й дно перевірені на STL. Латунь показана умовно: при заглибленні на 0,25 мм під короткою вставкою лишається 1,35 мм.</desc>{style}
<rect width="960" height="462" rx="16" fill="#f8faf6"/><text x="43" y="47" class="title">Опори A і B · глухий отвір під M2.5</text>
<text x="43" y="77" class="muted">Осьовий переріз · розміри в міліметрах · крок між центрами 99,95</text>
<g transform="translate(210 349) scale(32 -32)">
<path d="{section}" fill="#b3d4c7" stroke="#225e50" stroke-width=".045"/>
<g fill="#e6bd78" stroke="#986419" stroke-width=".045" stroke-dasharray=".12 .08"><path d="M-1.75 6.25h.55v-2.5h-.55zM1.2 6.25h.55v-2.5H1.2z"/></g>
<path d="M0 -.25V7.05" stroke="#617975" stroke-width=".033" stroke-dasharray=".13 .11"/></g>
<path d="M323 141H395M268 149H395M268 229H395M265 272H395M370 347H395" fill="none" stroke="#658079"/>
<g font-size="17"><text x="410" y="140">Посадкова площина над підлогою: {depth:.2f} мм</text>
<text x="410" y="169">Верх вставки: на 0,25 мм нижче площини (припущення)</text>
<text x="410" y="225">Коротка вставка: Ø3,50 × 2,50 мм (каталог)</text>
<text x="410" y="254">Під латунню: 1,35 мм; запас під гвинтом треба виміряти</text>
<text x="410" y="281">Дно глухого отвору Ø3,20 мм</text>
<text x="410" y="348">Суцільна підлога під отвором: {floor:.2f} мм</text></g>
<text x="43" y="403" class="muted">Дві опори без різьби: висота {anti['height_above_floor_mm']:.2f} мм; до вушок радіатора — {anti['gap_mm']:.2f} мм.</text>
<text x="43" y="434" class="small">Зелений — пластик основи. Латунь показано умовно. Гвинт не моделювали: приміряйте його на зразку 06.</text></svg>
'''
    return {'rear-panel.svg':panel_svg,'mount-section.svg':mount_svg}
