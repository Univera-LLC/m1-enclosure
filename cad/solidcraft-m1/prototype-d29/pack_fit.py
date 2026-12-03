"""Pack the four matched case parts only after candidate fit and slice checks pass."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REF = HERE.parent/'prototype-d28'/'m25-trial'
NAME = 'd29-compact-cold-fit.zip'
PARTS = ('01-power-saddle.stl','02-flat-rear-panel.stl','03-monolithic-base.stl','04-vented-lid.stl')
SAMPLES = ('00-M25-insert-gauge.stl','06-board-M25-trial.stl')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
load = lambda path: json.loads(path.read_bytes())

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def pack(cad):
    reports = {n:cad/n for n in ('cad-validation.json','fit-validation.json','print/stl-checks.json','print/slice-checks.json','print/panel-paths.json')}
    fit, stls, slices = (load(reports[n]) for n in ('fit-validation.json','print/stl-checks.json','print/slice-checks.json'))
    require(fit['revision'].startswith('D2.9') and fit['status']=='passed' and fit['physical_status']=='NOT TESTED','Missing D2.9 digital cold-fit checks')
    require(fit['candidate_cad_report_sha256']==sha(reports['cad-validation.json']), 'Fit report is from a different CAD build')
    require(fit['measured_print_base_sha256']==sha(cad/'print'/PARTS[2]),'Fit report is for a different base')
    panel=load(reports['print/panel-paths.json'])
    require(panel['input_stl_sha256']==sha(cad/'print'/PARTS[1]) and panel['gcode_sha256']==slices['parts'][PARTS[1]]['toolpath_sha256'] and
            panel['distinct_connector_openings_first_four_layers']==8 and panel['layers_with_all_eight_centres_open']==slices['parts'][PARTS[1]]['layers'],'Panel toolpath differs from checked port openings')
    members={n:HERE/n for n in ('CREDITS.txt','FIT-FIRST.md')}
    members.update({n:REF/n for n in ('LICENSE','THIRD_PARTY.md')})
    for n in PARTS:
        p=cad/'print'/n
        require(stls['parts'][n]['sha256']==slices['parts'][n]['input_sha256']==sha(p) and not slices['parts'][n]['warnings'],n)
        members[n]=p
    past=load(REF/'checks.json')
    for n in SAMPLES:
        require(past['sha256'][n]==past['slices'][n]['input_sha256']==sha(REF/n),n)
        members['M25-samples/'+n]=REF/n
    for n in ('FIT-FIRST.md','CREDITS.txt','checks.json','axes.svg','mount-section.svg'):
        members['M25-samples/'+n]=REF/n
    members.update({'checks/'+n:p for n,p in reports.items()})
    data=io.BytesIO()
    with ZipFile(data,'w') as z:
        for n,p in members.items():
            entry=ZipInfo(n,date_time=(2026,12,3,0,0,0));entry.compress_type=ZIP_DEFLATED
            entry.create_system=3;entry.external_attr=0o100644<<16
            z.writestr(entry,p.read_bytes())
    with ZipFile(data) as z:
        require(z.testzip() is None and set(z.namelist())==set(members),'ZIP verification failed')
        for n,p in members.items():
            require(z.read(n)==p.read_bytes(),n)
    return data.getvalue()

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('candidate',type=Path)
    cli.add_argument('--verify',action='store_true');args=cli.parse_args()
    cad=args.candidate.resolve(); data=pack(cad);target=cad/NAME
    if args.verify:
        require(target.read_bytes()==data,'Archive differs from verified source files')
    else:
        with target.open('xb') as f:f.write(data)
        for source in (HERE/'FIT-FIRST.md',HERE/'CREDITS.txt',REF/'LICENSE',REF/'THIRD_PARTY.md'):
            dest=cad/source.name
            if dest.exists():
                require(dest.read_bytes()==source.read_bytes(),f'Existing support file differs: {dest.name}')
            else:
                with dest.open('xb') as f:f.write(source.read_bytes())
    print(f'{target}: {len(data)} bytes; SHA-256 {sha(target)}')
