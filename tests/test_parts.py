"""Catalogue values against the published numbers, and the closed-form
geometry against independent hand calculations."""

import math

import pytest

import cadbuildr.optics as O
from cadbuildr.optics import tables as T

IN = 25.4


# --------------------------------------------------------------------------- #
# catalogue values
# --------------------------------------------------------------------------- #


def test_sm_threads_match_the_thorlabs_spec():
    # SM1: 1.035"-40 UNS; internal min minor 1.008"; external max major 1.0339"
    t = O.sm_thread("SM1")
    assert t["major"] == pytest.approx(1.035 * IN)
    assert t["pitch"] == pytest.approx(IN / 40)
    assert t["minor_internal"] / IN == pytest.approx(1.008, abs=1e-3)
    assert t["major_external"] / IN == pytest.approx(1.0339, abs=1e-4)
    assert O.sm_thread("SM05")["major"] == pytest.approx(0.535 * IN)
    assert O.sm_thread("SM2")["minor_internal"] / IN == pytest.approx(2.008, abs=1e-3)
    with pytest.raises(O.UnknownSize, match="SM05, SM1, SM2"):
        O.sm_thread("SM3")


def test_breadboard_grid_matches_mb_series():
    b = O.Breadboard("metric", 300, 450, hole_detail="none")  # MB3045/M
    assert (b.cols, b.rows, b.pitch, b.thread, b.thickness) == (
        12,
        18,
        25.0,
        "M6",
        12.7,
    )
    assert b.hole_xy(0, 0) == (12.5, 12.5) and b.hole_xy(11, 17) == (287.5, 437.5)
    assert b.compatible == "MB3045/M"
    assert b.mount_holes[0] == (25.0, 25.0)  # corner counterbores inset 25 mm
    i = O.Breadboard("imperial", 12 * IN, 18 * IN, hole_detail="none")  # MB1218
    assert (i.cols, i.rows, i.thread) == (12, 18, "1/4-20")
    assert i.hole_xy(0, 0) == pytest.approx((0.5 * IN, 0.5 * IN))
    with pytest.raises(O.OutOfRange, match="multiple of 25"):
        O.Breadboard("metric", 310, 300)
    with pytest.raises(O.OutOfRange, match="off the 12 x 18 grid"):
        b.hole(12, 0)


def test_post_and_holder_catalogue():
    p = O.OpticalPost("metric", 50)
    assert (p.d, p.small_thread, p.large_thread, p.compatible) == (
        12.7,
        "M4",
        "M6",
        "TR50/M",
    )
    assert p.groove is not None and O.OpticalPost("imperial", 50.8).groove is None
    assert O.OpticalPost("imperial", "TR3").length == pytest.approx(76.2)
    assert (
        O.OpticalPost("imperial", 19.05).side_hole_z is None
    )  # too short for the side hole
    h = O.PostHolder("imperial", 50.8)
    assert h.compatible == "PH2" and h.thread == "1/4-20"
    lo, hi = h.clamp_range
    assert lo == 0 and 0 < hi < h.height - h.floor
    ped = O.PedestalPostHolder("metric", 50)
    assert ped.height == pytest.approx(54.7)  # nominal + 4.7 mm, as PH50E/M
    assert ped.floor == 0.0  # through bore
    imp = O.PedestalPostHolder("imperial", 3 * IN)
    assert imp.height / IN == pytest.approx(3.19)  # PH3E: L = 3.19"
    with pytest.raises(O.OutOfRange):
        O.OpticalPost("metric", 400)
    with pytest.raises(O.UnknownSize, match="choose from"):
        O.OpticalPost("metric", "TR99")
    with pytest.raises(O.OutOfRange, match="system"):
        O.PostHolder("cubits", 50)


def test_fork_slots_match_the_catalogue():
    for model, slot in (("CF038", 0.38), ("CF125", 1.24), ("CF175", 1.75)):
        f = O.ClampingFork(model)
        assert f.slot[1] - f.slot[0] == pytest.approx(slot * IN)
    with pytest.raises(O.UnknownSize):
        O.ClampingFork("CF999")


