---
name: cadbuildr-optics
description: Optomechanics with cadbuildr.optics, compatible with the Thorlabs-style ecosystem — breadboards (M6 on 25 mm / 1/4"-20 on 1") and optical-table envelopes, Ø1/2" posts, studs, post holders with height as a slider, pedestal holders and clamping forks, SM05/SM1/SM2 lens mounts, retaining rings, lens tubes, kinematic (KM100/KM200-style) and rotation mounts, 30/60 mm cage rods, plates (slide on rods) and cubes, translation stage envelopes, spherical lenses as true solids, mirrors, beamsplitter cubes, and paraxial checks (lensmaker, ABCD, afocal spacing, collimation, beam coaxiality).
---

# cadbuildr-optics

Use it for anything on an optical table: a lens on a post, a mirror in a
kinematic mount, a cage system, a beam path. Never draw a post as a plain
cylinder, never place a mount by coordinates, never guess a lens spacing:
the parts carry the real taps / threads / bores and interfaces, `connect`
stacks them, and the paraxial checks tell you whether the beam is
coaxial, afocal or collimated. Needs `cadbuildr-foundation`,
`cadbuildr-stdlib`.

```python
from cadbuildr.foundation import show
from cadbuildr.optics import BeamExpander, CageCollimator

bx = BeamExpander(f1="LA1131 f=50", f2="LA1433 f=150")       # 3x on an MB3045/M-style board
print([i["message"] for i in bx.check() if i["code"] == "optics.afocal"])  # afocal: 2.996x
show(bx)
CageCollimator(lens="LA1131 f=50", rod_length=76.2)           # source plate at the focal point
```

Systems: `metric` (M4 top / M6 base, 25 mm grid) and `imperial` (8-32 /
1/4"-20, 1" grid). Lengths in mm. Catalogue names are accepted where
there is a table (`OpticalPost("imperial", "TR3")`).

## Stack a lens on a breadboard

```python
from cadbuildr.foundation import Assembly
from cadbuildr.optics import Breadboard, SetscrewStud, PostAssembly, MountedLens

class Station(Assembly):
    def __init__(self):
        self.board = Breadboard("metric", 300, 450)            # hole_detail="none" for speed
        self.ground(self.board)
        stud = SetscrewStud("M6")                             # table stud
        self.connect(stud.interface("end_a"), self.board.hole(5, 2))   # grid hole (col, row)
        self.post = PostAssembly("metric", post=50, holder=50, height=16.5)
        self.connect(self.post.interface("base"), stud.interface("end_b"))
        self.lens = MountedLens("LA1131 f=50")                # LMR1-style mount + lens + ring
        self.connect(self.lens.interface("mount"), self.post.interface("mount"))
```

- `board.hole(i, j)` binds the `TappedHole` of grid hole (col i along X,
  row j along Y) on demand; `board.interface("surface")` (`TableSurface`)
  takes any `TableFoot` with a planar joint: `connect(ped.interface("foot"),
  board.interface("surface"), dx=..., dy=..., angle=0)` (dx, dy from hole
  (0, 0); `board.grid_offset(x, y)`).
- Post height: `connect(post.interface("post_axis"), holder.interface("bore"),
  offset=h)` — a slider limited to `holder.clamp_range`; `PostAssembly`
  raises `OutOfRange` outside it.
- `PedestalPostHolder` + `ClampingFork("CF125")`: `connect(fork.interface("jaw"),
  ped.interface("flange"), angle=...)` (revolute); the pedestal bore runs
  through (floor = 0), so a post sits `holder.floor` (6.35 mm) lower than
  in a standard holder at the same offset.

## Mounts, threads, optics

```python
FixedLensMount("SM1", "metric")      # seat (OpticSeat), thread (SMThread female), mount (TappedHole)
RetainingRing("SM1")                 # connect(ring.interface("thread"), mount.interface("thread"), offset=-2)
KinematicMirrorMount("1in")          # exposes mount, seat; .front / .back / .adjusters
RotationMount("SM1", angle=30)       # revolute rotor, exposes thread
LensTube("SM1", depth=25.4)          # female (top), male (shouldered spigot, rigid), seat
LensTubeCoupler("SM1"); ThreadAdapter("SM1 to SM05")
PlanoConvexLens("LA1433 f=150", flat_first=True)   # .focal_length .bfl .ffl .surfaces()
BiConvexLens("LB1471 f=50"); SphericalLens(R1=50, R2=-50, ct=4, d=25.4)  # 0 = flat
FlatMirror("1in"); BeamsplitterCube("1in")
```

- Optic in a mount: `connect(lens.interface("face_1"), mount.interface("seat"))`;
  `face_1` / `face_2` are the rim planes of each side.
- `SMThread`: same series, one male one female; rings / couplers slide
  (offset 0 = flush, negative = deeper); shouldered males are rigid.
  `ring_offset(...)` computes the offset that lands a ring on an optic.

## Cage

```python
plate = CagePlate("30mm"); rods = [CageRod(76.2) for _ in range(4)]
for k, r in enumerate(rods): asm.connect(r.interface("end_b"), plate.interface(f"rod_{k}"))
cage_on_rods(asm, CagePlate("30mm"), rods, offset=30)   # slides; limited to the rod length
```

Rods are flush with the first plate's front face and run back (-Y). The
other bores of a sliding plate ride on their rods (no extra joint).
`CageCube` ports: `port_front/back/left/right` (SM female); `platform`
tap on top.

## Stages

`TranslationStage("ball" | "dovetail", system, position=mm)` — envelopes,
real platform taps (`top_<k>`, 7 for MT1-style), slider limited to
+/- 6.35 mm; `foot` is a `TableFoot`.

## Paraxial checks

```python
from cadbuildr.optics import beam_path_issues, lens_train, system_matrix, afocal_spacing, collimation
def __checks__(self):        # in your Assembly
    return beam_path_issues(self, [("l1", self.l1.lens), ("l2", self.l2.lens)])
```

`optics.off_axis`, `optics.height`, `optics.tilt` (warnings), mirrors fold
the beam (`is_mirror`). Demos add `optics.afocal` (with `move_lens_2_mm`)
and `optics.collimation` (with `move_source_mm`). Lenses report
`optics.focal_length` (info) and warn when the lensmaker value misses the
catalogue by > 2 %.

## Gotchas

- Mount frame: mounting face z = 0, beam along +Y; optic frame: axis +Z.
- `Breadboard` default draws countersunk holes (slow for big boards in the
  kernel): `hole_detail="plain"` or `"none"`.
- Threads are cosmetic (major / minor diameters); `part.threads` lists them.
- `LA1951` (11.7 mm thick) is thicker than an LMR1 seat (7.1 mm): the seat
  rule warns `optic_too_thick`; use a lens tube.
