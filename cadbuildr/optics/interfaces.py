"""Optomechanics interfaces and mate rules.

Every anchor's +Z is the outward normal of the face it sits on, or the
direction of travel / the optical axis for axis-style anchors.

* ``TappedHole(thread, depth, grid)``: a tapped hole on a breadboard, table,
  post, mount or stage (+Z out of the face). ``StudEnd`` (one half of a
  double-ended setscrew), stdlib ``ScrewHead`` (cap screws, thumbscrews)
  mate it rigidly, same thread.
* ``TableSurface(grid, pitch, thread)``: the top of a breadboard / table,
  origin at hole (0, 0), +X along the rows. ``TableFoot(d)`` (pedestal
  bases, stage bases) sits on it with a **planar** joint (``dx``, ``dy``,
  ``angle``), so a pedestal and fork go anywhere, like on the real table.
* ``Post(d, length)`` (post bottom, +Z up the post) in ``PostBore(d, lo,
  hi)`` (holder bore floor, +Z up out of the bore): a **slider** (height
  adjustment) limited to the range the thumbscrew can still clamp.
* ``SMThread(series, gender, length)``: SM05 / SM1 / SM2 threads. Female:
  origin on the mouth face, +Z out of it; male: origin on the shoulder,
  +Z toward the tip. A **slider** along the thread axis (a retaining ring
  or a tube screws in to any depth), limited by the engaged length; offset
  0 = male shoulder on the female mouth.
* ``OpticSeat(d, max_thickness)`` (mount lip or ring face, +Z toward the
  optic) and ``OpticFace(d, thickness)`` (an optic's rim plane, +Z out of
  the optic): rigid, the optic diameter must fit the seat.
* ``CageRodBore(system, d, thickness)`` (cage plate / cube rod hole, origin
  on the front face, +Z forward along the rod) with ``CageRod(d, length)`` (rod axis from end A, +Z along the rod): a **slider** -- a plate
  slides along its rods, limited to the rod length; or ``CageRodEnd`` (a
  rod end set flush in the front face): rigid.
* ``PedestalFlange(d)`` (top of a Ø1.25" pedestal base, +Z up) under
  ``ForkJaw(d)`` (the jaw underside of a clamping fork, +Z down): a
  **revolute** joint, the fork swivels 360 degrees about the pedestal.
* ``StageCarriage`` rides ``StageRail`` (translation stages, +Z along the
  travel): a slider limited to the stage travel.
* ``FibrePort(connector)`` (a fibre receptacle face, +Z out along the
  ferrule axis) takes ``FibrePlug(connector)`` (a connector's ferrule end
  face, +Z back along the cable): rigid; FC/PC, FC/APC and SMA do not
  mix (an FC/APC plug in an FC/PC port is refused).
* ``CollimatorBody(d, length)`` (front end of a collimator housing, +Z
  along the beam) in ``CollimatorBore(d, depth)`` (adapter front face, +Z
  out): a **slider** -- the housing slides in its clamp bore, limited so
  the bore stays filled.
* ``XYCarrier`` (an XY translator's moving ring, +Z along the beam) in
  ``XYSeat`` (its frame): a **planar** joint (``dx``, ``dy``); the
  assembly checks the travel.
"""

from __future__ import annotations

from typing import Any

from cadbuildr.foundation.interfaces import Interface, Mate, mate_rule, same_value
from cadbuildr.foundation.interfaces import ScrewHead
from cadbuildr.foundation.interfaces.connect import owner_of

__all__ = [
    "CageRod",
    "CageRodBore",
    "CageRodEnd",
    "CollimatorBody",
    "CollimatorBore",
    "FibrePlug",
    "FibrePort",
    "ForkJaw",
    "OpticFace",
    "OpticSeat",
    "PedestalFlange",
    "Post",
    "PostBore",
    "SMThread",
    "StageCarriage",
    "StageRail",
    "StudEnd",
    "TableFoot",
    "TableSurface",
    "TappedHole",
    "XYCarrier",
    "XYSeat",
    "same_thread",
]


def same_thread(a: Any, b: Any) -> bool:
    """``"8-32"`` == ``"#8-32"``; ``None`` matches anything."""
    if a is None or b is None:
        return True
    return str(a).lstrip("#").upper() == str(b).lstrip("#").upper()


class TappedHole(Interface):
    """A tapped hole (+Z out of the face; the thread runs along -Z).
    ``grid``: the grid name when the hole belongs to a hole pattern."""

    PARAMS = ("thread", "depth", "grid")
    ROLE = "female"
    AXISYMMETRIC = True


