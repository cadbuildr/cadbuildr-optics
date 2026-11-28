"""Demo assemblies: a lens in its mount, a 3x Keplerian beam expander on
a breadboard, and a cage-mounted collimator. Each places every part with
``ground`` / ``connect`` and runs the paraxial checks in ``__checks__``:

* coaxiality of the beam path (:func:`~.paraxial.beam_path_issues`);
* the beam expander's afocal condition (system ``C`` = 0) from the real
  lens positions, with the spacing correction when it is off;
* the collimator's condition (``D`` = 0 from the source), with the source
  plate move that fixes it.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Literal

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, OneOf, assembly

from .breadboards import Breadboard
from .cage import CagePlate, CageRod, cage_on_rods, rod_positions
from .elements import PlanoConvexLens
from .errors import OutOfRange
from .mounts import LIP, FixedLensMount, RetainingRing
from .paraxial import (
    afocal_spacing,
    axis_pose,
    beam_path_issues,
    collimation,
    lens_train,
)
from .posts import (
    ClampingFork,
    OpticalPost,
    PedestalPostHolder,
    PostAssembly,
    SetscrewStud,
)
from .tables import IN, PLANO_CONVEX
from .tubes import LensTube

__all__ = ["BeamExpander", "CageCollimator", "MountedLens", "ring_offset"]

# The Ø1" plano-convex lenses an SM1 mount / tube takes.
PC_1IN = {k: v for k, v in PLANO_CONVEX.items() if abs(v["d"] - IN) < 0.1}

System = Literal["metric", "imperial"]


def ring_offset(
    female_length: float, ring_thickness: float, seat_to_mouth: float, optic_rim: float
) -> float:
    """``connect`` offset that screws a retaining ring (``thread`` slider,
    0 = ring flush with the mouth, negative = deeper) down onto an optic
    whose far rim plane is ``optic_rim`` above the seat, the seat being
    ``seat_to_mouth`` below the mouth."""
    back = -(seat_to_mouth - optic_rim)  # ring back face position from the mouth
    off = back + ring_thickness
    lo = -(female_length - ring_thickness)
    if off < lo - 1e-6 or off > 1e-6:
        raise OutOfRange(
            f"retaining ring: the optic leaves {seat_to_mouth - optic_rim:.2f} mm under the mouth; "
            f"the {ring_thickness:.2f} mm ring needs 0 .. {female_length - ring_thickness:.2f} mm"
        )
    return off


@assembly(
    category="Optics/Assemblies",
    name="Mounted lens",
    standard="Fixed lens mount + plano-convex lens + retaining ring (LMR1 + LA-series compatible)",
    configurations={k: {"model": k} for k in PC_1IN},
)
class MountedLens(Assembly):
    """A Ø1" plano-convex lens on the lip of a fixed SM1 mount, held by a
    retaining ring screwed down onto it (``thread`` slider at the offset
    where the ring meets the lens rim). Exposed: ``mount`` (post tap).

    Args:
        model: catalogue lens (Ø1").
        flat_first: flat face toward the source.
        system: post tap thread system.
    """

    def __init__(
        self,
        model: OneOf[PC_1IN] = "LA1131 f=50",
        flat_first: bool = False,
        system: System = "metric",
    ):
        self.mount = FixedLensMount("SM1", system)
        self.lens = PlanoConvexLens(model, flat_first)
        if abs(self.lens.d - self.mount.optic_d) > 0.2:
            raise OutOfRange(
                f'MountedLens: Ø{self.lens.d:.1f} mm lens in an SM1 (Ø1") mount'
            )
        self.ring = RetainingRing("SM1")
        self.ground(self.mount)
        self.connect(self.lens.interface("face_1"), self.mount.interface("seat"))
        self.ring_offset = ring_offset(
            self.mount.thickness - LIP,
            self.ring.thickness,
            self.mount.thickness - LIP,
            self.lens.edge_thickness,
        )
        self.connect(
            self.ring.interface("thread"),
            self.mount.interface("thread"),
            offset=self.ring_offset,
        )
        self.expose(self.mount.interface("mount"), "mount")
        self.height = self.mount.height
        # lens vertex 1 along the beam (+Y) from the mount's post tap axis
        self.vertex_y = LIP - self.lens.rim_offset - self.mount.thickness / 2.0


def _paraxial_report(
    kind: str,
    found: List[Dict[str, Any]],
    data: Dict[str, Any],
    message: str,
    warn: bool,
    fix: str,
):
    found.append(
        issue(
            "warning" if warn else "info",
            f"optics.{kind}",
            message,
            delta=data,
            fix=fix if warn else None,
        )
    )


@assembly(
    category="Optics/Assemblies",
    name="Beam expander on a breadboard",
    standard='3x Keplerian beam expander: f1 + f2 spacing from the thick-lens ABCD solution, Ø1/2" post system',
    configurations={
        "3x (f50 / f150)": {"f1": "LA1131 f=50", "f2": "LA1433 f=150"},
        "2x (f50 / f100)": {"f1": "LA1131 f=50", "f2": "LA1509 f=100"},
        "4x (f50 / f200)": {"f1": "LA1131 f=50", "f2": "LA1708 f=200"},
    },
)
class BeamExpander(Assembly):
    """Keplerian beam expander on an MB3045/M-compatible breadboard: lens 1
    (curved side to the collimated input) on a post in a post holder
    screwed to a grid hole with an M6 stud; lens 2 (flat side in, curved
    side to the expanded output) on a pedestal post holder held by a
    clamping fork, placed on the table surface (planar joint) at the
    spacing that makes the pair afocal -- f1 + f2 corrected for the lens
    thicknesses by the ABCD solution. Both post heights put the two
    optical axes at the same height.

    ``spacing_error`` (mm) shifts lens 2 off the afocal spacing, so the
    ``__checks__`` paraxial warning can be seen.

    Args:
        f1: input lens (short focal length).
        f2: output lens.
        beam_height: optical axis height above the breadboard top (mm).
        spacing_error: extra distance added to the afocal spacing (mm).
        hole_detail: breadboard hole drawing (``none`` for a fast preview).
    """

    def __init__(
        self,
        f1: OneOf[PC_1IN] = "LA1131 f=50",
        f2: OneOf[PC_1IN] = "LA1433 f=150",
        beam_height: Num(min=60, max=150, step=0.5) = 95.0,
        spacing_error: Num(min=-20, max=20, step=0.1) = 0.0,
        hole_detail: Literal["countersunk", "plain", "none"] = "countersunk",
    ):
        self.board = Breadboard("metric", 300.0, 450.0, hole_detail=hole_detail)
        self.ground(self.board)
        col, row = 5, 2
        # -- station 1: grid hole -> M6 stud -> post holder -> post -> mount
        self.stud_1 = SetscrewStud("M6")
        self.connect(self.stud_1.interface("end_a"), self.board.hole(col, row))
        self.lens_1 = MountedLens(f1, flat_first=False)
        post_len = 50.0
        holder_floor = 0.25 * IN
        h1 = beam_height - holder_floor - post_len - self.lens_1.height
        self.post_1 = PostAssembly("metric", post_len, 50.0, h1)
        self.connect(self.post_1.interface("base"), self.stud_1.interface("end_b"))
        self.connect(self.lens_1.interface("mount"), self.post_1.interface("mount"))
        # -- the afocal spacing from the placed lens 1
        p1, d1 = axis_pose(self.lens_1.lens, self)
        self.beam_origin, self.beam_dir = p1, d1
        lens2_proto = PlanoConvexLens(f2, flat_first=True)
        train1 = lens_train(self, [self.lens_1.lens], p1, d1)
        guess = self.lens_1.lens.focal_length + lens2_proto.focal_length
        self.afocal_vertex = afocal_spacing(train1, lens2_proto.surfaces(0.0), guess)
        # -- station 2: pedestal post holder on the table + clamping fork
        self.lens_2 = MountedLens(f2, flat_first=True)
        self.spacing_error = float(spacing_error)
        y_mount2 = (
            p1[1] + self.afocal_vertex + self.spacing_error - self.lens_2.vertex_y
        )
        x_mount2 = self.board.hole_xy(col, row)[0]
        if y_mount2 > self.board.length - 20.0:
            raise OutOfRange(
                f"BeamExpander: lens 2 at y = {y_mount2:.0f} mm runs off the {self.board.length:g} mm board"
            )
        self.pedestal = PedestalPostHolder("metric", 50.0)
        dx, dy = self.board.grid_offset(x_mount2, y_mount2)
        self.connect(
            self.pedestal.interface("foot"),
            self.board.interface("surface"),
            dx=dx,
            dy=dy,
            angle=0.0,
        )
        self.fork = ClampingFork("CF125", "metric")
        self.connect(
            self.fork.interface("jaw"),
            self.pedestal.interface("flange"),
            angle=math.radians(-90.0),
        )
        self.post_2 = OpticalPost("metric", post_len)
        h2 = h1 + holder_floor  # the pedestal bore runs through to the table
        self.connect(
            self.post_2.interface("post_axis"),
            self.pedestal.interface("bore"),
            offset=h2,
        )
        self.stud_2 = SetscrewStud("M4")
        self.connect(self.stud_2.interface("end_a"), self.post_2.interface("top_tap"))
        self.connect(self.lens_2.interface("mount"), self.stud_2.interface("end_b"))
        self.magnification = lens2_proto.focal_length / self.lens_1.lens.focal_length

    def __checks__(self):
        found = beam_path_issues(
            self, [("lens_1", self.lens_1.lens), ("lens_2", self.lens_2.lens)]
        )
        train = lens_train(
            self, [self.lens_1.lens, self.lens_2.lens], self.beam_origin, self.beam_dir
        )
        from .paraxial import system_matrix

        (A, B), (C, D) = system_matrix(train)
        f_sys = -1.0 / C if abs(C) > 1e-12 else math.inf
        # the move of lens 2 that makes the placed pair afocal
        n1 = len(self.lens_1.lens.surfaces())
        first, second = train[:n1], train[n1:]
        at_zero = [type(s)(s.z - second[0].z, s.R, s.n1, s.n2) for s in second]
        move = afocal_spacing(first, at_zero, second[0].z) - second[0].z
        data = {
            "C_per_mm": C,
            "magnification": round(abs(A), 4),
            "move_lens_2_mm": round(move, 3),
        }
        # |C| < 1e-5 /mm: residual focal length > 100 m, a collimated output
        off = abs(C) > 1e-5
        _paraxial_report(
            "afocal",
            found,
            data,
            (
                f"not afocal: system focal length {f_sys:.0f} mm; move lens 2 by {move:+.2f} mm along the beam"
                if off
                else f"afocal: {abs(A):.3f}x beam expansion"
            ),
            off,
            "set lens 2 at the afocal spacing (spacing_error = 0)",
        )
        return found


@assembly(
    category="Optics/Assemblies",
    name="Cage collimator",
    standard="30 mm cage (Ø6 mm ER rods, CP33-style plates) with an SM1 lens tube collimating a point source",
    configurations={
        "f50 on ER3 rods": {"lens": "LA1131 f=50", "rod_length": 3 * IN},
        "f25.4 on ER2 rods": {"lens": "LA1951 f=25.4", "rod_length": 2 * IN},
    },
)
class CageCollimator(Assembly):
    """Cage collimator: a front cage plate carries an SM1 lens tube with a
    plano-convex lens (flat side to the source, held by a retaining
    ring); four Ø6 mm rods run back to a source plate that **slides** on
    the rods (slider joint) to the lens's front focal point, so a point
    source at the source plate's front face leaves collimated. The cage
    stands on a Ø1/2" post in a post holder.

    ``source_error`` (mm) moves the source plate off focus, so the
    ``__checks__`` collimation warning can be seen.

    Args:
        lens: collimating lens (Ø1").
        rod_length: cage rod length (mm).
        source_error: extra source distance (mm, + = farther from the lens).
    """

    def __init__(
        self,
        lens: OneOf[PC_1IN] = "LA1131 f=50",
        rod_length: Num(min=25, max=305, step=0.5) = 3 * IN,
        source_error: Num(min=-10, max=10, step=0.1) = 0.0,
    ):
        self.front = CagePlate("30mm", "metric")
        self.ground(self.front)
        self.rods = [CageRod(rod_length) for _ in range(4)]
        for k, rod in enumerate(self.rods):
            self.connect(rod.interface("end_b"), self.front.interface(f"rod_{k}"))
        self.tube = LensTube("SM1", 0.5 * IN)
        self.connect(self.tube.interface("male"), self.front.interface("thread_front"))
        self.lens = PlanoConvexLens(lens, flat_first=True)
        if abs(self.lens.d - 1.0 * IN) > 0.2:
            raise OutOfRange('CageCollimator: the SM1 lens tube takes a Ø1" lens')
        self.connect(self.lens.interface("face_1"), self.tube.interface("seat"))
        self.ring = RetainingRing("SM1")
        off = ring_offset(
            self.tube.depth,
            self.ring.thickness,
            self.tube.depth,
            self.lens.edge_thickness,
        )
        self.connect(
            self.ring.interface("thread"), self.tube.interface("female"), offset=off
        )
        # source plate position for collimation, from the placed lens
        p, d = axis_pose(self.lens, self)
        self.beam_dir = [-v for v in d]  # from the lens back toward the source
        train = lens_train(self, [self.lens], p, d)
        need = collimation(0.0, train)  # source at the lens vertex, then move
        source_s = -need[
            "move_source"
        ]  # beam coordinate of the focal point (upstream: < 0)
        self.source_error = float(source_error)
        source_s -= self.source_error
        self.back = CagePlate("30mm", "metric")
        y_front_face = self.front.thickness
        y_source = p[1] + source_s
        # rod end A sits rod_length behind the front plate's front face
        offset = y_source - (y_front_face - float(rod_length))
        self.source_offset = offset
        cage_on_rods(self, self.back, self.rods, offset)
        self.post = PostAssembly("metric", 50.0, 50.0, 20.0)
        self.connect(self.post.interface("mount"), self.front.interface("mount"))
        self.rod_positions = rod_positions("30mm")

    def __checks__(self):
        found = beam_path_issues(self, [("source", self.back), ("lens", self.lens)])
        ps, ds = axis_pose(self.back, self, "thread_front")
        train = lens_train(self, [self.lens], ps, ds)
        c = collimation(0.0, train)
        off = abs(c["D"]) > 1e-4
        _paraxial_report(
            "collimation",
            found,
            {"D": c["D"], "move_source_mm": round(c["move_source"], 3)},
            (
                f"not collimated: move the source plate {c['move_source']:+.2f} mm along the rods"
                if off
                else "collimated: the source sits at the lens's front focal point"
            ),
            off,
            "slide the source plate to the front focal point (source_error = 0)",
        )
        return found
