"""Wave 2: fibre adapters and collimators, irises and filter mounts,
brackets and base plates, cage mounts (KCB1 / CXY1-style), rotation
platforms, the 16 mm cage and the beam-height planner.

Geometry is checked three ways: catalogue dimensions and bounding boxes
(``component_extents`` reads the built operations), closed-form volumes
against hand calculations, and every new part's closed-form volume
against a Monte-Carlo evaluation of its actual operations
(``_montecarlo``), which also flags cuts that remove nothing and
additions that overlap material."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.components import component_extents
from cadbuildr.foundation.interfaces import IncompatibleInterfaces, MateError

import cadbuildr.optics as O
from cadbuildr.optics._base import tap_volume
from cadbuildr.optics.paraxial import axis_pose
from cadbuildr.optics.posts import _chord_strip, cross_hole_volume

from _montecarlo import verify

IN = 25.4


def pos(component, assembly, anchor):
    return axis_pose(component, assembly, anchor)[0]


def zdir(component, assembly, anchor):
    return axis_pose(component, assembly, anchor)[1]


def size(part):
    e = component_extents(part)
    return [hi - lo for lo, hi in zip(e.lo, e.hi)]


# --------------------------------------------------------------------------- #
# Monte-Carlo check of every new part's geometry
# --------------------------------------------------------------------------- #

NEW_PARTS = [
    lambda: O.FibreAdapterPlate("SM1", "FC/PC"),
    lambda: O.FibreAdapterPlate("SM1", "FC/APC"),
    lambda: O.FibreAdapterPlate("SM05", "FC/APC"),
    lambda: O.FibreAdapterPlate("SM1", "SMA"),
    lambda: O.FibreConnectorEnvelope("SMA"),
    lambda: O.FibreCollimator(),
    lambda: O.CollimatorAdapter("metric"),
    lambda: O.LeverIris(3.0),
    lambda: O.FixedFilterMount(),
    lambda: O.RightAngleBracket("metric"),
    lambda: O.BasePlate("BA1"),
    lambda: O.BasePlate("BA2", "metric"),
    lambda: O.KCBBody(),
    lambda: O.KCBPlate(),
    lambda: O.FineAdjuster(),
    lambda: O.CageXYFrame(),
    lambda: O.CageXYRing(),
    lambda: O.RotationPlatformBase("metric"),
    lambda: O.RotationPlatformTop(),
    lambda: O.CagePlate("16mm", "imperial"),
    lambda: O.CageRod(2 * IN, "16mm"),
]


@pytest.mark.parametrize("make", NEW_PARTS, ids=lambda f: type(f()).__name__)
def test_closed_form_volume_matches_the_built_geometry(make):
    part = make()
    vol, sigma, report = verify(part)
    assert abs(vol - part.volume_mm3()) < 4.5 * sigma + 2e-4 * part.volume_mm3(), (vol, part.volume_mm3())
    for i, kind, region, before in report:
        if kind == "cut":
            assert before > 0.02, f"op {i}: cut removes nothing"
        elif i > 0:
            assert before < 0.005, f"op {i}: addition overlaps material"


# --------------------------------------------------------------------------- #
# fibre
# --------------------------------------------------------------------------- #


def test_fibre_adapter_plate_by_hand():
    p = O.FibreAdapterPlate("SM1", "FC/PC")
    assert p.compatible == "SM1FC" and p.thickness == 2.5  # S1FC disk 2.5 mm
    ro = (1.035 - 0.0011) * IN / 2  # SM1 UNS-2A external major
    t, H, rb, rf = 2.5, 8.5, 4.0, 1.27
    c = 0.2
    disk = math.pi * ro * ro * t - 2 * (math.pi * c * c * (ro - c / 3))  # two 45 deg chamfer rings
    boss = math.pi * rb * rb * (H - t)
    bore = math.pi * rf * rf * H
    key = 2.0 * (_chord_strip(rb, 1.1) - 2.6 * 2.2)  # 2.2 mm key slot, 2 mm deep
    dimples = 2 * math.pi * 0.5**2 * 0.8
    assert p.volume_mm3() == pytest.approx(disk + boss - bore - key - dimples, rel=1e-6)
    w, d, h = size(p)
    assert w == pytest.approx(2 * ro, abs=0.05) and h == pytest.approx(H, abs=1e-6)
    assert [t["series"] for t in p.threads] == ["SM1", "M8x0.75"]


def test_fc_apc_plate_has_the_4_degree_bore():
    pc, apc = O.FibreAdapterPlate("SM1", "FC/PC"), O.FibreAdapterPlate("SM1", "FC/APC")
    assert apc.angle == 4.0 and apc.compatible == "SM1FCA"
    th = math.radians(4.0)
    # same disk / boss / key; the tilted bore removes 1 / cos(4 deg) more
    extra = math.pi * 1.27**2 * 8.5 * (1 / math.cos(th) - 1)
    assert pc.volume_mm3() - apc.volume_mm3() == pytest.approx(extra, rel=1e-9)
    assert apc.fibre_end[1] == pytest.approx(-8.5 * math.tan(th))
    assert O.FibreAdapterPlate("SM05", "FC/APC").thickness == 1.5  # Ø1/2" FC/APC disk
    assert O.FibreAdapterPlate("SM1", "SMA").thickness == 3.2
    with pytest.raises(O.UnknownSize, match="FC/PC, FC/APC, SMA"):
        O.FibreAdapterPlate("SM1", "ST")
    with pytest.raises(O.UnknownSize):
        O.FibreAdapterPlate("SM2", "FC/PC")


class _Launch(Assembly):
    """FC adapter screwed into a 30 mm cage plate, patch cord plugged in."""

    def __init__(self, plate="FC/PC", plug="FC/PC", depth=-2.0):
        self.cage = O.CagePlate()
        self.adapter = O.FibreAdapterPlate("SM1", plate)
        self.plug = O.FibreConnectorEnvelope(plug)
        self.ground(self.cage)
        self.connect(self.adapter.interface("thread"), self.cage.interface("thread_front"), offset=depth)
        self.connect(self.plug.interface("plug"), self.adapter.interface("fibre"))


def test_fibre_plug_lands_on_the_rear_face_and_refuses_the_wrong_polish():
    a = _Launch()
    rear = pos(a.adapter, a, "optical_axis")
    tip = pos(a.plug, a, "ferrule_end")
    assert tip == pytest.approx(rear, abs=1e-9)  # ferrule end flush with the rear face
    # the adapter sits 2 mm inside the cage plate's SM1 mouth
    assert pos(a.adapter, a, "thread")[1] == pytest.approx(a.cage.thickness - 2.0)
    with pytest.raises(IncompatibleInterfaces, match="FC/APC connector does not fit a FC/PC"):
        _Launch("FC/PC", "FC/APC")
    with pytest.raises(MateError, match="outside its limits"):
        _Launch(depth=-8.0)  # deeper than the 8.9 mm plate thread allows a 2.5 mm disk


def test_collimator_slides_in_its_adapter():
    class Col(Assembly):
        def __init__(self, offset):
            self.cage = O.CagePlate()
            self.adapter = O.CollimatorAdapter()
            self.col = O.FibreCollimator()
            self.ground(self.cage)
            self.connect(self.adapter.interface("thread"), self.cage.interface("thread_front"))
            self.connect(self.col.interface("barrel"), self.adapter.interface("bore"), offset=offset)

    c = Col(5.0)
    front = pos(c.col, c, "optical_axis")
    assert front[1] == pytest.approx(c.cage.thickness + 5.0)
    assert zdir(c.col, c, "optical_axis") == pytest.approx([0, 1, 0], abs=1e-9)
    col = c.col
    assert col.d == 11.0 and col.focal_length == pytest.approx(11.29)
    assert col.lens_z - col.fibre_tip_z == pytest.approx(11.29)
    w, d, h = size(col)
    assert w == pytest.approx(11.0, abs=1e-6) and h == pytest.approx(18.2 + 5.0)
    with pytest.raises(MateError, match="outside its limits"):
        Col(15.0)  # the housing would leave the 7.6 mm bore
    with pytest.raises(MateError, match="outside its limits"):
        Col(-1.0)


def test_collimator_adapter_by_hand():
    a = O.CollimatorAdapter()
    ro, ri, t, c = (1.035 - 0.0011) * IN / 2, 5.52, 0.30 * IN, 0.2
    ring = math.pi * (ro * ro - ri * ri) * t - 2 * (math.pi * c * c * (ro - c / 3))
    tap = cross_hole_volume(0.089 * IN / 2, ro, ri, both_sides=False)  # 4-40 tap drill #43
    assert a.volume_mm3() == pytest.approx(ring - tap, rel=1e-5)


# --------------------------------------------------------------------------- #
# irises and filter mounts
# --------------------------------------------------------------------------- #


def test_lever_iris_aperture_and_lever():
    open_, shut = O.LeverIris(12.0), O.LeverIris(0.8)
    # closing the iris only grows the leaf annulus: pi (6^2 - 0.4^2) x 0.6 mm
    assert shut.volume_mm3() - open_.volume_mm3() == pytest.approx(math.pi * (36 - 0.16) * 0.6, rel=1e-9)
    assert shut.lever_angle == pytest.approx(-open_.lever_angle)
    assert O.iris_lever_angle(6.4) == pytest.approx(0.0)
    assert -35 < shut.lever_angle < open_.lever_angle < 35
    with pytest.raises(O.OutOfRange, match="0.8 .. 12"):
        O.LeverIris(13.0)
    w, d, h = size(open_)
    assert h == pytest.approx(0.50 * IN)


def test_lever_iris_screws_into_a_lens_tube():
    class Stack(Assembly):
        def __init__(self):
            self.tube = O.LensTube("SM1", IN)
            self.iris = O.LeverIris(4.0)
            self.ground(self.tube)
            self.connect(self.iris.interface("male"), self.tube.interface("female"))

    s = Stack()
    assert [type(j).__name__ for j in s.joints] == ["RigidJoint"]
    assert pos(s.iris, s, "male")[2] == pytest.approx(s.tube.length)


def test_fixed_filter_mount_by_hand():
    m = O.FixedFilterMount("metric")
    assert m.aperture == 23.9 and m.compatible == "FMP1/M"
    w, d, h = size(m)
    assert d == pytest.approx(0.35 * IN) and h == pytest.approx(0.87 * IN + 0.75 * IN)

    class Filter(Assembly):
        def __init__(self):
            self.mount = O.FixedFilterMount()
            self.mirror = O.FlatMirror("1in")  # Ø1" x 6 mm
            self.ground(self.mount)
            self.connect(self.mirror.interface("face_1"), self.mount.interface("seat"))

    f = Filter()
    assert not [i for i in f.check() if i["severity"] != "info"]
    assert pos(f.mirror, f, "face_2")[1] == pytest.approx(1.0 + 6.0)


# --------------------------------------------------------------------------- #
# brackets and base plates
# --------------------------------------------------------------------------- #


def test_base_plates_match_the_catalogue_outline():
    for model, w in (("BA1", 1.0), ("BA2", 2.0)):
        b = O.BasePlate(model)
        assert size(b) == pytest.approx([3 * IN, w * IN, 0.375 * IN], abs=1e-6)
    b = O.BasePlate("BA2")
    L, W, T, r = 3 * IN, 2 * IN, 0.375 * IN, 0.5
    plate = (L * W - (4 - math.pi) * r * r) * T
    relief = L * 0.60 * IN * 0.03 * IN
    clear = 0.266 * IN
    slots = 2 * ((2.40 * IN - clear) * clear + math.pi * clear**2 / 4) * T
    taps = 5 * tap_volume("1/4-20", 0.25 * IN)
    assert b.volume_mm3() == pytest.approx(plate - relief - slots - taps, rel=1e-7)
    assert len([i for i in b.interfaces if i.group and i.group.value == "top"]) == 5


def test_right_angle_bracket_by_hand_and_holes():
    b = O.RightAngleBracket()
    assert size(b) == pytest.approx([3.0 * IN, 2.5 * IN, 3.0 * IN], abs=1e-6)
    W, D, H, t = 3 * IN, 2.5 * IN, 3 * IN, 0.5 * IN
    clear, cbd, cbh = 0.266 * IN, 0.438 * IN, 0.26 * IN
    stadium = lambda w, l: (l - w) * w + math.pi * w * w / 4  # noqa: E731
    vol = W * (D * t + t * (H - t))
    vol -= 7 * tap_volume("1/4-20", t, through=True)
    vol -= 4 * stadium(clear, 0.57 * IN) * t + 2 * stadium(clear, 1.30 * IN) * t
    vol -= 4 * (math.pi * (clear / 2) ** 2 * (t - cbh) + math.pi * (cbd / 2) ** 2 * cbh)
    assert b.volume_mm3() == pytest.approx(vol, rel=1e-9)
    groups = {}
    for i in b.interfaces:
        if i.group:
            groups[i.group.value] = groups.get(i.group.value, 0) + 1
    # AP90: seven taps, four slots, two counterbores on the face; two slots
    # and two counterbores on the base
    assert groups == {"face": 7, "face_slots": 4, "face_cb": 2, "base_slots": 2, "base_cb": 2}
    assert O.RightAngleBracket("metric").thread == "M6"


def test_post_holder_on_a_base_plate():
    class Base(Assembly):
        def __init__(self):
            self.base = O.BasePlate("BA2", "metric")
            self.stud = O.SetscrewStud("M6")
            self.post = O.PostAssembly("metric", 50, 50, 20)
            self.ground(self.base)
            self.connect(self.stud.interface("end_a"), self.base.interface("tap_3"))
            self.connect(self.post.interface("base"), self.stud.interface("end_b"))

    a = Base()
    holder = pos(a.post.holder, a, "bottom_tap")
    assert holder == pytest.approx([0.5 * IN, 0.0, 0.375 * IN], abs=1e-9)


# --------------------------------------------------------------------------- #
# cage mounts
# --------------------------------------------------------------------------- #


def test_kinematic_cage_mirror_folds_the_beam():
    k = O.KinematicCageMirror()
    c = k.body.centre
    face = pos(k.mirror, k, "face_1")
    n = zdir(k.mirror, k, "face_1")
    assert face == pytest.approx(list(c), abs=1e-9)  # mirror front on the beam crossing
    d_in = (0.0, 1.0, 0.0)
    dot = sum(a * b for a, b in zip(d_in, n))
    out = [a - 2 * dot * b for a, b in zip(d_in, n)]
    assert out == pytest.approx([1.0, 0.0, 0.0], abs=1e-9)  # +Y in, +X out
    assert k.angle_range_deg == 4.0
    assert k.adjusters[0].pitch == pytest.approx(IN / 100)  # 3/16"-100
    assert k.body.interface("mount").spec.thread == "8-32"
    assert k.body.interface("mount_large").spec.thread == "1/4-20"
    assert O.KinematicCageMirror("metric").body.interface("mount_large").spec.thread == "M6"


def test_kcb_body_volume_by_hand():
    b = O.KCBBody()
    e = 1.70 * IN
    h, q = e / 2, 3.0 * math.sqrt(2)
    r = O.sm_thread("SM1")["minor_internal"] / 2
    prism = e * (e * e - (e - q) ** 2 / 2)
    # each bore: pi r^2 h, minus what lies beyond the diagonal face; by a
    # midpoint sum over the bore cross-section
    n = 400
    lost = 0.0
    for i in range(n):
        x = -r + (i + 0.5) * 2 * r / n
        if x < -q:
            lost += -(x + q) * 2 * math.sqrt(r * r - x * x) * 2 * r / n
    bores = 2 * (math.pi * r * r * h - lost) - 4 * r**3 / 3  # minus the shared quarter bicylinder
    taps = 8 * tap_volume("4-40", 4.0) + tap_volume("8-32", 0.25 * IN) + tap_volume("1/4-20", 0.25 * IN)
    assert b.volume_mm3() == pytest.approx(prism - bores - taps, rel=1e-4)


def test_rods_screw_into_the_kcb_and_a_plate_slides_on_them():
    class Fold(Assembly):
        def __init__(self, offset):
            self.kcb = O.KinematicCageMirror()
            self.ground(self.kcb)
            self.rods = [O.CageRod(2 * IN) for _ in range(4)]
            for k, rod in enumerate(self.rods):
                self.connect(rod.interface("end_b"), self.kcb.interface(f"in_rod_{k}"))
            self.plate = O.CagePlate("30mm", "imperial")
            O.cage_on_rods(self, self.plate, self.rods, offset)

    f = Fold(30.0)
    axis = pos(f.plate, f, "optical_axis")
    c = f.kcb.body.centre
    assert (axis[0], axis[2]) == pytest.approx((c[0], c[2]), abs=1e-9)  # plate coaxial with the input
    for k, rod in enumerate(f.rods):
        end = pos(rod, f, "end_b")
        assert end[1] == pytest.approx(0.0, abs=1e-9)  # rod ends on the input face
        assert math.hypot(end[0] - c[0], end[2] - c[2]) == pytest.approx(15 * math.sqrt(2))

    class Out(Assembly):
        def __init__(self):
            self.kcb = O.KinematicCageMirror()
            self.ground(self.kcb)
            self.rods = [O.CageRod(2 * IN) for _ in range(4)]
            for k, rod in enumerate(self.rods):
                self.connect(rod.interface("end_b"), self.kcb.interface(f"out_rod_{k}"))
            self.plate = O.CagePlate("30mm", "imperial")
            O.cage_on_rods(self, self.plate, self.rods, 30.0)

    o = Out()
    axis = pos(o.plate, o, "optical_axis")
    assert (axis[1], axis[2]) == pytest.approx((c[1], c[2]), abs=1e-9)  # coaxial with the output
    assert axis[0] > o.kcb.body.edge / 2


def test_cage_xy_mount_translates_within_1_mm():
    m = O.CageXYMount(x=1.0, z=-0.5)
    axis = pos(m.ring, m, "optical_axis")
    assert axis[0] == pytest.approx(1.0) and axis[2] == pytest.approx(m.height - 0.5)
    joint = next(j for j in m.joints if type(j).__name__ == "PlanarJoint")
    assert joint is not None
    with pytest.raises(O.OutOfRange, match="-1 .. 1"):
        O.CageXYMount(x=1.5)
    # the ring clears the frame bore at full travel in both axes
    assert m.ring.thickness == m.body.thickness
    assert 30.6 / 2 + math.hypot(1, 1) < m.body.bore_r


def test_cage_xy_frame_slides_on_30mm_rods():
    class Cage(Assembly):
        def __init__(self):
            self.a = O.CagePlate()
            self.ground(self.a)
            self.rods = [O.CageRod(3 * IN) for _ in range(4)]
            for k, rod in enumerate(self.rods):
                self.connect(rod.interface("end_b"), self.a.interface(f"rod_{k}"))
            self.xy = O.CageXYFrame()
            O.cage_on_rods(self, self.xy, self.rods, 40.0)

    c = Cage()
    assert pos(c.xy, c, "seat")[2] == pytest.approx(c.a.height)


# --------------------------------------------------------------------------- #
# rotation platform
# --------------------------------------------------------------------------- #


def test_rotation_platform_turns_and_matches_the_catalogue():
    r = O.RotationPlatform(angle=90)
    top = pos(r.platform, r, "top_1")  # 8-32 tap at (0.5", 0) before turning
    assert top == pytest.approx([0.0, 0.5 * IN, 0.63 * IN], abs=1e-9)
    joint = next(j for j in r.joints if type(j).__name__ == "RevoluteJoint")
    assert joint.angle.value == pytest.approx(math.pi / 2)
    assert size(r.base)[:2] == pytest.approx([2.45 * IN, 2.45 * IN])
    assert size(r.platform) == pytest.approx([2.0 * IN, 2.0 * IN, 0.25 * IN], abs=1e-6)
    assert r.platform.interface("top_0").spec.thread == "1/4-20"
    assert O.RotationPlatform("metric").platform.interface("top_1").spec.thread == "M4"


# --------------------------------------------------------------------------- #
# 16 mm cage
# --------------------------------------------------------------------------- #


def test_16mm_cage_plate_and_rods():
    p = O.CagePlate("16mm", "metric")
    assert p.thickness == pytest.approx(8.89, abs=0.01) and p.size == pytest.approx(24.89, abs=0.01)
    assert p.post_thread == "M3" and O.CagePlate("16mm", "imperial").post_thread == "4-40"
    assert O.rod_positions("16mm") == [(-8, -8), (8, -8), (8, 8), (-8, 8)]
    assert p.interface("thread_front").spec.series == "SM05"
    rod = O.CageRod(1.5 * IN, "16mm")
    assert rod.d == 4.0 and rod.compatible == "SR1.5" and rod.thread == "2-56"
    w, d, h = size(rod)
    assert w == pytest.approx(4.0) and h == pytest.approx(1.5 * IN)

    class Mini(Assembly):
        def __init__(self, cage):
            self.a = O.CagePlate("16mm")
            self.ground(self.a)
            self.rods = [O.CageRod(2 * IN, cage) for _ in range(4)]
            for k, rod in enumerate(self.rods):
                self.connect(rod.interface("end_b"), self.a.interface(f"rod_{k}"))
            self.b = O.CagePlate("16mm")
            O.cage_on_rods(self, self.b, self.rods, 25.0)

    m = Mini("16mm")
    assert pos(m.b, m, "rod_2")[0] == pytest.approx(8.0)
    with pytest.raises(IncompatibleInterfaces, match="Ø6"):
        Mini("30mm")  # Ø6 mm rods do not go in Ø4 mm bores


def test_16mm_cage_plate_volume_by_hand():
    p = O.CagePlate("16mm", "imperial")
    s, t, c = 0.98 * IN, 0.35 * IN, 0.06 * IN
    rm = O.sm_thread("SM05")["minor_internal"] / 2
    rb = 2.025
    a = 0.070 * IN / 2  # 2-56 tap drill #50
    from cadbuildr.optics.mounts import _hole_into_bore

    vol = (s * s - 2 * c * c) * t - math.pi * rm * rm * t - 4 * math.pi * rb * rb * t
    vol -= 4 * _hole_into_bore(a, s / 2 - 8, rb) + tap_volume("4-40", 4.0)
    assert p.volume_mm3() == pytest.approx(vol, rel=1e-9)


# --------------------------------------------------------------------------- #
# beam height planner
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("system,target", [("metric", 75.0), ("metric", 100.0), ("imperial", 3 * IN), ("imperial", 4 * IN)])
def test_height_plan_reaches_the_target(system, target):
    mount = O.FixedLensMount("SM1", system)
    plans = O.post_height_plan(target, mount.height, system)
    assert plans and plans == sorted(plans, key=lambda r: -r["margin"])
    for p in plans[:2]:
        a = O.PostAssembly(system, p["post_mm"], p["holder_mm"], p["offset"])
        assert a.top_height + mount.height == pytest.approx(target)
        assert O.axis_height(system, p["post_mm"], p["holder_mm"], p["offset"], mount.height) == pytest.approx(target)
    with pytest.raises(O.OutOfRange, match="no metric post"):
        O.post_height_plan(390, mount.height, "metric")
