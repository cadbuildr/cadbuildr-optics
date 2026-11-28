# cadbuildr-optics

## Summary

Optomechanics as a CADbuildr library (`pip install cadbuildr-optics`,
`import cadbuildr.optics`, library id `optics`), compatible with the
Thorlabs-style ecosystem: Ø1/2" posts, SM-threaded mounts and lens tubes,
30 mm and 60 mm cages, metric (M4 / M6, 25 mm grid) and imperial (8-32 /
1/4"-20, 1" grid) families. Dimensions come from the public Thorlabs
catalogue pages (cited in each docstring and in `tables.py`); vendor part
numbers are used **for compatibility only** ("TR2-compatible post"). No
vendor CAD files are used or shipped. Drawing values no page states are
marked `Estimated` in the docstrings and in each part's BOM record.

| Area | Items |
|---|---|
| Breadboards (`breadboards.py`) | `Breadboard` (MB-series: 12.7 mm, tapped through grid with countersinks, corner counterbores), `OpticalTableEnvelope` (honeycomb table / breadboard envelope with the real grid) |
| Posts (`posts.py`) | `OpticalPost` (TR), `PillarPost` (RS), `SetscrewStud`, `PostHolder` (PH: bore, relief cut, thumbscrew tap), `PedestalPostHolder` (PH-E), `Thumbscrew`, `PedestalBaseAdapter` (BE1), `ClampingFork` (CF038/125/175), `PostAssembly` |
| Mounts (`mounts.py`) | `FixedLensMount` (LMR05/1/2), `RetainingRing` (SMxRR), `KinematicMirrorMount` (KM100 / KM200-style: plates, pivot ball, two 1/4"-80 adjusters), `RotationMount` (RSP-style) |
| Cage (`cage.py`) | `CageRod` (ER), `CagePlate` (CP33 / 60 mm), `CageCube` (C4W / LC6W) |
| Lens tubes (`tubes.py`) | `LensTube` (SMxLyy), `LensTubeCoupler`, `ThreadAdapter` |
| Stages (`stages.py`) | `TranslationStage` (MT1 ball-bearing / DT12 dovetail envelopes, real taps, limited travel) |
| Optics (`elements.py`) | `PlanoConvexLens` (LA), `BiConvexLens` (LB), `SphericalLens`, `FlatMirror`, `BeamsplitterCube` |
| Paraxial (`paraxial.py`) | thick-lens `lensmaker`, ABCD `system_matrix`, `afocal_spacing`, `collimation`, `beam_path_issues` |
| Demos (`demos.py`) | `MountedLens`, `BeamExpander` (3x Keplerian on a breadboard), `CageCollimator` |

Interfaces (`interfaces.py`) make everything assemble with `connect`:
`TappedHole` (grid holes, post / mount taps) with `StudEnd` and stdlib
`ScrewHead`; `TableSurface` / `TableFoot` (planar: a pedestal anywhere on
the table); `Post` / `PostBore` (**slider**: post height, limited to the
clamping range); `SMThread` (slider: rings and couplers screw in to any
depth; shouldered spigots are rigid); `OpticSeat` / `OpticFace`;
`CageRodBore` / `CageRod` (**slider**: plates slide along rods) and
`CageRodEnd`; `PedestalFlange` / `ForkJaw` (revolute: the fork swivels);
`StageRail` / `StageCarriage` (slider limited to the travel). Every optic,
mount and plate has an `optical_axis` anchor (+Z along the beam).

```python
from cadbuildr.foundation import show
from cadbuildr.optics import BeamExpander

bx = BeamExpander(f1="LA1131 f=50", f2="LA1433 f=150")
print([(i["code"], i["message"]) for i in bx.check() if i["code"].startswith("optics.")])
# optics.afocal: afocal: 2.996x beam expansion
show(bx)
```

```bash
python -m cadbuildr.foundation.library manifest cadbuildr.optics
echo '{"item": "optics:PostAssembly", "inputs": {"post": 75, "height": 10}}' | python -m cadbuildr.foundation.library eval
```

### Remaining simplifications

- **Threads are cosmetic** (SM, 8-32 / M4, 1/4"-20 / M6, 1/4"-80, 4-40):
  external threads at the UNS-2A / ISO major diameter, internal ones bored
  at the minor (tap-drill) diameter; thread data is recorded on
  `part.threads`. A helical sweep per tapped hole is too heavy for grids;
  fix: a kernel "cosmetic thread" annotation.
- **Envelopes**: `OpticalTableEnvelope` (no honeycomb core), stage base /
  platform / actuator (no bearings, dovetail, springs or lead screw).
- **Kinematic tip / tilt is not a joint** (foundation has no two-axis
  joint); the plates are at the neutral position, springs not drawn.
- **Knurls** (thumbscrews, adjusters, rotation bezel) are plain cylinders;
  the thumbscrew spring plunger and pedestal magnets are internal and not
  drawn; the cage cube has no rod holes on its side ports.
- **Optic contact**: an optic seats on its rim plane, not on the lip's
  contact circle on the sphere (< 0.4 mm for the catalogue lenses).
- **Grid rendering cost**: a 300 x 300 mm board with countersunk holes
  takes ~40 s in the reference kernel; `hole_detail="plain"` / `"none"`
  for layouts.

Agent recipes: [`SKILL.md`](SKILL.md) (mirror:
`threepointo/skills/libraries/cadbuildr_optics.md`). Content plan:
`docs/specs/plan_library-content_00003/packages/optics.md`.

## Tags

cad, python, library, optics, optomechanics, breadboard, optical-post, lens-mount, kinematic-mount, cage-system, lens-tube, translation-stage, lens, paraxial

## Status

yellow

## Guidelines

- Every dimension comes from a cited catalogue page or standard (in
  `tables.py` and the docstrings); anything else is listed as `Estimated`.
- Vendor part numbers appear only as "compatible with"; no vendor CAD or
  drawings are copied or shipped.
- Parts are placed with `ground` / `connect` on interfaces, never with
  transforms; height, cage position, thread depth and stage travel are
  limited slider joints.
- Every documented option builds; bad inputs raise named errors
  (`OutOfRange`, `UnknownSize`, `ThreadMismatch`, `OpticsError`,
  `BeamPathError`, all `ValueError`s).
- Additive solids stay disjoint and cuts stay inside material, so
  `volume_mm3()` (BOM mass, tests) is exact; the kernel test checks it.
- Self-contained (no monorepo-only imports) so it can move to its own
  repository as-is.

## Dependencies

### Upstream

- `cadbuildr-foundation` (library configurables, interfaces, anchors, checks)
- `cadbuildr-stdlib` (`standards.threads`: tap drills, major / minor
  diameters for 8-32, 4-40, 1/4"-20, M4, M6; stdlib screws mate the
  `TappedHole`s through their `ScrewHead`)

### Downstream

- None yet (planned: laser / fibre benches, spectrometer projects, robotics
  camera mounts).