def test_lens_mount_and_cage_catalogue():
    m = O.FixedLensMount("SM1")
    assert m.height == pytest.approx(0.87 * IN)  # LMR1 optical height
    assert m.max_optic == pytest.approx(0.28 * IN)
    c = O.CagePlate("30mm")
    assert c.thickness == pytest.approx(0.35 * IN) and c.size == pytest.approx(
        1.60 * IN
    )
    assert O.CagePlate("30mm", thickness="thick").thickness == pytest.approx(0.50 * IN)
    assert O.rod_positions("30mm") == [(-15, -15), (15, -15), (15, 15), (-15, 15)]
    assert O.rod_positions("60mm")[2] == (30, 30)
    assert O.CageRod(3 * IN).compatible == "ER3"
    assert O.LensTube("SM1", IN).compatible == "SM1L10"
    assert O.LensTube("SM1", IN).length == pytest.approx(1.03 * IN + 0.1 * IN)
    assert (
        O.ThreadAdapter("SM2 to SM1").outer,
        O.ThreadAdapter("SM2 to SM1").inner,
    ) == ("SM2", "SM1")
    with pytest.raises(O.UnknownSize, match="SM1 to SM05"):
        O.ThreadAdapter("SM05 to SM1")


def test_stage_catalogue():
    s = O.TranslationStage("ball", "metric")
    assert s.travel == pytest.approx(12.7)
    assert (
        len([i for i in s.platform.interfaces if i.group and i.group.value == "top"])
        == 7
    )  # MT1: 7 taps
    assert s.platform.interface("top_0").spec.thread == "M6"
    d = O.TranslationStage("dovetail", "imperial")
    assert d.platform.interface("top_0").spec.thread == "8-32"
    with pytest.raises(O.OutOfRange, match="travel"):
        O.TranslationStage(position=7)


# --------------------------------------------------------------------------- #
# closed-form geometry vs hand calculations
# --------------------------------------------------------------------------- #


def test_breadboard_plain_holes_volume_by_hand():
    b = O.Breadboard("metric", 150, 150, hole_detail="plain")
    n = 6 * 6
    plate = 150 * 150 * 12.7
    holes = n * math.pi * 2.5**2 * 12.7  # M6 tap drill 5.0 through
    cb = 4 * (
        math.pi * 5.5**2 * 6.4 + math.pi * 3.3**2 * (12.7 - 6.4)
    )  # Ø11 x 6.4 + Ø6.6
    assert b.volume_mm3() == pytest.approx(plate - holes - cb, rel=1e-9)
    none = O.Breadboard("metric", 150, 150, hole_detail="none")
    assert none.volume_mm3() == pytest.approx(plate - cb, rel=1e-9)
    assert (
        O.Breadboard("metric", 150, 150).volume_mm3() < b.volume_mm3()
    )  # countersinks remove more


def test_pillar_post_volume_by_hand():
    p = O.PillarPost("metric", 50)
    r, c, L = 12.7, 0.8, 50.0
    body = math.pi * r * r * L - 2 * (
        math.pi * c * c * (r - c / 3.0)
    )  # minus two 45 deg chamfer rings (Pappus)
    # two M6 taps (tap drill 5.0, 1.05 d countersink, 118 deg point), 9.652 deep
    a, rc = 2.5, 1.05 * 6 / 2
    h = rc - a
    cone = math.pi * h / 3 * (rc * rc + rc * a + a * a)
    tip = a / math.tan(math.radians(59))
    tap = cone + math.pi * a * a * (0.38 * IN - h) + math.pi * a * a * tip / 3
    assert p.volume_mm3() == pytest.approx(body - 2 * tap, rel=1e-6)


