"""Assemble or verify the M2.5 print kit using only Python and the reviewed public files."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
STLS = ('00-M25-insert-gauge.stl', '06-board-M25-trial.stl', '03-base-M25-trial.stl')
DOCUMENTS = ('FIT-FIRST.md', 'axes.svg', 'mount-section.svg', 'checks.json', 'CREDITS.txt', 'LICENSE', 'THIRD_PARTY.md')
PACK_NAME = 'board-M25-trial.zip'


def pack_bytes(source):
    report = json.loads((source / 'checks.json').read_bytes())
    if (report['physical_status'] != 'NOT TESTED' or report['pilot_diameter_trial_mm'] != 3.2 or
        sorted(report['slices']) != sorted(STLS)):
        raise ValueError('The issued fit instructions require the verified 3.2 mm trial.')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name in (*STLS, *DOCUMENTS):
            raw = (source / name).read_bytes()
            if name in STLS:
                digest = hashlib.sha256(raw).hexdigest()
                row = report['slices'][name]
                if digest != report['sha256'][name] or digest != row['input_sha256'] or row['warnings']:
                    raise ValueError(f'Print and slice evidence differs: {name}')
            # Fixed timestamp, member order, OS and permissions keep the printable archive
            # reproducible across operating systems. The complete uncompressed kit is < 1 MB.
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 3, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, raw)
    return buffer.getvalue()


def write_pack(source, output):
    content = pack_bytes(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as target:
        target.write(content)
    return content


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    choose = parser.add_mutually_exclusive_group(required=True)
    choose.add_argument('--verify', action='store_true', help='rebuild in memory and compare the released kit')
    choose.add_argument('--output', type=Path, help='write to a new file')
    args = parser.parse_args()
    if args.verify:
        content = pack_bytes(HERE)
        if (HERE / PACK_NAME).read_bytes() != content:
            parser.exit(1, 'Released print kit does not match its source files.\n')
    else:
        content = write_pack(HERE, args.output)
    print(f'{PACK_NAME}: {len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()}')
