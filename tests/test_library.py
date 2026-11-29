"""Manifest, every configurable builds, eval, BOM, and (opt-in) kernel volumes."""

import os

import pytest

from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.library import discover, get_manifest
from cadbuildr.foundation.library.evaluate import evaluate

import cadbuildr.optics as O

discover("cadbuildr.optics")  # no entry point under Bazel

PARTS = [
    O.Breadboard, O.OpticalTableEnvelope, O.OpticalPost, O.PillarPost, O.SetscrewStud, O.Thumbscrew,
    O.PostHolder, O.PedestalPostHolder, O.PedestalBaseAdapter, O.ClampingFork, O.FixedLensMount,
    O.RetainingRing, O.KMBackPlate, O.KMFrontPlate, O.KMAdjuster, O.PivotBall, O.RotationMountHousing,
    O.RotationMountRotor, O.CageRod, O.CagePlate, O.CageCube, O.LensTube, O.LensTubeCoupler,
    O.ThreadAdapter, O.StageBaseEnvelope, O.StagePlatformEnvelope, O.StageActuatorEnvelope,
    O.PlanoConvexLens, O.BiConvexLens, O.SphericalLens, O.FlatMirror, O.BeamsplitterCube,
    O.FibreAdapterPlate, O.FibreConnectorEnvelope, O.FibreCollimator, O.CollimatorAdapter, O.LeverIris,
    O.FixedFilterMount, O.RightAngleBracket, O.BasePlate, O.KCBBody, O.KCBPlate, O.FineAdjuster,
    O.CageXYFrame, O.CageXYRing, O.RotationPlatformBase, O.RotationPlatformTop,
]  # fmt: skip
ASSEMBLIES = [
    O.PostAssembly, O.KinematicMirrorMount, O.RotationMount, O.TranslationStage, O.MountedLens,
    O.BeamExpander, O.CageCollimator, O.KinematicCageMirror, O.CageXYMount, O.RotationPlatform,
]  # fmt: skip


def test_manifest_lists_every_item_without_errors():
    m = get_manifest("cadbuildr.optics")
    assert "errors" not in m
    items = {i["cls"]: i for i in m["items"]}
    assert {c.__name__ for c in PARTS + ASSEMBLIES} == set(items)
    assert m["toolbar"]["tab"] == "Optics"
    listed = {i for s in m["toolbar"]["sections"] for i in s["items"]}
    assert listed == {i["id"] for i in m["items"]}
    for item in m["items"]:
        assert item["id"].startswith("optics:")
        assert item["standard"], item["id"]  # every item cites its source
    types = {i["type"] for i in items["OpticalPost"]["interfaces"]}
    assert types == {"Post", "TappedHole"}
    assert {i["type"] for i in items["Breadboard"]["interfaces"]} == {
        "TableSurface",
        "TableFoot",
        "ScrewHole",
    }
    assert {i["type"] for i in items["CagePlate"]["interfaces"]} == {
        "CageRodBore",
        "TappedHole",
        "SMThread",
    }


@pytest.mark.parametrize("cls", PARTS + ASSEMBLIES, ids=lambda c: c.__name__)
def test_every_item_builds_a_dag_without_warnings(cls):
    obj = cls()
    dag = show_dag(obj)
    assert dag["DAG"]
    assert [c for c in dag.get("checks", []) if c["severity"] != "info"] == []


def test_every_preset_builds():
    """Every declared configuration of every item builds."""
    m = get_manifest("cadbuildr.optics")
    n = 0
    for item in m["items"]:
        if item["cls"] in ("BeamExpander", "CageCollimator", "OpticalTableEnvelope"):
            continue  # covered below / slow
        for config in item["configurations"]:
            result = evaluate({"item": item["id"], "inputs": config["values"]})
            assert result["ok"], (item["id"], config, result)
            n += 1
    assert n > 190


