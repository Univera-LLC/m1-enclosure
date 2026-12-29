"""Package a completed Air 01 trial without G-code or private CAD caches."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve()
dest=out/'print'
files=['Air.html','CREDITS.txt','THIRD_PARTY.md','LICENSE','THREE-LICENSE.txt','FIT-FIRST.md',
       'air-checks.json','stl-checks.json','slice-checks.json','rear-paths.json']
art={f:dest/f for f in files}
art['README.md']=HERE/'kit.md.in'
for file in ('air.py','capture.mjs','review.mjs','review.js','review.html','pack.py','kit.md.in'):
    art['source/'+file]=HERE/file
for name in ('Air.png','D215.png','graphite.png','front.png','top.png','rear.png','open.png'):
    art['views/'+name]=out/'views'/name
read=lambda name:json.loads((dest/name).read_bytes())
report=read('air-checks.json')
parts={**read('stl-checks.json')['parts'],**report['sample']}
for name,entry in parts.items():
    assert Path(name).name==name and name.endswith('.stl')
    assert hashlib.sha256((dest/name).read_bytes()).hexdigest()==entry['sha256']
    art[name]=dest/name
for name,entry in read('slice-checks.json')['parts'].items():
    assert entry['input_sha256']==parts[name]['sha256'] and not entry['warnings']
assert len(parts)==5 and len(report['air_corridors_1p4_mm'])==21
assert not json.loads((out/'views/gpu.json').read_bytes())['errors']
archive=out/'D215-Air-01.zip'
with ZipFile(archive,'x',compression=ZIP_DEFLATED,compresslevel=7) as z:
    for name,path in sorted(art.items()):
        z.write(path,name)
with ZipFile(archive) as z:
    assert z.testzip() is None and set(art)==set(z.namelist())
    for name,path in art.items():
        assert z.read(name)==path.read_bytes()
print(len(art),'files verified',archive,archive.stat().st_size)
