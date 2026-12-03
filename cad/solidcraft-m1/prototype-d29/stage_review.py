"""Stage a private review web root with only the review files and the linked trial outputs."""
import argparse
import html
from html.parser import HTMLParser
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.internal=set()
    def handle_starttag(self, tag, attrs):
        for k,value in attrs:
            if k not in ('href','src') or not value:continue
            url=urlsplit(value)
            if not url.scheme and not url.netloc and url.path:self.internal.add(unquote(url.path))

def stage(cad,review,site):
    if cad.parent!=review.parent or site.exists():raise ValueError('Supply sibling candidate/review directories and a fresh site directory')
    rows={review/name for name in ('index.html','model.html','footprint.svg','cross-section.svg','review-geometry.json')}
    rows|={cad/name for name in ('d29-compact-cold-fit.zip','d29-assembly.step','d29-printable.step','d29-workbench.sc',
                                  'fit-validation.json','cad-validation.json','FIT-FIRST.md','LICENSE','CREDITS.txt','THIRD_PARTY.md')}
    rows.update((cad/'print').glob('0[1-4]-*.stl'))
    rows.update(cad/'print'/n for n in ('stl-checks.json','slice-checks.json'))
    for p in rows:
        if not p.is_file() or p.is_symlink():raise ValueError(f'Missing or unexpected file: {p.name}')
    for p in sorted(path for path in rows if path.suffix=='.html'):
        doc=Links();doc.feed(p.read_text(encoding='utf-8'))
        for link in doc.internal:
            if (p.parent/link).resolve() not in rows:raise ValueError(f'Unaudited review link: {link}')
    site.mkdir(parents=True)
    for p in rows:
        dst=site/p.relative_to(cad.parent);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    target=html.escape(review.name)+'/index.html'
    (site/'index.html').write_text(f'<!doctype html><html lang="uk"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={target}"><title>D2.9</title><a href="{target}">Огляд D2.9</a></html>',encoding='utf-8')
    print(f'{len(rows)} files staged under {site}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('candidate','review','site'):parser.add_argument(arg,type=Path)
    a=parser.parse_args();stage(a.candidate.resolve(),a.review.resolve(),a.site.resolve())
