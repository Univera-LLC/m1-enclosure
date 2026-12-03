"""Pack the verified PD-aligned case, including its matching saddle, panel and lid."""
import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--publish-to',type=Path)
    args = parser.parse_args()
    from draw import drawings
    pack = run_path(str(HERE.parent/'prototype-d210/pack_fit.py'))['pack']
    pack(args.candidate.resolve(), args.publish_to, revision='D2.11', kit_name='d211-pd-cold-fit.zip',
         support=HERE, drawing_fn=drawings)
