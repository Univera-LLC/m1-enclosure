"""A corrupt STL must fail verification even with Python assertions disabled."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "tools/verify_release.py"


class FrozenRelease(unittest.TestCase):
    def test_released_kit_then_one_changed_byte(self):
        subprocess.run([sys.executable, VERIFY], check=True)
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
            manifest_path = project["published_manifest"]
            manifest = json.loads((ROOT / manifest_path).read_text(encoding="utf-8"))
            paths = [item["source"] for group in ("files", "companion_files")
                     for item in manifest.get(group, {}).values()]
            receipts = [manifest_path]
            if manifest["revision"]=="D2.15":
                previous=json.loads((ROOT/"release/d2.13-manifest.json").read_bytes())
                receipts.extend(("release/d2.11-manifest.json","release/d2.12-manifest.json","release/d2.13-manifest.json",previous["files"]["reference/d2.13/geometry.json"]["source"]))
            if manifest["revision"]=="D2.13":
                previous=json.loads((ROOT/"release/d2.12-manifest.json").read_bytes())
                receipts.extend(("release/d2.11-manifest.json","release/d2.12-manifest.json",previous["files"]["reference/d2.12/geometry.json"]["source"]))
            if manifest["revision"]=="D2.12":
                previous=json.loads((ROOT/"release/d2.11-manifest.json").read_bytes())
                receipts.extend(("release/d2.11-manifest.json",previous["files"]["reference/d2.11/geometry.json"]["source"]))
            if "engineering_manifest" in manifest:
                receipts.append(manifest["engineering_manifest"])
            if "previous_atlas_manifest" in manifest:
                receipts.append(manifest["previous_atlas_manifest"])
            if manifest["revision"] in {"D2.9","D2.10","D2.11"}:
                receipts.append("release/d2.8-m25-atlas-manifest.json")
                if manifest["revision"] in {"D2.10","D2.11"}:
                    receipts.append("release/d2.9-manifest.json")
                if manifest["revision"]=="D2.11":
                    receipts.append("release/d2.10-manifest.json")
            for name in ("project.json", *receipts, *paths):
                (dest / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, dest / name)
            parts = [next(p for p in paths if p.endswith(".stl") and "/m25-trial/" not in p)]
            if manifest.get("atlas_variant") == "M2.5":
                parts.append(next(p for p in paths if p.endswith("/03-base-M25-trial.stl")))
            for part in parts:
                with self.subTest(part=part):
                    with (dest / part).open("r+b") as damaged:
                        byte = damaged.read(1)[0]
                        damaged.seek(0)
                        damaged.write(bytes([byte ^ 1]))
                    failed = subprocess.run([sys.executable, "-O", VERIFY, "--root", dest],
                                            text=True, capture_output=True)
                    self.assertNotEqual(failed.returncode, 0)
                    self.assertIn(part, failed.stderr)
                    self.assertIn("published bytes differ", failed.stderr)
                    shutil.copyfile(ROOT / part, dest / part)
            if manifest["revision"] in {"D2.11","D2.12","D2.13","D2.15"}:
                # Do not mix changed parts with the prior release, even with a fresh hash.
                rev=manifest["revision"]; prior={"D2.15":"d2.13","D2.13":"d2.12","D2.12":"d2.11","D2.11":"d2.10"}[rev]
                part="04-vented-lid.stl" if rev in {"D2.13","D2.15"} else "02-flat-rear-panel.stl"
                previous=json.loads((ROOT/f"release/{prior}-manifest.json").read_bytes())
                route=f"downloads/{rev.lower()}/{part}"
                good=manifest["files"][route].copy()
                wrong=previous["files"][f"downloads/{prior}/{part}"]
                shutil.copyfile(ROOT/wrong["source"],dest/good["source"])
                manifest["files"][route].update(bytes=wrong["bytes"],sha256=wrong["sha256"])
                (dest/manifest_path).write_text(json.dumps(manifest),encoding="utf-8")
                failed=subprocess.run([sys.executable,"-O",VERIFY,"--root",dest],text=True,capture_output=True)
                self.assertNotEqual(failed.returncode,0)
                self.assertIn(f"incorrect {rev} matched parts",failed.stderr)
                shutil.copyfile(ROOT/good["source"],dest/good["source"])
                manifest["files"][route]=good
            if manifest["revision"] in {"D2.9","D2.10","D2.11","D2.12","D2.13","D2.15"}:
                # A fresh hash alone cannot make another print file the part shown in the atlas or kit.
                prefix = "downloads/" + manifest["revision"].lower() + "/"
                route = prefix + "03-monolithic-base.stl"
                entry = manifest["files"][route]
                wrong = manifest["files"][prefix+"04-vented-lid.stl"]
                shutil.copyfile(ROOT / wrong["source"], dest / entry["source"])
                entry.update(bytes=wrong["bytes"], sha256=wrong["sha256"])
                (dest / manifest_path).write_text(json.dumps(manifest), encoding="utf-8")
                failed = subprocess.run([sys.executable, "-O", VERIFY, "--root", dest], text=True, capture_output=True)
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn("wrong printable base", failed.stderr)


if __name__ == "__main__":
    unittest.main()
