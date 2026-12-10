"""Assemble the matched D2.10 cold-fit kit from one checked CAD build."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GAUGES = HERE.parent / 'prototype-d28/m25-trial'
NAME = 'd210-lower-cold-fit.zip'
PARTS = ('01-power-saddle.stl', '02-flat-rear-panel.stl', '03-monolithic-base.stl', '04-vented-lid.stl')
GAUGE, SAMPLE = '00-M25-insert-gauge.stl', '06-lower-mount-sample.stl'
REPORTS = ('cad-validation.json','fit-validation.json','print/stl-checks.json','print/slice-checks.json',
           'print/panel-paths.json','samples/sample-checks.json')


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def write_once(path, data):
    if path.exists():
        require(path.read_bytes() == data, f'Existing artifact differs: {path.name}')
    else:
        with path.open('xb') as output:
            output.write(data)


def pack(out, publish=None, *, revision='D2.10', kit_name=NAME, support=HERE, drawing_fn=None,
         pocket_depth=4.1, floor_under_pilot=2.4, kit_date=(2026,12,3)):
    reports = {Path(n).name: out/n for n in REPORTS}
    cad, fit, stls, slices, panel, sample = (json.loads(p.read_bytes()) for p in reports.values())
    cs = sha(out/REPORTS[0])
    require(all(r['revision'] == revision and r['physical_status'] == 'NOT TESTED'
                for r in (cad,fit,stls,slices,panel,sample)), 'Mixed release evidence')
    require(fit['status'] == 'passed' and fit['candidate_cad_report_sha256'] == cs == stls['cad_report_sha256']
            == slices['cad_report_sha256'] == sample['cad_report_sha256'], 'CAD checks differ')
    members = {n: support/n for n in ('CREDITS.txt','FIT-FIRST.md','THIRD_PARTY.md')}
    members['LICENSE'] = ROOT/'LICENSE'
    for n in PARTS:
        p = out/'print'/n
        s = slices['parts'][n]
        require(stls['parts'][n]['sha256'] == s['input_sha256'] == sha(p) and not s['warnings'] and s['layers'] > 0, n)
        members[n] = p
    require(panel['input_stl_sha256'] == fit['measured_print_panel_sha256'] == sha(members[PARTS[1]])
            and panel['gcode_sha256'] == slices['parts'][PARTS[1]]['toolpath_sha256']
            and panel['distinct_connector_openings_first_four_layers'] == 8
            and panel['layers_with_all_eight_centres_open'] == slices['parts'][PARTS[1]]['layers'], 'Panel differs')
    members[GAUGE], members[SAMPLE] = GAUGES/GAUGE, out/'samples'/SAMPLE
    g = json.loads((GAUGES/'checks.json').read_bytes())
    require(sha(members[GAUGE]) == g['sha256'][GAUGE] == g['slices'][GAUGE]['input_sha256'], 'Gauge differs')
    require(sample['source_base_sha256'] == fit['measured_print_base_sha256'] == sha(members[PARTS[2]])
            and sha(members[SAMPLE]) == sample['sample_mesh_sha256'] == sample['slice']['input_sha256']
            and sample['stl_checks_sha256'] == sha(reports['stl-checks.json']) and not sample['slice']['warnings']
            and [sample[k] for k in ('bearing_pitch_mm','blind_depth_mm','floor_under_pilot_mm')] == [99.95,pocket_depth,floor_under_pilot],
            'Lowered mount sample differs')
    members.update({'checks/'+n:p for n,p in reports.items()})
    buffer = io.BytesIO()
    with ZipFile(buffer,'w') as archive:
        for n,p in sorted(members.items()):
            entry = ZipInfo(n, date_time=(*kit_date,0,0,0))
            entry.compress_type, entry.create_system, entry.external_attr = ZIP_DEFLATED, 3, 0o100644 << 16
            archive.writestr(entry,p.read_bytes())
    target = out/kit_name
    write_once(target,buffer.getvalue())
    with ZipFile(target) as archive:
        require(sorted(archive.namelist()) == sorted(members) and all(archive.read(n)==p.read_bytes() for n,p in members.items()),
                'Written print kit differs')
    if publish:
        if drawing_fn is None:
            from draw import drawings as drawing_fn
        files = {p.name:p for p in members.values()}
        slug = revision.lower().replace('.','')
        native = tuple(slug+n for n in ('-assembly.step','-printable.step','-workbench.sc'))
        require(set(cad['files_sha256']) == set(native) and all(sha(out/n) == cad['files_sha256'][n] for n in native),
                'Native files differ from checked CAD')
        require(sha(out/'board-study/mac-board-reference.glb') == cad['owner_board_sha256'], 'Registered board differs')
        files.update({n:out/n for n in native})
        files.update({kit_name:target,'mac-board-reference.glb':out/'board-study/mac-board-reference.glb'})
        diagrams = drawing_fn(out)
        publish.mkdir(parents=True,exist_ok=False)
        for name,p in files.items():
            shutil.copyfile(p,publish/name)
        for name,svg in diagrams.items():
            (publish/name).write_text(svg,encoding='utf-8',newline='\n')
    print(f'{target.name}: {target.stat().st_size} bytes; SHA-256 {sha(target)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--publish-to',type=Path,help='copy reviewed release assets into a new directory')
    args = parser.parse_args()
    pack(args.candidate.resolve(),args.publish_to)
