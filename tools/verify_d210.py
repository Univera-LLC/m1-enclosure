"""Offline checks for the lower Mac board, matched panel, print samples and atlas."""
from zipfile import ZipFile

from verify_d29 import PARTS, REPORTS, check_compact_atlas, digest
from verify_release import load, require

D = 'downloads/d2.10/'
R = 'reference/d2.10/'
GAUGE, SAMPLE = '00-M25-insert-gauge.stl', '06-lower-mount-sample.stl'


def verify_lower(manifest, paths, old, gauge_release):
    records = manifest['files']
    def sha(route): return records[route]['sha256']
    def d(name): return sha(D+name)
    reports = (*REPORTS,'sample-checks.json')
    cad, fit, stls, sliced, panel, sample = (load(paths[D+n]) for n in reports)
    scene, capture = (load(paths[R+n]) for n in ('geometry.json','posters.json'))
    require(manifest['atlas_variant']=='lower-board' and all(r['revision']=='D2.10' for r in
            (cad,fit,stls,sliced,panel,sample,scene,capture)) and fit['status']=='passed'
            and all(r['physical_status']=='NOT TESTED' for r in (manifest,cad,fit,stls,sliced,panel,sample,scene)),
            'inconsistent D2.10 revision or physical status')
    require(d(PARTS[2]) == fit['measured_print_base_sha256'] == scene['base_sha256'] == sample['source_base_sha256'],
            'wrong printable base')
    prior = old['files']
    require(sha(R+'mac-board-reference.glb') == cad['owner_board_sha256'] == fit['upstream_board_sha256'] == scene['sources']['board_sha256']
            and cad['upstream_d29_board_sha256'] == fit['upstream_d29_board_sha256'] == prior['reference/d2.9/mac-board-reference.glb']['sha256']
            and fit['upstream_board_sha256'] != fit['upstream_d29_board_sha256'] and cad['reference_nodes_checked_in_workbench']==59
            and cad['board_registration_delta_xyz_mm']==[0,0,-1.5] and fit['registered_board_drop_mm']==1.5,
            'wrong registered Mac board')
    require(cad['baseline_cad_report_sha256']==prior['downloads/d2.9/cad-validation.json']['sha256']
            and fit['baseline_fit_report_sha256']==prior['downloads/d2.9/fit-validation.json']['sha256']
            and d(PARTS[0])==prior['downloads/d2.9/'+PARTS[0]]['sha256'], 'incorrect D2.9 inputs')
    require(d('cad-validation.json') == stls['cad_report_sha256'] == sliced['cad_report_sha256'] == fit['candidate_cad_report_sha256']
            == scene['sources']['cad_report_sha256'] == sample['cad_report_sha256'] and
            d('fit-validation.json') == scene['sources']['fit_report_sha256'] and
            d('stl-checks.json') == scene['sources']['stl_checks_sha256'] == sample['stl_checks_sha256'], 'different CAD or fit reports')
    require(cad['readback']=={'d210-printable.step':4,'d210-assembly.step':16,'d210-workbench.sc':75}
            and cad['files_sha256']=={n:d(n) for n in cad['readback']}, 'wrong native assembly readbacks')
    require(cad['assembled_size_xyz_mm']==fit['bare_shell_size_xyz_mm']==scene['size_xyz_mm']==[167,109.91,33.9]
            and fit['roof_underside_z_mm']==37.5 and fit['roof_thickness_mm']==2.4 and fit['fin_to_roof_mm']==[2.1,2.1]
            and fit['fin_crests']==23 and len(fit['air_corridors'])==21 and len(fit['continuous_motion'])==4
            and fit['component_pair_overlap_tests']==136 and fit['max_seated_overlap_mm3'] < .00045,
            'wrong bare shell, roof or service geometry')
    mounts = fit['board_supports']
    require([s['height_above_floor_mm'] for s in mounts['stations']]==[4.1,4.1,6.2,6.2] and
            [s['gap_mm'] for s in mounts['stations']]==[0,0,.3,.3] and mounts['lowest_component_to_floor_mm']==3.1,
            'wrong Mac supports or underside clearance')
    require(sample['bearing_pitch_mm']==99.95 and sample['pilot_nominal_diameter_mm']==3.2
            and sample['floor_under_pilot_mm']==2.4 and sample['blind_depth_mm']==4.1
            and len(sample['printed_sections'])==len(scene['mount_trial']['display_probes'])==2
            and all(r['pocket_depth_mm']==4.1 and r['plastic_under_mm']==2.4 for r in sample['printed_sections'])
            and all(r['pocket_depth_mm']==4.1 and r['floor_under_pocket_mm']==2.4 for r in scene['mount_trial']['display_probes']),
            'wrong lowered mount sample or atlas section')
    ports=fit['rear_ports']['ports']
    require(set(ports)=={'A1','A2','HDMI','RJ','TB1','TB2','audio','PD'} and
            all(row['datum_shift_z_mm']==(0 if key=='PD' else -1.5) for key,row in ports.items()) and
            {row['id']:row['axis_xz_mm'] for row in scene['port_fit']['ports']}=={key:row['axis_xz_mm'] for key,row in ports.items()}
            and all(max(abs(a-b) for a,b in zip(panel['registered_centers_xz_mm'][key],row['axis_xz_mm']))<.001
                    for key,row in ports.items()), 'panel, atlas or Mac port registration differs')
    motion=fit['power_side_installation']
    require(abs(motion['seated_PD_to_post_mm']-1.0607)<.007 and abs(motion['min_post_to_loaded_carrier_mm']-.55)<.007
            and fit['front_socket_clearance_mm']=={'seated':5.95,'insertion':3.85}, 'wrong power-side clearance')
    require(set(stls['parts'])==set(sliced['parts'])==set(PARTS) and
            {r for r in records if r.endswith('.stl')}=={D+n for n in (*PARTS,GAUGE,SAMPLE)}, 'wrong D2.10 print inventory')
    def checked_slice(row, name):
        require(row['input_sha256']==d(name) and row['layers']>0 and not row['warnings']
                and not any('support' in role.lower() for role in row['types']), f'wrong slice: {name}')
    for n in PARTS:
        checked_slice(sliced['parts'][n],n)
        require(stls['parts'][n]['sha256']==d(n) and stls['parts'][n]['closed_shells']==1, f'wrong print: {n}')
    require(panel['input_stl_sha256']==fit['measured_print_panel_sha256']==d(PARTS[1]) and
            fit['measured_print_lid_sha256']==d(PARTS[3]) and panel['gcode_sha256']==sliced['parts'][PARTS[1]]['toolpath_sha256']
            and panel['layers_with_all_eight_centres_open']==sliced['parts'][PARTS[1]]['layers']==26
            and panel['distinct_connector_openings_first_four_layers']==8, 'wrong sliced panel')
    checked_slice(sample['slice'],SAMPLE)
    require(sample['sample_mesh_sha256']==d(SAMPLE) and sample['vendor_ini_sha256']==sliced['vendor_ini_sha256']
            and sample['closed_shells']==1 and sample['registered_crop_symmetric_difference_mm3']<.025
            and d(GAUGE)==gauge_release['companion_files']['downloads/d2.8/m25-trial/'+GAUGE]['sha256'],
            'wrong mount samples')
    expected={n:d(n) for n in (*PARTS,GAUGE,SAMPLE,'LICENSE','THIRD_PARTY.md','CREDITS.txt','FIT-FIRST.md')}
    expected.update({'checks/'+n:d(n) for n in reports})
    with ZipFile(paths[D+'d210-lower-cold-fit.zip']) as kit:
        require(sorted(kit.namelist())==sorted(expected),'wrong or duplicate D2.10 kit entries')
        for name,signature in expected.items():
            require(digest(kit.read(name))==signature,f'D2.10 kit member differs: {name}')
    check_compact_atlas(scene,capture,paths,stls,sha,D,R,'d210-overview.webp','lower cold-fit')
