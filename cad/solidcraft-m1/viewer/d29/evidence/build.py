"""Pack the D2.9 atlas from the checked candidate and read back the actual displayed triangles."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
VIEWER = HERE.parents[1]
CAD = VIEWER.parent
D28 = VIEWER / 'd28'
spec = importlib.util.spec_from_file_location('m25_atlas', D28/'m25-evidence/build.py')
m25 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m25)
atlas, box, read = m25.atlas, m25.previous.box, m25.read


def digest(data):
    return hashlib.sha256(data).hexdigest()


def primary(original, replacements, lower_board=(), illustrated_offsets=None, board_drop_mm=1.50):
    """Reuse unaltered glTF attributes verbatim. New surfaces use print facets in native millimetres."""
    old, raw = m25.chunks(original)
    data = bytearray()
    views, accessors, nodes, meshes, copied = [], [], [], [], {}

    def append(meta, view, payload):
        assert len(payload) % 4 == 0
        views.append({**view, 'buffer': 0, 'byteOffset': len(data), 'byteLength': len(payload)})
        data.extend(payload)
        accessors.append({**meta, 'bufferView': len(views)-1})
        return len(accessors)-1

    def copy(idx):
        if idx not in copied:
            acc = old['accessors'][idx]
            view = old['bufferViews'][acc['bufferView']]
            start = view.get('byteOffset', 0)
            copied[idx] = append(acc, view, raw[start:start+view['byteLength']])
        return copied[idx]

    def add(array, indices=False):
        array = np.ascontiguousarray(array, dtype='<u4' if indices else '<f4')
        return append({'componentType': 5125 if indices else 5126, 'type': 'SCALAR' if indices else 'VEC3',
                       'count': len(array), 'min': np.atleast_1d(array.min(axis=0)).tolist(),
                       'max': np.atleast_1d(array.max(axis=0)).tolist()}, {}, array.tobytes())

    for node in old['nodes']:
        name = node['name']
        assert set(node) == {'name','mesh'}
        if '__feet__' in name:
            continue
        mesh = old['meshes'][node['mesh']]
        p, = mesh['primitives']
        assert set(p) == {'attributes','indices','mode'} and p['mode'] == 4
        if name in lower_board or name in (illustrated_offsets or {}):
            # The registration changes only the position datum, not surface shading or topology.
            idx=p['attributes']['POSITION']
            a=old['accessors'][idx]; v=old['bufferViews'][a['bufferView']]
            assert a['componentType']==5126 and a['type']=='VEC3' and not v.get('byteStride')
            xyz=np.frombuffer(raw,dtype='<f4',count=3*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3).copy()
            if name in lower_board:
                xyz[:,1]-=board_drop_mm*.001
            else:
                xyz+=np.asarray(illustrated_offsets[name])[[0,2,1]]*[.001,.001,-.001]
            p={**p,'attributes':{k:add(xyz) if k=='POSITION' else copy(i) for k,i in p['attributes'].items()},'indices':copy(p['indices'])}
        elif name in replacements:
            source = replacements[name]
            tri = source.triangles.reshape(-1, 3)
            normals = np.repeat(source.face_normals, 3, axis=0)
            _, first, inverse = np.unique(np.column_stack((tri, normals.round(7))), axis=0,
                                           return_index=True, return_inverse=True)
            xyz = tri[first][:,[0,2,1]] * [.001,.001,-.001]
            dirs = normals[first][:,[0,2,1]] * [1,1,-1]
            p = {'attributes': {'POSITION': add(xyz), 'NORMAL': add(dirs)}, 'indices': add(inverse, True), 'mode': 4}
        else:
            p = {**p, 'attributes': {k: copy(i) for k,i in p['attributes'].items()}, 'indices': copy(p['indices'])}
        nodes.append({'name': name, 'mesh': len(meshes)})
        meshes.append({**mesh, 'primitives': [p]})
    assert len(nodes) == 92 and len(old['nodes']) == 96
    doc = {'asset': old['asset'], 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}],
           'nodes': nodes, 'meshes': meshes, 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength':len(data)}]}
    desc = json.dumps(doc, separators=(',',':')).encode()
    desc += b' ' * (-len(desc)%4)
    return struct.pack('<4sIII4s', b'glTF', 2, 28+len(desc)+len(data), len(desc), b'JSON') + desc + struct.pack('<I4s',len(data),b'BIN\0') + data


def readback(data):
    return dict(atlas.read_glb(io.BytesIO(data)))


def supplements(original, new, lower=False, extra_drop_mm=0.):
    old = readback(original)
    extra = {n:m for n,m in old.items() if n.startswith(('v1__','d2__rf__'))}
    assert len(extra)==34 and sum(n.startswith('v1__') for n in extra)==31
    if lower:
        extra['d2__rf__antenna__SOURCE_13'].apply_translation([0,0,-1.5-extra_drop_mm])
    if extra_drop_mm:
        extra['d2__rf__antenna__SOURCE_14'].apply_translation([0,0,-extra_drop_mm])
    sections = {}
    for part, group, lo, hi in [('floorDetail','chassis',[-86.95,-30,5.95],[-72,58.41,39.05]),
                                ('lidDetail','lid',[-86.95,-30,8],[-72.5,58.41,41.45])]:
        name, = (n for n in new if n.startswith('d2__'+group+'__'))
        crop = atlas.solid(new[name]) ^ box(lo, hi)
        node = 'cutaway__'+part+'__carrier__section_of_'+name.split('__')[-1]
        mesh = crop.to_mesh64()
        extra[node] = tm.Trimesh(mesh.vert_properties[:,:3], mesh.tri_verts, process=False)
        sections[node] = {'source_mesh':name,'box_xyz_mm':[lo,hi],'volume_mm3':round(crop.volume(),4)}
        assert crop.volume() > 20
        if group == 'chassis':
            ramp = .65+extra_drop_mm if lower else 0.
            for z,x in [(10.,-83.55),(31.95-ramp,-83.20),(34.-ramp,-82.85)]:
                assert abs(crop.ray_cast([-81.4,27,z],[-84.2,27,z])[0].position[0]-x)<.01
    scene = tm.Scene()
    for name, mesh in sorted(extra.items()):
        m = mesh.copy()
        m.visual = tm.visual.ColorVisuals(mesh=m)
        m.apply_transform(atlas.TO_GL)
        scene.add_geometry(m, node_name=name, geom_name=name)
    raw = tm.exchange.gltf.export_glb(scene, include_normals=True)
    shown = readback(raw)
    assert set(shown)==set(extra) and len(shown)==36
    for n,m in shown.items():
        assert np.array_equal(m.faces,extra[n].faces) and np.allclose(m.vertices,extra[n].vertices,rtol=0,atol=.00001),n
    return raw, sections


def build(candidate, dest, profile=None):
    cad = read(candidate/'cad-validation.json')
    fit = read(candidate/'fit-validation.json')
    prints = read(candidate/'print/stl-checks.json')
    baseline = read(D28/'m25-evidence/geometry.json')
    original = (D28/'m25-evidence/assembly.glb').read_bytes()
    historic = (D28/'atlas-evidence/references.glb').read_bytes()
    assert digest(original)==baseline['assembly_sha256'] and digest(historic)==baseline['reference_sha256']
    cad_hash = digest((candidate/'cad-validation.json').read_bytes())
    assert prints['cad_report_sha256']==fit['candidate_cad_report_sha256']==cad_hash
    revision = getattr(profile,'revision','D2.10' if profile else 'D2.9')
    if hasattr(profile,'viewer_fit'):
        fit=profile.viewer_fit(fit,cad,candidate)
    board_drop=getattr(profile,'board_drop_mm',1.50)
    assert fit['status']=='passed' and prints['revision']==revision and fit['physical_status']=='NOT TESTED'
    old = readback(original)
    by_body = {n.split('__')[-1]: n for n in old}
    replacements, print_names, stl_meta = {}, [], {}
    for filename, row in prints['parts'].items():
        path = candidate/'print'/filename
        assert digest(path.read_bytes())==row['sha256']
        m = tm.load_mesh(path,process=False)
        m.apply_translation(-np.array(row['registered_to_bed_translation_mm']))
        deg = row['rotation_xyz_deg']
        assert deg[1:]==[0,0]
        m.apply_transform(tm.transformations.rotation_matrix(-np.deg2rad(deg[0]), [1,0,0]))
        body, key = row['body'],by_body[row['body']]
        assert np.allclose(m.bounds, [cad['bodies'][body]['bbox'][a] for a in ('min','max')],rtol=0,atol=.012)
        replacements[key] = m
        print_names.append(key)
        stl_meta[filename] = {'node':key, 'sha256':row['sha256'], 'triangle_count':len(m.faces)}
    native = {}
    for group, names in cad['groups'].items():
        path = candidate/'geometry'/(group+'.glb')
        assert digest(path.read_bytes())==cad['geometry_sha256'][path.name]
        rows = dict(atlas.read_glb(path))
        assert set(rows)==set(names)
        native.update(rows)
        if group=='lid_screws':
            replacements.update({by_body[n]:m for n,m in rows.items()})
    assert len(replacements)==8 and len(stl_meta)==4
    board_path = candidate/'board-study/mac-board-reference.glb'
    assert digest(board_path.read_bytes())==cad['owner_board_sha256']==fit['upstream_board_sha256']
    board = dict(atlas.read_glb(board_path))
    assert len(board)==59
    if profile:
        for n,m in board.items():
            assert np.allclose(m.triangles,old[n].triangles+[0,0,-board_drop],rtol=0,atol=.00002),n
        replacements.update(board)
    offsets=profile.power_meshes(old,native,by_body,replacements,cad,fit) if hasattr(profile,'power_meshes') else None
    raw = primary(original,replacements,board if profile else (),offsets,board_drop)
    new = readback(raw)
    assert set(old)-set(new)=={n for n in old if '__feet__' in n}
    deltas = {}
    for n,m in new.items():
        if n in replacements:
            delta = np.abs(m.triangles-replacements[n].triangles).max()
            assert delta<.00002,(n,delta)
            deltas[n] = round(float(delta),8)
        else:
            assert np.array_equal(m.faces,old[n].faces) and np.array_equal(m.vertices,old[n].vertices) and np.array_equal(m.vertex_normals,old[n].vertex_normals),n
    for n, mesh in native.items():
        key = by_body[n]
        if key not in replacements:
            assert np.allclose(mesh.triangles,new[key].triangles,rtol=0,atol=.00002),n
    if not profile:
        assert all(np.array_equal(mesh.triangles,new[n].triangles) for n,mesh in board.items())
    extra,sections = supplements(historic,new,lower=bool(profile),extra_drop_mm=board_drop-1.50)
    shell = np.array([new[n].bounds for n in print_names])
    low,high = shell[:,0].min(axis=0),shell[:,1].max(axis=0)
    assert np.allclose(high-low,fit['bare_shell_size_xyz_mm'],rtol=0,atol=.00002)
    assert np.allclose(low,fit['outer_min_xyz_mm'],rtol=0,atol=.00002)
    actual_base = new[m25.CHASSIS]
    mount_readback = profile.mount_readback if profile else m25.mount_readback
    base,posts = mount_readback(actual_base,baseline['mount_trial'])
    vertices = new['d2__logic__macinsulator__SOURCE_20_logic_macinsulator_d2'].vertices
    lip = vertices[:,1].min()
    corners = vertices[np.isclose(vertices[:,1],lip,rtol=0,atol=.0001)]
    cx,_,cz = (corners.min(axis=0)+corners.max(axis=0))/2
    wall = base.ray_cast([cx,lip,cz],[cx,lip-12,cz])[0].position[1]
    assert abs(lip-wall-fit['front_socket_clearance_mm']['seated'])<.0001
    ports = read(CAD/'prototype-d27/ports-fit.json')
    # The former PD field sample is now within the narrowed perimeter (2.4 mm).
    # Sample the 2.6 mm field between PD IN and Ethernet at the same height.
    ports['ports']['PD']['field_witness_xz_mm'] = [-74.5,22.2]
    contract = read(CAD/'prototype-d27/board-study/port-contract.json')
    if profile:
        profile.lower_ports(ports,contract)
    motion = fit['continuous_motion']
    panel_proof = motion['panel vertical removal with lid, board and carrier removed']
    panel_path = panel_proof['steps_xyz_mm']
    dz = .20  # nominal lift from the seated panel to the slot roof, probed below
    rear = atlas.rear_panel(new,{'drop_mm':panel_path[-1][2], 'waypoints_xyz_mm':panel_path[::-1],
                            'locked_translation_bounds_xyz_mm':[[0,0,0],[0,0,dz]]},ports)
    del rear['mount']['locked_translation_bounds_xyz_mm']
    panel_top = new[by_body[cad['groups']['panel'][0]]].bounds[1,2]
    lid = atlas.solid(new[by_body[cad['groups']['lid'][0]]])
    # A ray at the edge of the panel passes through the roof of its receiving slot.
    roof_hit = lid.ray_cast([-54,56.5,panel_top+.001],[-54,56.5,panel_top+5])[0].position[2]
    assert abs(roof_hit-panel_top-dz)<.002,(roof_hit,panel_top)
    rear['mount'].update(closed_panel_lift_clearance_mm=dz,panel_sweep=panel_proof,
                         guide_check_x_mm=sorted(map(float,fit['upper_guide_clearance_at_two_heights_mm'])))
    face = cad['bodies'][cad['groups']['panel'][0]]['bbox']['max'][1]
    if profile:
        profile.check_panel(ports,rear,panel_top,roof_hit)
    port_fit = atlas.face_rows(ports,contract,rear,face,new,cad)
    service = dict(lid_remove_xyz_mm=motion['lid removal with all internals installed']['steps_xyz_mm'],
                   panel_remove_xyz_mm=panel_path, board_install_xyz_mm=motion['Mac installation with rear panel seated']['steps_xyz_mm'],
                   pd_remove_xyz_mm=motion['loaded carrier with both boards and USB socket']['steps_xyz_mm'][::-1],
                   board_remove_stops_pct=[54,60,65,74],panel_remove_stops_pct=[74,100],pd_detail_stops_pct=[40,60,76,100],
                   power_datum_offsets_xyz_mm=baseline['service']['power_datum_offsets_xyz_mm'],
                   scope='Nominal rigid motion in D2.9 CAD. Remove lid, loaded carrier and Mac before lifting the rear panel. Physical fit, wiring and feet are untested.')
    base_file = '03-monolithic-base.stl'
    assert stl_meta[base_file]['sha256']==fit['measured_print_base_sha256']
    report = dict(revision='D2.9', edition='compact cold-fit', physical_status='NOT TESTED',
        units='glTF metres, +Y up; registered board CAD mm, +Y toward I/O and +Z upward.',
        size_xyz_mm=(high-low).round(3).tolist(), table_z_mm=round(float(low[2]),3),
        grounding='Illustrative ground at the bare shell underside. No feet, desk gap, or installed fasteners at the Mac posts are modelled.',
        assembly_sha256=digest(raw),baseline_assembly_sha256=digest(original),reference_sha256=digest(extra),base_sha256=fit['measured_print_base_sha256'],
        connector_to_wall_mm=dict(distance=round(float(lip-wall),3),insertion=fit['front_socket_clearance_mm']['insertion'],
                                  stations=np.round([cx,lip,wall,cz],3).tolist()),
        rear_panel=rear,port_fit=port_fit,service=service,power_view_sections=sections,optional_meshes=baseline['optional_meshes'],
        mount_trial=dict(axes=baseline['mount_trial']['axes'],dimensions=baseline['mount_trial']['dimensions'],mesh_count=len(new),
                         display_probes=posts,source_stl=base_file,scope='Two M2.5 trial pilots. Inserts and board screws are not modelled.'),
        printed_meshes=stl_meta,display_vs_input_max_coordinate_delta_mm=deltas,
        trial_fit={k:fit[k] for k in ('inner_power_side_x_mm','inner_front_y_mm','roof_underside_z_mm','fin_to_roof_mm','fin_crests',
                                       'power_side_plane_clearance_mm','antenna_11_front_plane_gap_mm','power_side_installation') if k in fit},
        sources=dict(board_sha256=cad['owner_board_sha256'],cad_report_sha256=cad_hash,fit_report_sha256=digest((candidate/'fit-validation.json').read_bytes()),
                     stl_checks_sha256=digest((candidate/'print/stl-checks.json').read_bytes()),prior_reference_sha256=digest(historic),
                     historical_reference_assembly_sha256=baseline['sources']['historical_reference_assembly_sha256'],
                     note='The four printed parts match registered D2.9 STLs; lid screws use D2.9 CAD. The 59 Mac reference meshes and 17 module illustrations are unchanged. Optional antennas and the historical alternative PCB are separate. See CREDITS.txt and THIRD_PARTY.md.'))
    report['trial_fit']['digital_air_corridor_count'] = len(fit['air_corridors'])
    if profile:
        profile.describe(report,fit,base,new)
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'assembly.glb').write_bytes(raw)
    (dest/'references.glb').write_bytes(extra)
    (dest/'geometry.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
    print(revision+':', len(new), 'meshes;', len(port_fit['ports']), 'rear ports;',report['size_xyz_mm'], 'mm; assembly', digest(raw))


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--candidate',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True,help='New output directory')
    args = cli.parse_args()
    build(args.candidate,args.output)
