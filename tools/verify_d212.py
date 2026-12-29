"""Bind the D2.12, D2.13 and D2.15 kits, CAD reports, atlas and screenshots without a slicer or renderer."""
from zipfile import ZipFile

from verify_d210 import GAUGE, SAMPLE
from verify_d29 import PARTS, REPORTS, check_compact_atlas, digest
from verify_release import load, require

KITS = {'D2.12':'d212-low-profile-cold-fit.zip','D2.13':'d213-rear-channels.zip','D2.15':'d215-rear-lips.zip'}


def verify_profile(manifest,paths,previous,previous_scene,fit_ref,cad_ref):
    rev = manifest['revision']
    lips = rev == 'D2.15'
    channels = lips or rev == 'D2.13'
    slug = rev.lower().replace('.','')
    D,R = f'downloads/{rev.lower()}/',f'reference/{rev.lower()}/'
    variant = 'rear-lips' if lips else 'rear-channels' if channels else 'low-profile'
    def sha(route): return manifest['files'][route]['sha256']
    def d(n): return sha(D+n)
    def prior(n): return previous['files']['downloads/'+previous['revision'].lower()+'/'+n]['sha256']
    reports=(*REPORTS,'sample-checks.json')
    cad,fit,stls,sliced,panel,sample=(load(paths[D+n]) for n in reports)
    scene,capture=(load(paths[R+n]) for n in ('geometry.json','posters.json'))
    src=scene['sources']
    require(manifest['atlas_variant']==variant and manifest['kit_notices']==['LICENSE','THIRD_PARTY.md']
            and all(r['revision']==rev for r in (manifest,cad,fit,stls,sliced,panel,sample,scene,capture))
            and all(r['physical_status']=='NOT TESTED' for r in (manifest,cad,fit,stls,sliced,panel,sample,scene))
            and fit['status']=='passed',f'wrong {rev} revision or physical status')
    require(d(PARTS[2])==fit['measured_print_base_sha256']==scene['base_sha256']==sample['source_base_sha256'],'wrong printable base')
    changed = PARTS[2:] if channels else (*PARTS[:3],SAMPLE)
    same = (*PARTS[:2],GAUGE) if channels else (PARTS[3],GAUGE)
    require(all(d(n)!=prior(n) for n in changed) and all(d(n)==prior(n) for n in same)
            and [d(n) for n in PARTS]==[fit['measured_print_'+k+'_sha256'] for k in ('saddle','panel','base','lid')],
            f'incorrect {rev} matched parts')
    if lips:
        rails = fit['rear_lips']
        arc = rails['audio_relief']
        require(rails == scene['trial_fit']['rear_lips'] and
                all(r['overlap_height_mm']==.8 and r['face_gap_mm']==.18 and r['length_mm']==length
                    and len(r['sliced_outside_wall'])==layers
                    for r,length,layers in [(rails[PARTS[2]],156.2,3),(rails[PARTS[3]],155.48,5)])
                and rails['ethernet_example_tab_gap_mm']==.1 and arc['radius_mm']==4.8
                and arc['axis_xz_mm']==fit['ports']['axes_xz_mm']['audio']
                and arc['collar_diameter_mm']==fit['ports']['audio_gauge']['checked_boot_diameter_mm']==9.1
                and .24 <= arc['mesh_gap_mm'] <= .25, 'wrong exterior lips or audio relief')
    elif channels:
        require(fit['rear_channels']==scene['trial_fit']['rear_channels'] and
                all(r['straight_width_mm']==width and r['clearance_each_side_mm']==.18
                    and len(r['center_sliced_width_by_bed_z_mm'])==layers
                    for r,width,layers in [(fit['rear_channels'][PARTS[2]],2.76,11),
                                           (fit['rear_channels'][PARTS[3]],2.96,9)]), 'wrong rear channels')
    if channels:
        require(src['board_sha256']==previous_scene['sources']['board_sha256']
                and fit['baseline_fit_report_sha256']==fit_ref['files']['downloads/d2.11/fit-validation.json']['sha256'],
                'D2.12 registration or original fit reference changed')
    else:
        require(prior('fit-validation.json')==fit['baseline_fit_report_sha256']
                and cad['board_registration_delta_xyz_mm']==cad['power_registration_delta_xyz_mm']==[0,0,-1]
                and src['board_sha256']!=previous_scene['sources']['board_sha256'], 'wrong lowered board')
    require(cad_ref['files']['downloads/'+cad_ref['revision'].lower()+'/cad-validation.json']['sha256']==cad['baseline_cad_report_sha256']
            and src['prior_atlas_sha256']==previous_scene['assembly_sha256']
            and cad['reference_nodes_checked_in_workbench']==59 and sha(R+'mac-board-reference.glb')==cad['owner_board_sha256']==src['board_sha256'], 'different baseline or board registration')
    require(d('cad-validation.json')==stls['cad_report_sha256']==sliced['cad_report_sha256']==sample['cad_report_sha256']
            ==fit['candidate_cad_report_sha256']==src['cad_report_sha256'] and d('fit-validation.json')==src['fit_report_sha256']
            and d('stl-checks.json')==src['stl_checks_sha256']==sample['stl_checks_sha256'], 'different CAD or fit evidence')
    require(cad['readback']=={slug+'-printable.step':4,slug+'-assembly.step':16,slug+'-workbench.sc':75}
            and cad['files_sha256']=={n:d(n) for n in cad['readback']}, 'wrong native assembly readbacks')
    require(cad['assembled_size_xyz_mm']==fit['bare_size_mm']==scene['size_xyz_mm']==[167,109.91,32.9]
            and len(fit['assembly_motions'])==4 and len(fit['air_corridors'])==21 and fit['seated_pairs']==136
            and fit['maximum_seated_overlap_mm3']<.00045,'wrong bare shell or assembly report')
    s,t,m=fit['board_supports'],scene['trial_fit'],scene['mount_trial']
    require(t['board_supports']==s and [s['posts'][k]['height_above_floor_mm'] for k in 'ABCD']==[3.1,3.1,5.2,5.2]
            and [s['posts'][k]['gap_to_ring_or_tab_mm'] for k in 'ABCD']==[0,0,.3,.3] and
            [s['bare_pcb_to_floor_mm'],s['lowest_to_solid_floor_mm'],s['fin_to_roof_mm'],s['fins']]==[5.5,2.1,2.1,23]
            and [p['land_z_mm'] for p in m['unthreaded_anti_tip']]==[13.6,13.6] and
            [p['axis_xy_mm'] for p in m['display_probes']]==[s['posts'][k]['axis_xy_mm'] for k in 'AB']
            and all([p['pocket_depth_mm'],p['floor_under_pocket_mm']]==[3.7,1.8] for p in m['display_probes'])
            and [sample['blind_depth_mm'],sample['floor_under_pilot_mm']]==[3.7,1.8], 'wrong lowered board supports')
    ports={p['id']:p for p in scene['port_fit']['ports']}
    old={p['id']:p for p in previous_scene['port_fit']['ports']}
    require(len(ports)==8 and ports.keys()==old.keys() and {k:p['axis_xz_mm'] for k,p in ports.items()}==fit['ports']['axes_xz_mm']
            and t['ports']==fit['ports'] and fit['ports']['pd_and_ethernet_opening_centers_z_mm']==[20.04]*2 and
            ports['PD']['opening_center_xz_mm'][1]==20.04 and ports['PD']['axis_xz_mm'][1]==20.14 and
            all(abs(p['axis_xz_mm'][1]-old[k]['axis_xz_mm'][1]+(0 if channels else 1))<.001 and p['axis_xz_mm'][0]==old[k]['axis_xz_mm'][0]
                for k,p in ports.items()),'wrong rear opening or PD alignment')
    require(t['power']==fit['power'] and [t['power'][k] for k in ('post_seated_mm','post_during_insertion_mm','mini_peg_clearance_mm')]
            ==[1.25,.55,.59] and src['translated_power_mesh_counts']=={'trigger':7,'buck':16,'socket':2}
            and [scene['service']['power_datum_offsets_xyz_mm'][k][2] for k in ('trigger','buck','socket','saddle')]==[-2.06]*3+[0],
            'wrong power carrier or module registration')
    require(set(stls['parts'])==set(PARTS)==set(sliced['parts']) and all(d(n)==stls['parts'][n]['sha256']==sliced['parts'][n]['input_sha256']
            for n in PARTS) and panel['input_stl_sha256']==d(PARTS[1]) and sample['sample_mesh_sha256']==d(SAMPLE), 'wrong kit inputs')
    expected={n:d(n) for n in (*PARTS,GAUGE,SAMPLE,'LICENSE','THIRD_PARTY.md','CREDITS.txt','FIT-FIRST.md')}
    expected.update({'checks/'+n:d(n) for n in reports})
    with ZipFile(paths[D+KITS[rev]]) as kit:
        require(sorted(kit.namelist())==sorted(expected),'wrong or duplicate kit entries')
        for name,signature in expected.items():
            require(digest(kit.read(name))==signature,'kit member differs: '+name)
    check_compact_atlas(scene,capture,paths,stls,sha,D,R,slug+'-overview.webp','external rear lips' if lips else 'rear panel channels' if channels else 'low-profile full enclosure')