class StudEnd(Interface):
    """One end of a double-ended setscrew stud: origin at the stud's middle,
    +Z along the half that enters the mating tapped hole; ``length`` of that half."""

    PARAMS = ("thread", "length")
    ROLE = "male"
    AXISYMMETRIC = True


class TableSurface(Interface):
    """Top face of a breadboard / optical table, origin on hole (0, 0), +X
    along the rows, +Y along the columns, +Z up."""

    PARAMS = ("grid", "pitch", "thread", "rows", "cols")
    ROLE = "female"


class TableFoot(Interface):
    """Underside of something that stands on a table (pedestal, stage base),
    +Z down into the table."""

    PARAMS = ("d",)
    ROLE = "male"


class Post(Interface):
    """A Ø1/2" (or pillar) post: origin at the bottom end, +Z up the post."""

    PARAMS = ("d", "length")
    ROLE = "male"
    AXISYMMETRIC = True


class PostBore(Interface):
    """A post holder bore: origin on the bore floor, +Z up out of the bore.
    ``lo`` / ``hi``: the post-bottom heights above the floor the thumbscrew
    clamps over (``lo`` < 0 when the post may pass through the floor)."""

    PARAMS = ("d", "lo", "hi")
    ROLE = "female"
    AXISYMMETRIC = True


class SMThread(Interface):
    """An SM-series (40 TPI) thread: ``series`` SM05 / SM1 / SM2,
    ``gender`` male / female, ``length`` of thread; ``shouldered`` males
    (tube ends, adapters) stop on their shoulder, plain males (retaining
    rings, couplers) screw in to any depth."""

    PARAMS = ("series", "gender", "length", "shouldered")
    ROLE = "neutral"
    AXISYMMETRIC = True


class OpticSeat(Interface):
    """Where an optic rests (a mount lip, a retaining ring face): +Z toward
    the optic. ``max_thickness``: the longest optic the seat takes."""

    PARAMS = ("d", "max_thickness")
    ROLE = "female"
    AXISYMMETRIC = True


class OpticFace(Interface):
    """The rim plane of an optic's face: +Z out of the optic."""

    PARAMS = ("d", "thickness")
    ROLE = "male"
    AXISYMMETRIC = True


class CageRodBore(Interface):
    """A cage rod hole through a plate / into a cube: origin on the front
    face, +Z forward along the rod; ``thickness`` of the material it crosses."""

    PARAMS = ("system", "d", "thickness")
    ROLE = "female"
    AXISYMMETRIC = True


class CageRod(Interface):
    """A cage rod axis: origin at end A, +Z along the rod to end B (Ø6 mm
    rods serve both the 30 mm and the 60 mm cage)."""

    PARAMS = ("d", "length")
    ROLE = "male"
    AXISYMMETRIC = True
    REVERSIBLE = True


class CageRodEnd(Interface):
    """A cage rod end face (+Z out of the end)."""

    PARAMS = ("d", "thread")
    ROLE = "male"
    AXISYMMETRIC = True


class PedestalFlange(Interface):
    """Top of a pedestal base flange (+Z up): a clamping fork's jaw bears on it."""

    PARAMS = ("d",)
    ROLE = "female"
    AXISYMMETRIC = True


class ForkJaw(Interface):
    """Underside of a clamping fork's jaw (+Z down onto the flange)."""

    PARAMS = ("d",)
    ROLE = "male"
    AXISYMMETRIC = True


class StageRail(Interface):
    """The fixed part of a translation stage: origin at mid travel, +Z along the travel, +X up."""

    PARAMS = ("kind", "travel")
    ROLE = "male"


class StageCarriage(Interface):
    """The moving platform of a translation stage, origin at mid travel."""

    PARAMS = ("kind", "travel")
    ROLE = "female"


class FibrePort(Interface):
    """A fibre connector receptacle (FC/PC, FC/APC, SMA): origin on the
    receptacle face at the ferrule axis, +Z out along the axis toward the
    plug. ``angle``: mechanical tilt of the ferrule bore (deg)."""

    PARAMS = ("connector", "angle")
    ROLE = "female"
    AXISYMMETRIC = True


class FibrePlug(Interface):
    """The ferrule end face of a fibre connector: +Z back along the cable,
    away from the port it plugs into."""

    PARAMS = ("connector",)
    ROLE = "male"
    AXISYMMETRIC = True


class CollimatorBore(Interface):
    """A plain clamp bore for a cylindrical collimator housing: origin on
    the front face, +Z out of it; ``depth`` of the bore."""

    PARAMS = ("d", "depth")
    ROLE = "female"
    AXISYMMETRIC = True


class CollimatorBody(Interface):
    """A cylindrical collimator housing: origin on its front (beam) end,
    +Z along the beam; ``length`` of the cylindrical barrel."""

    PARAMS = ("d", "length")
    ROLE = "male"
    AXISYMMETRIC = True