def test_lens_volume_is_cylinder_plus_spherical_cap():
    lens = O.PlanoConvexLens("LA1131 f=50")
    R, ct, r = 25.8, 5.3, 12.7
    sag = R - math.sqrt(R * R - r * r)
    te = ct - sag
    assert lens.edge_thickness == pytest.approx(te)
    assert te == pytest.approx(1.8, abs=0.2)  # LA1131 published edge thickness 1.8 mm
    cap = math.pi * sag * sag * (3 * R - sag) / 3
    assert lens.volume_mm3() == pytest.approx(math.pi * r * r * te + cap, rel=1e-12)
    bi = O.BiConvexLens("LB1471 f=50")
    s = 50.6 - math.sqrt(50.6**2 - r * r)
    assert bi.volume_mm3() == pytest.approx(
        math.pi * r * r * (4.3 - 2 * s) + 2 * math.pi * s * s * (3 * 50.6 - s) / 3
    )
    neg = O.SphericalLens(
        -50, 50, 3.0, 25.4
    )  # bi-concave: edge thicker than the centre
    assert neg.edge_thickness > 3.0 and neg.focal_length < 0
    with pytest.raises(O.OpticsError, match="edge thickness"):
        O.SphericalLens(13, -13, 3, 25.4)
    with pytest.raises(O.OpticsError, match="smaller than the semi-diameter"):
        O.SphericalLens(10, 0, 8, 25.4)


def test_cage_cube_crossing_bores_steinmetz():
    cube = O.CageCube("30mm")
    e, rm = 1.65 * IN, O.sm_thread("SM1")["minor_internal"] / 2
    shell = e * e * e - 4 * 0.5 * 0.5 / 2 * e  # four 0.5 mm chamfered edges
    bores = 2 * math.pi * rm * rm * e - 16 * rm**3 / 3
    rods = 8 * math.pi * (3.025) ** 2 * 0.40 * IN
    taps = 2 * (O._base.tap_volume("M4", 6.0))
    assert cube.volume_mm3() == pytest.approx(shell - bores - rods - taps, rel=1e-9)


def test_cross_hole_volume_limits():
    from cadbuildr.optics.posts import cross_hole_volume

    # a hole of radius a << R through a cylinder: ~ pi a^2 * 2R
    assert cross_hole_volume(0.01, 5.0) == pytest.approx(
        math.pi * 1e-4 * 10.0, rel=1e-3
    )
    # equal radii: the Steinmetz bicylinder 16 r^3 / 3
    assert cross_hole_volume(2.0, 2.0) == pytest.approx(16 * 8 / 3, rel=1e-4)


# --------------------------------------------------------------------------- #
# paraxial
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("model", list(T.PLANO_CONVEX))
def test_plano_convex_focal_length_is_R_over_n_minus_1(model):
    lens = O.PlanoConvexLens(model)
    R = T.PLANO_CONVEX[model]["R"]
    assert lens.lensmaker_f() == pytest.approx(R / (1.5168 - 1), rel=1e-12)
    assert lens.focal_length == pytest.approx(
        lens.lensmaker_f(), rel=1e-9
    )  # ABCD == lensmaker
    assert lens.lensmaker_f() == pytest.approx(
        T.PLANO_CONVEX[model]["f"], rel=0.02
    )  # catalogue


@pytest.mark.parametrize("model", list(T.BI_CONVEX))
def test_bi_convex_thick_lens(model):
    lens = O.BiConvexLens(model)
    R, ct, n = T.BI_CONVEX[model]["R"], T.BI_CONVEX[model]["ct"], 1.5168
    inv = (n - 1) * (2 / R - (n - 1) * ct / (n * R * R))  # hand lensmaker with R2 = -R
    assert lens.lensmaker_f() == pytest.approx(1 / inv, rel=1e-12)
    assert lens.lensmaker_f() == pytest.approx(T.BI_CONVEX[model]["f"], rel=0.02)


def test_plano_convex_focal_distances():
    lens = O.PlanoConvexLens("LA1131 f=50", flat_first=True)
    n, ct = 1.5168, 5.3
    # flat face first: front focal length = f - ct / n; back focal length = f
    assert lens.ffl == pytest.approx(lens.focal_length - ct / n, rel=1e-9)
    assert lens.bfl == pytest.approx(lens.focal_length, rel=1e-9)
    rev = O.PlanoConvexLens("LA1131 f=50")
    assert rev.bfl == pytest.approx(rev.focal_length - ct / n, rel=1e-9)


def test_lens_checks_report_focal_length():
    found = O.PlanoConvexLens().check()
    assert [i["code"] for i in found] == ["optics.focal_length"]
    assert found[0]["delta"]["f_mm"] == pytest.approx(49.923, abs=1e-3)
