"""Crop and slice the mount sample, verify kit members, and save a dimensioned comparison (no rendering)."""
import argparse
from pathlib import Path
import sys

from verify_fit import DROP, HERE, REV, ROOT, SEAT, f, frozen, pockets, q

KIT='d212-low-profile-cold-fit.zip'


def drawing(out):
    results=q.read(out/'fit-validation.json');stls=q.read(out/'print/stl-checks.json')['parts']
    prev=q.read(frozen('fit-validation.json'))
    def part(n): return f.printed(out/'print'/n,stls[n])
    def section(body,y):
        return [poly*[1,-1] for poly in body.rotate([90,0,0]).slice(y).to_polygons()]
    def path(polys,transform,color,dashed=False):
        d=' '.join('M'+' L'.join(f'{a:.2f},{b:.2f}' for a,b in (transform(x,z) for x,z in p))+' Z' for p in polys)
        style='fill="none" stroke-dasharray="5 4"' if dashed else 'fill="#d6e7e3" fill-rule="evenodd"'
        return f'<path d="{d}" {style} stroke="{color}" stroke-width="1.45"/>'
    def txt(x,y,s,cls='',anchor='start'):
        return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{s}</text>'
    dark,pale='#136a62','#b5592c'
    old_panel=f.old_print(f.PANEL,'2.11');panel=part(f.PANEL);y=57.325
    rear=lambda x,z:(52+(x+86.1)*5.6,268-(z-8.7)*5.6)
    shapes=path(section(panel,y),rear,dark)+path(section(old_panel,y),rear,pale,True)
    def ring_cut(b):
        return section(b^q.box([-55.85,-34.52,5.95],[-48.15,-34.18,13.4]),-34.35)
    ring=lambda x,z:(172+(x+52)*19,584-(z-6)*19)
    shapes+=path(ring_cut(part(f.BASE)),ring,dark)+path(ring_cut(f.old_print(f.BASE,'2.11')),ring,pale,True)
    title=txt(42,47,'D2.12  /  one millimetre lower','title')+txt(43,76,'D2.12 print sections in green  ·  D2.11 dashed in orange  ·  same scale in each overlay','muted')
    text=txt(43,115,'Rear panel, outside face','sub')+txt(43,301,'PD IN and the wide Ethernet opening stay centered together: Z 21.04 → 20.04 mm.')
    text+=txt(43,357,'Section through support A','sub')+txt(43,382,'Actual STL  ·  B has the same seat','muted')
    text+=txt(44,618,'Blind bore: 3.70 mm deep. Solid skin below: 1.80 mm. Short insert only.')
    columns=(410,710,868);text+=txt(columns[0],390,'From the solid inner floor','sub')
    text+=txt(columns[1],390,'D2.11','sub','middle')+txt(columns[2],390,'D2.12','sub','middle')
    s=results['board_supports']; old=prev['board_supports']
    rows=[('PCB underside',s['bare_pcb_to_floor_mm']+DROP,s['bare_pcb_to_floor_mm']),
          ('Mounting seats A/B',old['stations'][0]['height_above_floor_mm'],s['posts']['A']['height_above_floor_mm']),
          ('Anti-tip supports C/D',old['stations'][2]['height_above_floor_mm'],s['posts']['C']['height_above_floor_mm']),
          ('Lowest modeled feature',old['lowest_component_to_floor_mm'],s['lowest_to_solid_floor_mm']),
          ('Outer height, no feet',prev['bare_shell_size_xyz_mm'][2],results['bare_size_mm'][2])]
    for i,(name,a,b) in enumerate(rows):
        yp=431+34*i
        text+=txt(columns[0],yp,name)+txt(columns[1],yp,f'{a:.2f}','num','middle')+txt(columns[2],yp,f'{b:.2f}','num','middle')
    text+=txt(43,657,'SOURCE: registered CAD and print files. All values in mm. Physical fit has not been measured.','muted')
    svg='<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="t desc" viewBox="0 0 1000 684"><title id="t">D2.11 and D2.12 sections and clearance comparison</title><desc id="desc">Overlay of the rear ports and a heat-set mounting post, with heights above the inner floor.</desc><style>text{font:17px system-ui,sans-serif;fill:#223e3c}.title{font-size:30px;font-weight:700}.sub{font-size:19px;font-weight:650}.muted{font-size:15px;fill:#4a6664}.num{font-variant-numeric:tabular-nums}</style><rect width="1000" height="684" rx="12" fill="#f5f8f5"/>'+title+shapes+text+'</svg>\n'
    return {'height-comparison.svg':svg}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path)
    ap.add_argument('--export-to',type=Path,help='Save a flat reviewed candidate directory; does not publish anything.')
    args=ap.parse_args();out=args.candidate.resolve()
    if not out.is_relative_to(ROOT/'build') or out==ROOT/'build':ap.error('Supply a verified build directory.')
    if args.export_to and args.export_to.exists():ap.error('Export to a new directory.')
    # The sample implementation imports the D2.10 sibling fit library by name.
    sys.path.insert(0,str(HERE.parent/'prototype-d210'))
    sample=q.module('shared_lower_mount_sample',HERE.parent/'prototype-d210/sample.py')
    if not (out/'samples/sample-checks.json').exists():
        sample.make(out,revision=REV,seat=SEAT,pocket_probe=pockets)
    pack=q.module('matched_fit_kit',HERE.parent/'prototype-d210/pack_fit.py')
    pack.pack(out,args.export_to,revision=REV,kit_name=KIT,support=HERE,drawing_fn=drawing,
              pocket_depth=3.70,floor_under_pilot=1.80,kit_date=(2026,12,10))
    if not args.export_to:
        for name,svg in drawing(out).items():pack.write_once(out/name,svg.encode('utf-8'))


if __name__=='__main__':
    main()