class XYSeat(Interface):
    """The frame side of an XY translator: origin on the ring axis at the
    neutral position, +Z along the beam."""

    PARAMS = ("travel",)
    ROLE = "female"


class XYCarrier(Interface):
    """The moving ring of an XY translator: origin on its axis, +Z along the beam."""

    PARAMS = ("travel",)
    ROLE = "male"


def _a_is_parent(ctx: Any) -> bool:
    """True when the rule's ``a`` side is the placed (parent) side."""
    if ctx.parent is None:
        return True
    try:
        return owner_of(ctx.a_node) is ctx.parent
    except Exception:  # pragma: no cover - preview without owners
        return True


# --------------------------------------------------------------------------- #
# tapped holes
# --------------------------------------------------------------------------- #


@mate_rule(StudEnd, TappedHole)
def stud_in_tapped_hole(stud, hole, ctx):
    """One half of a double-ended setscrew screwed into a tapped hole."""
    ctx.require(
        same_thread(stud.thread, hole.thread),
        f"stud {stud.thread} does not fit a {hole.thread} tapped hole",
    )
    if stud.length is not None and hole.depth is not None:
        if float(stud.length) > float(hole.depth) + 1e-6:
            ctx.warn(
                "stud_bottoms_out",
                f"{stud.thread} stud half {float(stud.length):.1f} mm is longer than the "
                f"{float(hole.depth):.1f} mm tapped depth: it bottoms out before the faces meet",
                fix="use a shorter stud or a deeper tapped hole",
            )
    return None


@mate_rule(ScrewHead, TappedHole)
def screw_in_tapped_hole(head, hole, ctx):
    """A cap screw or thumbscrew driven into a tapped hole."""
    ctx.require(
        same_thread(head.size, hole.thread),
        f"{head.size} screw does not fit a {hole.thread} tapped hole",
    )
    return None


@mate_rule(TableFoot, TableSurface, joint="planar")
def foot_on_table(foot, table, ctx):
    """A pedestal / stage base anywhere on a table top (dx, dy, angle)."""
    return None


# --------------------------------------------------------------------------- #
# posts
# --------------------------------------------------------------------------- #


@mate_rule(Post, PostBore, joint="slider", flip=False)
def post_in_holder(post, bore, ctx):
    """A post in a post holder: slides up and down (offset = post bottom
    above the bore floor) over the range the thumbscrew clamps."""
    ctx.require(
        same_value(post.d, bore.d, tol=0.35),
        f"Ø{post.d} mm post does not fit a Ø{bore.d} mm post holder",
    )
    if bore.lo is None or bore.hi is None:
        return None
    lo, hi = float(bore.lo), float(bore.hi)
    # rule order: a = post. Seen from the holder (parent) the post bottom
    # sits ``offset`` above the floor; seen from the post, the floor sits
    # at -offset.
    if _a_is_parent(ctx):
        return Mate(limits=(-hi, -lo))
    return Mate(limits=(lo, hi))


# --------------------------------------------------------------------------- #
# SM threads
# --------------------------------------------------------------------------- #


@mate_rule(SMThread, SMThread, joint="slider")
def sm_thread(a, b, ctx):
    """An SM-series male thread screwed into a female one (offset = how far
    the male shoulder sits past the female mouth; negative = deeper)."""
    ctx.require(
        str(a.series) == str(b.series),
        f"{a.series} and {b.series} threads do not screw together",
    )
    ctx.require(
        {a.gender, b.gender} == {"male", "female"},
        f"both threads are {a.gender}",
    )
    male, female = (a, b) if a.gender == "male" else (b, a)
    if male.shouldered:
        # A shouldered male (a tube end, an adapter) screws in until its
        # shoulder lands on the female mouth: rigid.
        if male.length is not None and female.length is not None:
            if float(male.length) > float(female.length) + 1e-6:
                ctx.warn(
                    "thread_bottoms_out",
                    f"{male.series} male thread {float(male.length):.1f} mm is longer than the "
                    f"{float(female.length):.1f} mm female thread: the shoulder does not land",
                    fix="use a deeper female thread or a shorter male thread",
                )
        return Mate(joint="rigid")
    if male.length is None or female.length is None:
        return None
    span = float(female.length) - float(male.length)
    if span < -1e-6:
        ctx.warn(
            "thread_short",
            f"{female.series} female thread {float(female.length):.1f} mm is shorter than "
            f"the {float(male.length):.1f} mm male part: it sticks out",
            fix="use a longer tube / mount or a thinner ring",
        )
        span = 0.0
    # Seen from either side the male goes deeper toward -Z (offset < 0);
    # offset 0 = male back face flush with the female mouth.
    return Mate(limits=(-span, 0.0))


