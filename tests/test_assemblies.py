"""Interfaces, joints and limits, and the demos' paraxial __checks__."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces, MateError

import cadbuildr.optics as O
from cadbuildr.optics.paraxial import axis_pose

IN = 25.4


def pos(component, assembly, anchor):
    return axis_pose(component, assembly, anchor)[0]


class _Asm(Assembly):
    def __init__(self):
        pass


def test_post_height_is_a_limited_slider():
    a = O.PostAssembly("metric", 50, 50, 20)
    top = pos(a.post, a, "top_tap")
    assert top[2] == pytest.approx(a.holder.floor + 20 + 50)
    assert a.top_height == pytest.approx(top[2])
    joint = next(j for j in a.joints if type(j).__name__ == "SliderJoint")
    lo, hi = joint.limits.min.value, joint.limits.max.value
    assert (lo, hi) == pytest.approx(a.holder.clamp_range)
    with pytest.raises(O.OutOfRange, match="clamping range"):
        O.PostAssembly("metric", 50, 50, 45)


def test_post_holder_rejects_a_wrong_post():
    class Bad(Assembly):
        def __init__(self):
            self.holder = O.PostHolder()
            self.post = O.PillarPost()  # Ø25.4 mm does not go in a Ø1/2" holder
            self.ground(self.holder)
            self.connect(
                self.post.interface("post_axis"),
                self.holder.interface("bore"),
                offset=5,
            )

    with pytest.raises(IncompatibleInterfaces, match="does not fit"):
        Bad()


def test_studs_and_screws_need_the_same_thread():
    class Bad(Assembly):
        def __init__(self):
            self.post = O.OpticalPost("metric")
            self.stud = O.SetscrewStud("8-32")
            self.ground(self.post)
            self.connect(self.stud.interface("end_a"), self.post.interface("top_tap"))

    with pytest.raises(IncompatibleInterfaces, match="8-32 does not fit a M4"):
        Bad()

    class Good(Assembly):
        def __init__(self):
            self.board = O.Breadboard("imperial", 6 * IN, 12 * IN, hole_detail="none")
            self.stud = O.SetscrewStud("1/4-20")
            self.ground(self.board)
            self.connect(self.stud.interface("end_a"), self.board.hole(2, 3))

    g = Good()
    assert pos(g.stud, g, "end_a")[:2] == pytest.approx(list(g.board.hole_xy(2, 3)))


def test_sm_threads_slide_and_refuse_mismatches():
    class Ring(Assembly):
        def __init__(self, offset):
            self.mount = O.FixedLensMount("SM1")
            self.ring = O.RetainingRing("SM1")
            self.ground(self.mount)
            self.connect(
                self.ring.interface("thread"),
                self.mount.interface("thread"),
                offset=offset,
            )

    r = Ring(-2.0)
    assert pos(r.ring, r, "thread")[1] == pytest.approx(r.mount.thickness - 2.0)
    with pytest.raises(MateError, match="outside its limits"):
        Ring(-10.0)  # deeper than the thread
    with pytest.raises(MateError, match="outside its limits"):
        Ring(+1.0)  # sticks out

    class Wrong(Assembly):
        def __init__(self):
            self.mount = O.FixedLensMount("SM1")
            self.ring = O.RetainingRing("SM05")
            self.ground(self.mount)
            self.connect(self.ring.interface("thread"), self.mount.interface("thread"))

    with pytest.raises(IncompatibleInterfaces, match="SM05 and SM1"):
        Wrong()


def test_lens_tube_spigot_is_rigid_in_a_cage_plate():
    class Tube(Assembly):
        def __init__(self):
            self.plate = O.CagePlate()
            self.tube = O.LensTube("SM1", 12.7)
            self.ground(self.plate)
            self.connect(
                self.tube.interface("male"), self.plate.interface("thread_front")
            )

    t = Tube()
    assert [type(j).__name__ for j in t.joints] == ["RigidJoint"]
    assert pos(t.tube, t, "female")[1] == pytest.approx(
        t.plate.thickness + 12.7 + 0.03 * IN
    )


def test_cage_plate_slides_on_its_rods():
    class Cage(Assembly):
        def __init__(self, offset):
            self.a = O.CagePlate()
            self.ground(self.a)
            self.rods = [O.CageRod(3 * IN) for _ in range(4)]
            for k, rod in enumerate(self.rods):
                self.connect(rod.interface("end_b"), self.a.interface(f"rod_{k}"))
            self.b = O.CagePlate()
            O.cage_on_rods(self, self.b, self.rods, offset)

    c = Cage(30.0)
    # rods flush with plate A's front face, running back 76.2 mm
    assert pos(c.rods[0], c, "end_a")[1] == pytest.approx(c.a.thickness - 3 * IN)
    # plate B: front face 30 mm from the rod ends, every bore on its rod
    for k in range(4):
        bore = pos(c.b, c, f"rod_{k}")
        rod_a = pos(c.rods[k], c, "end_a")
        assert bore[0] == pytest.approx(rod_a[0]) and bore[2] == pytest.approx(rod_a[2])
        assert bore[1] - rod_a[1] == pytest.approx(30.0)
    with pytest.raises(O.OutOfRange, match="off its rods"):
        Cage(80.0)


def test_pedestal_and_fork_on_the_table():
    class Ped(Assembly):
        def __init__(self):
            self.board = O.Breadboard(hole_detail="none")
            self.ground(self.board)
            self.ped = O.PedestalPostHolder()
            self.connect(
                self.ped.interface("foot"),
                self.board.interface("surface"),
                dx=40.0,
                dy=55.0,
                angle=0.0,
            )
            self.fork = O.ClampingFork()
            self.connect(
                self.fork.interface("jaw"),
                self.ped.interface("flange"),
                angle=math.radians(90),
            )

    p = Ped()
    foot = pos(p.ped, p, "foot")
    assert foot == pytest.approx([12.5 + 40.0, 12.5 + 55.0, 12.7])
    slot = pos(p.fork, p, "slot")
    assert math.hypot(slot[0] - foot[0], slot[1] - foot[1]) == pytest.approx(
        sum(p.fork.slot) / 2
    )
    assert pos(p.fork, p, "jaw")[2] == pytest.approx(12.7 + p.ped.flange_h)


def test_rotation_mount_turns():
    r = O.RotationMount(angle=30)
    joint = next(j for j in r.joints if type(j).__name__ == "RevoluteJoint")
    assert joint.angle.value == pytest.approx(math.radians(30))


def test_stage_travel_limits():
    s = O.TranslationStage("ball", position=6.0)
    top = pos(s.platform, s, "top_0")
    assert top[0] == pytest.approx(6.0)
    joint = next(j for j in s.joints if type(j).__name__ == "SliderJoint")
    assert (joint.limits.min.value, joint.limits.max.value) == pytest.approx(
        (-6.35, 6.35)
    )


def test_kinematic_mount_layout():
    km = O.KinematicMirrorMount("1in")
    d = O.tables.KINEMATIC["1in"]
    seat = pos(km.front, km, "seat")
    assert seat[2] == pytest.approx(
        d["height"]
    )  # optic centre 1.00" above the mounting face
    tips = [pos(a, km, "head_seat") for a in km.adjusters]
    for t, (x, z) in zip(tips, km.back.adjusters.values()):
        assert (t[0], t[2]) == pytest.approx((x, z))
    assert km.adjusters[0].resolution_mrad_per_rev == pytest.approx(
        IN / 80 / (2 * (0.75 - 0.20) * IN) * 1000
    )


def test_beam_expander_is_afocal_and_coaxial():
    b = O.BeamExpander(hole_detail="none")
    found = b.check()
    afocal = [i for i in found if i["code"] == "optics.afocal"]
    assert afocal and afocal[0]["severity"] == "info"
    assert afocal[0]["delta"]["magnification"] == pytest.approx(150 / 50, rel=0.01)
    assert not [i for i in found if i["severity"] != "info"]
    p1 = pos(b.lens_1.lens, b, "optical_axis")
    p2 = pos(b.lens_2.lens, b, "optical_axis")
    assert p1[2] == pytest.approx(b.board.thickness + 95.0)
    assert p2[2] == pytest.approx(p1[2]) and p2[0] == pytest.approx(p1[0])
    # thick-lens spacing: vertex to vertex differs from f1 + f2
    assert p2[1] - p1[1] != pytest.approx(200.0, abs=0.5)


def test_beam_expander_spacing_error_warns_with_the_fix():
    b = O.BeamExpander(spacing_error=4.0, hole_detail="none")
    warn = [i for i in b.check() if i["code"] == "optics.afocal"][0]
    assert warn["severity"] == "warning"
    assert warn["delta"]["move_lens_2_mm"] == pytest.approx(-4.0, abs=1e-3)


def test_collimator_checks():
    ok = O.CageCollimator()
    found = ok.check()
    assert [i["severity"] for i in found if i["code"] == "optics.collimation"] == [
        "info"
    ]
    assert not [i for i in found if i["severity"] != "info"]
    bad = O.CageCollimator(source_error=1.5)
    warn = [i for i in bad.check() if i["code"] == "optics.collimation"][0]
    assert warn["severity"] == "warning"
    assert warn["delta"]["move_source_mm"] == pytest.approx(-1.5, abs=1e-3)


def test_off_axis_and_height_warnings():
    class Path(Assembly):
        def __init__(self):
            self.board = O.Breadboard(hole_detail="none")
            self.ground(self.board)
            self.posts, self.lenses = [], []
            for row, height in ((2, 20.0), (8, 23.0)):
                stud = O.SetscrewStud("M6")
                self.connect(stud.interface("end_a"), self.board.hole(5, row))
                post = O.PostAssembly("metric", 50, 50, height)
                self.connect(post.interface("base"), stud.interface("end_b"))
                lens = O.MountedLens()
                self.connect(lens.interface("mount"), post.interface("mount"))
                self.lenses.append(lens)

        def __checks__(self):
            return O.beam_path_issues(
                self, [(f"lens_{k}", m.lens) for k, m in enumerate(self.lenses)]
            )

    found = Path().check()
    codes = {i["code"]: i for i in found if i["severity"] == "warning"}
    assert codes["optics.height"]["delta"]["dz_mm"] == pytest.approx(3.0)
    assert codes["optics.off_axis"]["delta"]["lateral_mm"] == pytest.approx(3.0)


def test_mounted_lens_ring_lands_on_the_lens():
    m = O.MountedLens()
    ring_back = pos(m.ring, m, "seat")[1]
    lens_rim = pos(m.lens, m, "face_2")[1]
    assert ring_back == pytest.approx(lens_rim)
    thick = O.PlanoConvexLens(
        "LA1951 f=25.4"
    )  # 11.7 mm: too thick for the 7.1 mm mount
    assert thick.ct > O.FixedLensMount().max_optic
