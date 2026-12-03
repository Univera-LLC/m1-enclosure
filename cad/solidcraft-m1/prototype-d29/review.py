"""Dimensioned 2D comparison from the read-back CAD meshes; no 3D renderer or browser."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from string import Template

import manifold3d as mf
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = ROOT / 'cad/solidcraft-m1/viewer/d28/m25-evidence'
TO_MM = np.array([[1000, 0, 0, 0], [0, 0, -1000, 0], [0, 1000, 0, 0], [0, 0, 0, 1]])
STATIONS = [-30, -14, 29, 52]


def load(file):
    scene = tm.load_scene(file, process=False)
    meshes = {}
    for node in scene.graph.nodes_geometry:
        transform, geo = scene.graph[node]
        m = scene.geometry[geo].copy()
        m.apply_transform(TO_MM @ transform)
        meshes[node] = m
    return meshes


def sole(meshes, fragment):
    hits = [m for n, m in meshes.items() if fragment in n]
    if len(hits) != 1:
        raise ValueError(f'{fragment!r} identifies {len(hits)} meshes')
    return hits[0]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def loops(mesh):
    """Union upward-facing triangle footprints in XY using a 2D polygon boolean."""
    triangles = mesh.vertices[mesh.faces][:, :, :2]
    a, b = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    area = a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]
    return mf.CrossSection(triangles[area > 1e-9], mf.FillRule.Positive).simplify(.012).to_polygons()


def area(p):
    return np.abs(p[:, 0] @ np.roll(p[:, 1], 1) - p[:, 1] @ np.roll(p[:, 0], 1))/2


def station_x(contour, y):
    points = []
    for p in contour:
        a, b = p, np.roll(p, -1, axis=0)
        active = (np.minimum(a[:, 1], b[:, 1]) <= y) & (np.maximum(a[:, 1], b[:, 1]) > y)
        a, b = a[active], b[active]
        points.extend(a[:, 0] + (b[:, 0]-a[:, 0])*(y-a[:, 1])/(b[:, 1]-a[:, 1]))
    return min(points) if points else None


def intersections(mesh, axis, sample):
    """Intersect a line perpendicular to a face with actual model triangles."""
    i, j = [k for k in range(3) if k != axis]
    a, b, c = mesh.triangles.transpose(1, 0, 2)
    b, c = b-a, c-a
    det = b[:, i]*c[:, j]-b[:, j]*c[:, i]
    keep = abs(det) > 1e-9
    a,b,c,det = a[keep],b[keep],c[keep],det[keep]
    di, dj = sample[0]-a[:, i], sample[1]-a[:, j]
    u, v = (di*c[:, j]-dj*c[:, i])/det, (b[:, i]*dj-b[:, j]*di)/det
    keep = (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
    return np.unique(np.round((a[:, axis]+u*b[:, axis]+v*c[:, axis])[keep], 4))


def planes(mesh):
    side = intersections(mesh, 0, (-14.2, 20.1))
    front = intersections(mesh, 1, (-14.25, 20.1))
    if not (abs((side[1]-side[0])-2.4)<.02 and abs((front[1]-front[0])-2.4)<.02):
        raise ValueError('flat 2.4 mm walls not found at the registered gauge locations')
    return side[1], front[1]


def uk(x, decimals=2):
    return f'{float(x):.{decimals}f}'.rstrip('0').rstrip('.').replace('.', ',').replace('-', '−')


def ring_paths(polygons, transform):
    return ' '.join('M'+' L'.join(f'{u:.2f} {v:.2f}' for u,v in map(transform, p))+'Z' for p in polygons)


def calc(cad):
    raw = cad/'cad-validation.json'
    report = json.loads(raw.read_bytes())
    assert report['revision'].startswith('D2.9')
    model = OLD/'assembly.glb'
    orig = load(model)
    candidate = {}
    groups = ['base', 'saddle', 'boards', 'population', 'socket', 'lid', 'panel']
    inputs = {'CAD ledger':sha(raw), 'D2.8 M2.5 assembly':sha(model)}
    for group in groups:
        f=cad/'geometry'/f'{group}.glb'
        key=sha(f)
        if group+'.glb' in report.get('geometry_sha256', {}):
            assert key == report['geometry_sha256'][group+'.glb']
        inputs[f'CAD {group}']=key
        candidate.update(load(f))
    old_base, base = (sole(d, 'D2_MONO_BASE') for d in (orig, candidate))
    old_lid, lid = (sole(d, 'D2_TOP_COVER') for d in (orig,candidate))
    old_side, old_front = planes(old_base)
    side, front = planes(base)
    keymap = {'saddle':'D2_POWER_SADDLE', 'buck':'MINI560_POPULATION_GAUGE', 'pd':'CMTPD_POPULATION_GAUGE',
              'usb':'USB_C_SHELL_GAUGE', 'buck_fr4':'MINI560_FR4_GAUGE', 'pd_fr4':'CMTPD_FR4_GAUGE'}
    components = {label:loops(sole(candidate, key)) for label,key in keymap.items()}
    cadfront = json.loads((OLD/'geometry.json').read_bytes())['connector_to_wall_mm']['stations'][1]
    data = {'units':'mm', 'revision':report['revision'], 'inputs_sha256':inputs,
            'comparison':'Printed shell and assembled component envelopes in D2.8 coordinates. Feet excluded on both versions.',
            'old_bounds':np.round([old_base.bounds[0], np.maximum(old_lid.bounds[1],old_base.bounds[1])],3).tolist(),
            'new_bounds':np.round([base.bounds[0], np.maximum(lid.bounds[1],base.bounds[1])],3).tolist(),
            'wall_x':[old_side,side], 'front_inner_y':[old_front,front], 'socket_front_y':cadfront,
            'to_bare_socket':round(cadfront-front,3), 'insertion_advance':2.1, 'stations':[],
            'width_gaps_to_flat_inside_wall':{k:round(float(sole(candidate,v).bounds[0,0]-side),3) for k,v in keymap.items()}}
    for y in STATIONS:
        edges={k:station_x(v,y) for k,v in components.items()}
        edges={k:v for k,v in edges.items() if v is not None}
        name=min(edges,key=edges.get)
        data['stations'].append({'y':y,'limiting_power_part':name,'outer_x':round(float(edges[name]),3),
            'old_plane_gap':round(float(edges[name]-old_side),3),'new_plane_gap':round(float(edges[name]-side),3)})
    board=sole(orig,'d2__logic__macfr4__')
    fins=sole(orig,'owner-23-crest-field')
    zfin=fins.bounds[1,2]
    peaks=fins.vertices[np.isclose(fins.vertices[:,2],zfin,atol=.00001,rtol=0)]
    ridge=np.unique(peaks[:,0].round(4)).reshape(23,2).mean(axis=1)
    ceilings=[min(z for z in intersections(lid,2,(x,4.60)) if z>zfin) for x in ridge]
    assert max(ceilings)-min(ceilings)<.01
    data['roof_z']=round(float(min(ceilings)),3)
    data['fin_z']=round(float(zfin),3)
    data['fin_gap']=round(data['roof_z']-data['fin_z'],3)
    data['roof_skin']=round(float(lid.bounds[1,2])-data['roof_z'],3)
    fit_file=cad/'fit-validation.json'
    fit=json.loads(fit_file.read_bytes())
    assert fit['status']=='passed' and fit['candidate_cad_report_sha256']==sha(raw)
    assert np.allclose(fit['fin_to_roof_mm'],data['fin_gap'])
    data['inputs_sha256']['Independent fit report']=sha(fit_file)
    data['relocated_post_axis_xy_mm']=fit['lid_fasteners']['D2_LID_FIXING_3']['axis_xy_mm']
    data['pd_to_relocated_post_mm']=fit['clearance_to_relocated_side_post_mm']['D2_CMTPD_POPULATION_GAUGE']
    path_data=fit.get('power_side_installation')
    if path_data:
        assert np.isclose(path_data['seated_PD_to_post_mm'],data['pd_to_relocated_post_mm'])
        witness=path_data['witness']
        data['post_min_during_install_mm']=path_data['min_post_to_loaded_carrier_mm']
        data['installation_witness']=witness
        data['local_post_relief']=report.get('power_post_relief',{})
    section_models=[('old',old_lid),('old',old_base),('base',base),('lid',lid),('board',board),('fins',fins),
                    ('saddle',sole(candidate,keymap['saddle'])),('module',sole(candidate,keymap['buck_fr4'])),
                    ('module',sole(candidate,keymap['buck']))]
    section=[(name,tm.intersections.mesh_plane(mesh,plane_origin=[0,4.60,0],plane_normal=[0,1,0])) for name,mesh in section_models]
    data['physical_status']='NOT TESTED'
    pol={**components,'old_base':[max(loops(old_base),key=area)],'base':[max(loops(base),key=area)],
         'panel':[max(loops(sole(candidate,'PROFILED_IO_PLATE')),key=area)],
         'board':[max(loops(board),key=area)]}
    detail=[]
    if path_data:
        for meshname in ['D2_MONO_BASE','D2_TOP_COVER','D2_POWER_SADDLE','D2_CMTPD_FR4_GAUGE','D2_CMTPD_POPULATION_GAUGE',witness['part']]:
            if meshname not in [key for key,_ in detail]:detail.append((meshname,sole(candidate,meshname)))
    return data,pol,section,detail


def figure(data,pol):
    old, new = np.array(data['old_bounds']), np.array(data['new_bounds'])
    dx,dy,dz = np.diff(new,axis=0)[0]
    def tr(p):
        return (54+(old[1,0]-p[0])*3.42,66+(p[1]-old[0,1])*3.42)
    def path(name, css):
        return '<path class="'+css+'" d="'+ring_paths(pol[name],tr)+'"/>'
    def xy_label(x,y,label,css='',anchor='middle'):
        return f'<text x="{x:.2f}" y="{y:.2f}" class="{css}" text-anchor="{anchor}">{label}</text>'
    oldx,newx=data['wall_x']
    urx,ury=tr((new[0,0],new[0,1]))
    ulx,uly=tr((new[1,0],new[0,1]))
    llx,lly=tr((new[1,0],new[1,1]))
    xx,_=tr((newx,0))
    wx,wy=tr((oldx,old[0,1]+9))
    fx,fy=tr((0,data['front_inner_y'][1]))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 735 525" role="img" aria-labelledby="title desc">',
        '<title id="title">Порівняння контурів дна D2.8 та D2.9</title><desc id="desc">Вид зверху, порти внизу, плати живлення праворуч. Цифри 1–4 позначають перетини з таблиці. Однаковий масштаб обох контурів.</desc>',
        '''<style>svg{font-family:system-ui,sans-serif}text{fill:#243d39;font-size:14px}.small{font-size:11px;font-weight:600;letter-spacing:.06em}.dim{font-size:17px;font-weight:650}.old{fill:#f4dfb9;stroke:#a2691e;stroke-width:1.7;stroke-dasharray:5 4}.new{fill:#edf3ec;stroke:#236749;stroke-width:2}.board{fill:#bdc9c6;stroke:#6b8079;stroke-width:1.2}.panel{fill:#74817c}.carrier{fill:#dba448;stroke:#9a661d;stroke-width:1;fill-rule:evenodd}.power{fill:#4b8775;fill-rule:evenodd}.comp{fill:#8caf9b;stroke:#577866;stroke-width:.8;fill-rule:evenodd}.face{stroke:#236749;stroke-width:.95;stroke-dasharray:4 2;fill:none}.gauge{stroke:#466d5e;stroke-width:1;fill:none}.leader{stroke:#586b61;stroke-width:.9;fill:none}.tag{fill:#254f40}.tagtext{fill:#fff;font-size:10px;font-weight:700}.metric{stroke:#416254;stroke-width:1}.tick{stroke:#416254;stroke-width:1.2}</style>''',
        '<rect width="735" height="525" fill="#faf9f3"/>',path('old_base','old'),path('base','new'),path('panel','panel'),
        path('board','board'),path('saddle','carrier'),path('buck','comp'),path('pd','comp'),path('buck_fr4','power'),path('pd_fr4','power'),path('usb','power')]
    svg += [f'<path class="face" d="M{xx:.2f} {wy:.2f} V{lly-20:.2f} M{ulx+19:.2f} {fy:.2f} H{urx-19:.2f}"/>',
        f'<path class="metric" d="M{ulx:.2f} 42H{urx:.2f}M{ulx:.2f} 37v10M{urx:.2f} 37v10 M28 {uly:.2f}V{lly:.2f}M23 {uly:.2f}h10M23 {lly:.2f}h10"/>',
        xy_label((ulx+urx)/2,32,uk(dx)+' мм','dim'),
        f'<text class="dim" text-anchor="middle" transform="translate(19 {(uly+lly)/2:.2f}) rotate(-90)">{uk(dy)} мм</text>',
        xy_label(269,245,'Плата Mac'),xy_label(270,266,'контур ламінату · SOURCE','small'),
        xy_label(250,lly+27,'Панель зовнішніх портів','small'),
        xy_label(302,101,'Стінка біля внутрішнього гнізда живлення','small')]
    for i,station in enumerate(data['stations'],1):
        x,y=tr((station['outer_x'],station['y']))
        svg += [f'<path class="gauge" d="M{x:.2f} {y:.2f}H{xx:.2f}"/>',
                f'<path class="leader" d="M{xx:.2f} {y:.2f}H654"/>',
                f'<circle class="tag" cx="665" cy="{y:.2f}" r="8.5"/>',xy_label(665,y+3.4,str(i),'tagtext')]
    px,py=tr(data['relocated_post_axis_xy_mm'])
    svg += [f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5.5" fill="#fdf3d4" stroke="#98641e" stroke-width="1.6"/>',
            f'<path d="M{px-5:.2f} {py-3:.2f}l-24 -18h-12" fill="none" stroke="#98641e"/>',
            f'<rect x="{px-169:.2f}" y="{py-32:.2f}" width="129" height="22" rx="5" fill="#fdf3d4" stroke="#bc9a5c"/>',
            xy_label(px-105,py-17,'У зборі · '+uk(data['pd_to_relocated_post_mm'])+' мм','small')]
    svg += ['<line x1="55" y1="498" x2="89" y2="498" class="old"/>',xy_label(98,502,'D2.8','small','start'),
            '<line x1="175" y1="498" x2="209" y2="498" stroke="#236749" stroke-width="3"/>',xy_label(217,502,'D2.9','small','start'),
            '<rect x="300" y="491" width="21" height="12" class="carrier"/>',xy_label(330,502,'Тримач','small','start'),
            '<rect x="440" y="491" width="21" height="12" class="comp"/>',xy_label(470,502,'Плати й компоненти живлення','small','start'),'</svg>']
    return ''.join(svg)


def section_svg(data,lines):
    """Exact plane/triangle intersection at Y=+4.60 mm; no 3D rendering."""
    old,new=np.array(data['old_bounds']),np.array(data['new_bounds'])
    scale=3.42
    def tr(point):
        x,_,z = point
        return 54+(old[1,0]-x)*scale,195-(z-new[0,2])*scale
    groups=[]
    for label,segments in lines:
        traced=''.join(f'M{x0:.2f} {y0:.2f}L{x1:.2f} {y1:.2f}' for seg in segments for (x0,y0),(x1,y1) in [[tr(seg[0]),tr(seg[1])]])
        groups.append(f'<path class="{label}" d="{traced}"/>')
    _,roof_y=tr((0,0,new[1,2]));_,bottom_y=tr((0,0,new[0,2]))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 735 242" role="img" aria-labelledby="sectitle secdesc"><title id="sectitle">Переріз корпуса без ніжок</title><desc id="secdesc">Переріз при Y = +4,60 мм. Нижня поверхня дна й верхня поверхня кришки задають висоту без ніжок. Між ребрами і перемичкою даху {uk(data["fin_gap"])} мм.</desc>
    <style>text{{font:14px system-ui,sans-serif;fill:#28453d}}path{{fill:none;stroke-linecap:round;stroke-linejoin:round}}.old{{stroke:#b17922;stroke-width:1.5;stroke-dasharray:4 3}}.base,.lid{{stroke:#276244;stroke-width:1.8}}.fins,.board{{stroke:#687d76;stroke-width:1.1}}.saddle{{stroke:#986929;stroke-width:1.3}}.module{{stroke:#517c60;stroke-width:1.2}}</style>
    <rect width="735" height="242" fill="#faf9f3"/>
    {''.join(groups)}
    <path d="M28 {roof_y:.2f}V{bottom_y:.2f} M23 {roof_y:.2f}h10M23 {bottom_y:.2f}h10" stroke="#345f4a"/>
    <text text-anchor="middle" style="font-size:17px;font-weight:650" transform="translate(18 {(roof_y+bottom_y)/2:.2f}) rotate(-90)">{uk(new[1,2]-new[0,2])} мм</text>
    <text x="55" y="34">Дах {uk(data["roof_skin"])} мм · зазор до 23 ребер {uk(data["fin_gap"])} мм</text>
    <text x="52" y="222" style="font-size:12px">Переріз Y = +4,60 мм · однаковий масштаб X і Z · клейкі ніжки не входять до розміру</text></svg>'''


def post_sections(data,models):
    """Two actual cuts at the same Y: mounted and the QA pose nearest the post."""
    if not models:
        return ''
    witness=data['installation_witness']
    # Use the actual witness station when the report supplies it, otherwise the screw axis.
    y=witness.get('post_xyz_mm',[0,data['relocated_post_axis_xy_mm'][1],0])[1]
    offset=np.asarray(witness['offset_xyz_mm'])
    lookup=dict(models)
    gap_points=[]
    for z in np.arange(9.0,data['roof_z'],.3):
        body=intersections(lookup['D2_MONO_BASE'],0,(y,z))
        pd=intersections(lookup['D2_CMTPD_POPULATION_GAUGE'],0,(y,z))
        if len(pd) and (body<pd[0]).any():
            x=body[body<pd[0]].max()
            if abs(pd[0]-x-data['pd_to_relocated_post_mm'])<.002:
                gap_points.append(([x,y,z],[pd[0],y,z]))
    assert gap_points, 'Seated cross-section does not show the reported local clearance'
    witnesses=[gap_points[len(gap_points)//2],(witness['post_xyz_mm'],witness['moving_xyz_mm'])]
    svg=['<figure class="drawing"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 685 285" role="img" aria-label="Секції стійки з модулем у зборі та під час встановлення">',
         '<rect width="685" height="285" fill="#faf9f3"/>']
    for i,(label,shift,gap) in enumerate([('У робочій посадці',np.zeros(3),data['pd_to_relocated_post_mm']),
                                             ('Під час опускання',offset,data['post_min_during_install_mm'])]):
        x0=57+i*324
        svg.append(f'<defs><clipPath id="pdsection{i}"><rect x="{x0}" y="31" width="162" height="201"/></clipPath></defs>')
        svg.append(f'<text x="{x0}" y="25" style="font:650 15px system-ui;fill:#204a37">{label} · {uk(gap)} мм</text>')
        svg.append(f'<g clip-path="url(#pdsection{i})">')
        for name,mesh in models:
            fixed=name in ('D2_MONO_BASE','D2_TOP_COVER')
            if name=='D2_TOP_COVER' and i:continue
            change=np.zeros(3) if fixed else shift
            cross=tm.intersections.mesh_plane(mesh,plane_origin=[0,y-change[1],0],plane_normal=[0,1,0])+change
            stroke=('#517263' if fixed else '#a06c25' if 'SADDLE' in name else '#1a766d')
            thick='1.4' if fixed else '1.8'
            path=''.join(f'M{x0+(-68.0-a[0])*5.85:.2f} {228-(a[2]-8)*5.85:.2f}L{x0+(-68.0-b[0])*5.85:.2f} {228-(b[2]-8)*5.85:.2f}' for a,b in cross)
            svg.append(f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{thick}" stroke-linecap="round"/>')
        pa,pb=witnesses[i]
        ax,bx=x0+(-68.0-pa[0])*5.85,x0+(-68.0-pb[0])*5.85
        az,bz=228-(pa[2]-8)*5.85,228-(pb[2]-8)*5.85
        svg.append(f'<path d="M{ax:.2f} {az:.2f}L{bx:.2f} {bz:.2f} M{ax:.2f} {az-3:.2f}v6 M{bx:.2f} {bz-3:.2f}v6" stroke="#aa4733" stroke-width="1.7" fill="none"/>')
        svg+=['</g>',f'<text x="{x0}" y="255" style="font:12px system-ui;fill:#405b4b">ΔY = {uk(shift[1])}; ΔZ = {uk(shift[2])} мм</text>']
    svg.append(f'</svg><figcaption>Переріз Y = {uk(y)} мм: сірозелений — корпус і стійка, бірюзовий — модуль PD, охра — тримач. Червона риска показує відповідний зазор. Праворуч кришку знято, тримач зміщено від робочої посадки у положення найменшого зазору; числа над секціями — тривимірні відстані до стійки з незалежної перевірки.</figcaption></figure>')
    return ''.join(svg)


def generate(cad,out):
    data,pol,section,mount_models=calc(cad)
    template=Template((HERE/'review.html').read_text(encoding='utf-8'))
    out.mkdir(parents=True,exist_ok=True)
    link=os.path.relpath(cad,out).replace(os.sep,'/')
    new=np.diff(data['new_bounds'],axis=0)[0]
    old=np.diff(data['old_bounds'],axis=0)[0]
    names={'saddle':'Пластик тримача','buck':'Компоненти Mini560','pd':'Компоненти USB-C PD','usb':'Метал USB-C','buck_fr4':'Ламінат Mini560','pd_fr4':'Ламінат USB-C PD'}
    rows=''.join(f'<tr><th scope="row"><span class="station">{i}</span> Y = {uk(s["y"])}</th><td>{names[s["limiting_power_part"]]}</td><td>{uk(s["old_plane_gap"])}</td><td><strong>{uk(s["new_plane_gap"])}</strong></td></tr>' for i,s in enumerate(data['stations'],1))
    report=cad/'fit-validation.json'
    check_link=(f'<a href="{link}/fit-validation.json">Звіт перевірки посадок</a> · ' if report.exists() else '')
    g=data['width_gaps_to_flat_inside_wall']
    svg,section_image=figure(data,pol),section_svg(data,section)
    stls=sorted((cad/'print').glob('0[234]-*.stl'))
    if len(stls)!=3: raise ValueError('Expected three matching base, panel and lid STL files')
    labels={'02':'Панель','03':'Дно','04':'Кришка'}
    links=' · '.join(f'<a href="{link}/print/{p.name}" download>{labels[p.name[:2]]} STL</a>' for p in stls)
    pillar=uk(data['pd_to_relocated_post_mm'])
    notice=f'<b>{pillar} мм між стійкою кришки й компонентами PD у зборі.</b>'
    note=f'Біля стійки до компонента PD у зборі {pillar} мм.'
    if 'installation_witness' in data:
        travel=uk(data['post_min_during_install_mm'])
        notice+=f' Під час встановлення найменший зазор завантаженого тримача до цієї стійки — <b>{travel} мм</b>.'
        if 'depth_mm' in data['local_post_relief']:
            relief=uk(data['local_post_relief']['depth_mm'])
            notice+=f' У нижній частині стійки забрано {relief} мм пластику; верхня частина під гвинт лишилася повної ширини.'
        note+=f' При опусканні тримача найменший зазор до стійки — {travel} мм.'
    text=template.substitute(cad=link,checks=check_link,stls=links,figure=svg,section=section_image,table=rows,
        pillar_notice=notice,post_view=post_sections(data,mount_models),pillar_note=note,
        width=uk(new[0]),depth=uk(new[1]),height=uk(new[2]),dw=uk(old[0]-new[0]),dd=uk(old[1]-new[1]),dh=uk(old[2]-new[2]),
        old_w=uk(old[0]),old_d=uk(old[1]),old_h=uk(old[2]),plane=uk(data['wall_x'][1]),
        bare=uk(data['to_bare_socket']),travel=uk(data['to_bare_socket']-data['insertion_advance']),
        pitch=uk(data['insertion_advance']),pd=uk(g['pd']),buck=uk(g['buck']),carrier=uk(g['saddle']),fr4=uk(g['pd_fr4']),
        fin=uk(data['fin_gap']),skin=uk(data['roof_skin']),pillar=pillar)
    (out/'footprint.svg').write_text(svg,encoding='utf-8')
    (out/'cross-section.svg').write_text(section_image,encoding='utf-8')
    (out/'review-geometry.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    (out/'index.html').write_text(text,encoding='utf-8')
    print(f'{out}/index.html · shell {new.round(2)} mm · stations {data["stations"]}')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cad',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    generate(args.cad.resolve(),args.output.resolve())
