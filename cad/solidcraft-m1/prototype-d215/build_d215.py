"""D2.15 straight outside lips. Registered D2.12 millimetres, +Y rear, +Z up."""
import argparse
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'prototype-d213'))
import manifold3d as md
import build_d213 as prior

REV = 'D2.15'
ROOT, old, q, fit, frozen = prior.ROOT, prior.old, prior.q, prior.fit, prior.frozen


def lips():
    # Join the side returns. The continuous outer bevel clears the Ethernet
    # press tab which begins at Y58.10, Z9.40. The flat stop is at Y57.54.
    yield 'base', 'Continuous external sill lip', [(-84.2,72.2)], [
        [57.54,8.50],[58.41,8.50],[58.41,8.80],[58.00,9.21],[58.00,9.50],[57.54,9.50]]
    yield 'lid', 'External lid lip', [(-83.74,71.74)], [
        [57.54,33.30],[58.41,33.30],[58.41,34.50],[57.54,34.50]]


def fine_arc(original,native):
    # The default GLB export leaves a visible polygon at the arc. Retain the
    # locked roof, reproduce the same outer lip and cut at finer resolution.
    # Match the locked print mesh ends before converting back to float32.
    left,right=[h.position[0] for h in original.ray_cast([-90,58,34.31],[79,58,34.31])]
    q.near([left,right],[-83.74,71.74],.00002)
    lip=q.box([left,57.54,33.30],[right,58.41,34.50])
    tool=md.Manifold.cylinder(1.30,4.8,4.8,256).rotate([-90,0,0]).translate([41.30,57.40,29.60])
    model=(original+lip)-tool
    cut=original-model
    assert .129<cut.volume()<.133
    assert (cut-q.box([40.3,57.39,34.29],[42.3,58.42,34.41])).volume()<.0001
    assert fit.f.shape_error(model,native)<.09
    assert (model-native).volume()<.001
    assert (native-model-q.box([38.23,57.39,33.29],[44.37,58.42,34.41])).volume()<.001
    return model


def prints(out,added):
    return prior.prints(out,added,refine_lid=fine_arc)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    out = ap.parse_args().output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Use a new directory below build/ with assertions enabled.')
    cli,slicer,versions = old.prev.prior.cad_build.toolchain()
    old.parent.d1.c.EXECUTABLE = str(cli)
    board = out/'board-study/mac-board-reference.glb'
    board.parent.mkdir(parents=True)
    shutil.copyfile(frozen(board.name,'reference'),board)
    # SOURCE jack axis X41.30 Z29.60. The R4.80 circular segment clears
    # the 9.10 mm collar by 0.25 radially and nicks the shelf by 0.10.
    relief = old.prev.prior.d.d26.cyl(prior.FILES['lid'][0],'cut',[41.30,57.40,29.60],
        9.60,1.30,'Concentric audio plug relief R4.80','Y')
    with patch.object(prior,'REV',REV):
        added = prior.native(out,board,versions,profiles=lips,label_text='D2.15 exterior panel stops',code='d215',cuts=[relief])
        rows = prints(out,added)
    old.parent.slice_parts(out,rows,slicer,revision=REV,source=frozen,shifts={})
    with patch.object(fit,'REV',REV):
        report = fit.run(out, relieved_lip=True)
    q.write(out/'fit-validation.json',report)


if __name__ == '__main__':
    main()