# --------------------------------------------------------------------------- #
# optics in mounts
# --------------------------------------------------------------------------- #


@mate_rule(OpticFace, OpticSeat)
def optic_on_seat(face, seat, ctx):
    """An optic resting on a mount lip / against a retaining ring."""
    if face.d is not None and seat.d is not None:
        d, s = float(face.d), float(seat.d)
        ctx.require(d <= s + 0.15, f"Ø{d:.2f} mm optic does not fit a Ø{s:.2f} mm seat")
        ctx.require(d >= s - 1.0, f"Ø{d:.2f} mm optic falls through a Ø{s:.2f} mm seat")
    if face.thickness is not None and seat.max_thickness is not None:
        if float(face.thickness) > float(seat.max_thickness) + 1e-6:
            ctx.warn(
                "optic_too_thick",
                f"optic {float(face.thickness):.1f} mm thick; the mount takes "
                f"{float(seat.max_thickness):.1f} mm",
                fix="use a lens tube or a thicker mount",
            )
    return None


# --------------------------------------------------------------------------- #
# cages
# --------------------------------------------------------------------------- #


@mate_rule(CageRodBore, CageRod, joint="slider", flip=False)
def plate_on_rod(bore, rod, ctx):
    """A cage plate / cube rod hole on a rod: slides along it (offset =
    front face from rod end A), limited so the plate stays on the rod."""
    ctx.require(same_value(bore.d, rod.d, tol=0.1), f"Ø{rod.d} rod in a Ø{bore.d} hole")
    if rod.length is None or bore.thickness is None:
        return None
    lo, hi = float(bore.thickness), float(rod.length)
    # rule order: a = bore. Seen from the rod (parent), the plate front
    # face sits ``offset`` along the rod; seen from the plate, the rod
    # start sits at -offset.
    if _a_is_parent(ctx):
        return Mate(limits=(-hi, -lo))
    return Mate(limits=(lo, hi))


@mate_rule(CageRodBore, CageRodEnd, flip=False)
def rod_end_in_plate(bore, end, ctx):
    """A cage rod end set flush in a plate's front face (locked by its setscrew)."""
    ctx.require(same_value(bore.d, end.d, tol=0.1), f"Ø{end.d} rod in a Ø{bore.d} hole")
    return None


# --------------------------------------------------------------------------- #
# pedestals and stages
# --------------------------------------------------------------------------- #


@mate_rule(ForkJaw, PedestalFlange, joint="revolute")
def fork_on_pedestal(jaw, flange, ctx):
    """A clamping fork over a pedestal base: swivels 360 degrees (angle)."""
    ctx.require(
        same_value(jaw.d, flange.d, tol=0.5),
        f"fork for Ø{jaw.d} mm pedestals on a Ø{flange.d} mm base",
    )
    return None


@mate_rule(StageCarriage, StageRail, joint="slider", flip=False, equal=["kind"])
def stage_travel(carriage, rail, ctx):
    """A stage platform on its base: slides over +/- travel / 2."""
    if rail.travel is None:
        return None
    half = float(rail.travel) / 2.0
    return Mate(limits=(-half, half))


# --------------------------------------------------------------------------- #
# fibre connectors and collimators
# --------------------------------------------------------------------------- #


@mate_rule(FibrePlug, FibrePort, flip=False)
def plug_in_port(plug, port, ctx):
    """A connectorized fibre in its receptacle (FC/PC, FC/APC, SMA)."""
    ctx.require(
        str(plug.connector) == str(port.connector),
        f"a {plug.connector} connector does not fit a {port.connector} receptacle",
    )
    return None


@mate_rule(CollimatorBody, CollimatorBore, joint="slider", flip=False)
def collimator_in_bore(body, bore, ctx):
    """A collimator housing in a clamp bore: slides along it (offset =
    housing front end past the bore's front face), limited so the bore
    stays filled."""
    ctx.require(
        same_value(body.d, bore.d, tol=0.1),
        f"Ø{body.d} mm collimator does not fit a Ø{bore.d} mm bore",
    )
    if body.length is None or bore.depth is None:
        return None
    lo, hi = 0.0, float(body.length) - float(bore.depth)
    ctx.require(hi >= 0.0, f"{float(body.length):.1f} mm housing is shorter than the bore")
    if _a_is_parent(ctx):
        return Mate(limits=(-hi, -lo))
    return Mate(limits=(lo, hi))


@mate_rule(XYCarrier, XYSeat, joint="planar", flip=False)
def ring_in_xy_frame(carrier, seat, ctx):
    """The translating ring of an XY mount in its frame (dx, dy)."""
    return None