@pytest.mark.parametrize(
    "item,inputs",
    [
        (
            "optics:Breadboard",
            {
                "system": "imperial",
                "width": 12 * 25.4,
                "length": 12 * 25.4,
                "hole_detail": "plain",
            },
        ),
        (
            "optics:OpticalTableEnvelope",
            {"width": 1200, "length": 2400, "thickness": "12 in table"},
        ),
        ("optics:OpticalPost", {"system": "imperial", "length": 76.2}),
        (
            "optics:PostAssembly",
            {"system": "metric", "post": 75, "holder": 50, "height": 10},
        ),
        ("optics:FixedLensMount", {"series": "SM2"}),
        ("optics:KinematicMirrorMount", {"size": "2in", "optic_thickness": 10}),
        ("optics:CagePlate", {"cage": "60mm"}),
        ("optics:TranslationStage", {"kind": "dovetail", "position": -5}),
        ("optics:BeamExpander", {"f2": "LA1509 f=100", "hole_detail": "none"}),
        ("optics:CageCollimator", {"lens": "LA1951 f=25.4", "rod_length": 50.8}),
        ("optics:FibreAdapterPlate", {"series": "SM05", "connector": "SMA"}),
        ("optics:LeverIris", {"aperture": 2.5}),
        ("optics:CageXYMount", {"x": -0.5, "z": 1.0}),
        ("optics:RotationPlatform", {"system": "metric", "angle": 120}),
        ("optics:CagePlate", {"cage": "16mm", "system": "imperial"}),
        ("optics:CageRod", {"length": 38.1, "cage": "16mm"}),
    ],
)
def test_eval(item, inputs):
    result = evaluate({"item": item, "inputs": inputs})
    assert result["ok"], result


def test_every_part_reports_bom():
    for cls in PARTS:
        rec = cls().__bom__()
        assert rec["standard"] and rec["description"] and rec["material"]
        assert rec["mass_kg"] > 0
    rec = O.OpticalPost("imperial", 50.8).__bom__()
    assert rec["compatible_with"] == "TR2"
    assert "tap depths" in rec["estimated"]


KERNEL = os.environ.get("CADBUILDR_OPTICS_KERNEL")  # e.g. http://localhost:8091


@pytest.mark.skipif(
    not KERNEL, reason="set CADBUILDR_OPTICS_KERNEL to a kernel-api URL"
)
@pytest.mark.parametrize(
    "make",
    [
        lambda: O.Breadboard("metric", 150, 150),
        lambda: O.OpticalPost("metric", 50),
        lambda: O.PostHolder("metric", 50),
        lambda: O.PedestalPostHolder("imperial", 50.8),
        lambda: O.ClampingFork("CF125"),
        lambda: O.FixedLensMount("SM1"),
        lambda: O.RetainingRing("SM1"),
        lambda: O.KMFrontPlate("1in"),
        lambda: O.CagePlate("30mm"),
        lambda: O.CageCube("30mm"),
        lambda: O.LensTube("SM1", 25.4),
        lambda: O.PlanoConvexLens(),
        lambda: O.BeamsplitterCube(),
        lambda: O.FibreAdapterPlate("SM1", "FC/APC"),
        lambda: O.FibreCollimator(),
        lambda: O.LeverIris(3.0),
        lambda: O.RightAngleBracket(),
        lambda: O.BasePlate("BA2"),
        lambda: O.KCBBody(),
        lambda: O.CageXYFrame(),
        lambda: O.CagePlate("16mm"),
    ],
)
def test_kernel_volume_matches_closed_form(make):  # pragma: no cover - needs a kernel
    import struct

    from cadbuildr.foundation import KernelApiClient

    part = make()
    dag = show_dag(part)
    for node in dag["DAG"].values():
        node["deps"].pop("library", None)
    stl = KernelApiClient(base_url=KERNEL, timeout_s=300).download_stl(
        dag=dag, mesh_config={"tolerance": 0.002, "angularTolerance": 0.02}
    )
    n = struct.unpack("<I", stl[80:84])[0]
    vol = 0.0
    for k in range(n):
        v = struct.unpack("<12f", stl[84 + 50 * k : 84 + 50 * k + 48])[3:]
        a, b, c = v[0:3], v[3:6], v[6:9]
        vol += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        ) / 6.0
    assert vol == pytest.approx(part.volume_mm3(), rel=0.001)
