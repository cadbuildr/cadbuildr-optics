"""Catalogue data for optomechanics compatible with the Thorlabs-style
ecosystem (1/2" posts, SM-threaded lens tubes, 30 / 60 mm cages).

Vendor part numbers are used **for compatibility only** ("TR2-compatible
post"); the parts here are our own models drawn from published catalogue
dimensions. Lengths are millimetres; ``IN = 25.4``.

Sources (public product pages, read 2026-11):

* Posts, TR series: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1266
  (Ø1/2" = 12.7 mm precision-ground 303 SS; imperial: 8-32 tap + removable
  double-ended 8-32 setscrew on top, 1/4"-20 tap at the base; metric: M4 /
  M6, ring groove in the tapered top section; side Ø1/8" (3.2 mm) through
  hole; lengths 0.75"-12" and 20-300 mm).
* Post holders, PH series: https://www.thorlabs.com/half-inch-post-holders
  (spring-loaded hex-locking thumbscrew, 3/16" / 5 mm hex, 28 in-lb max;
  extra wide relief cut for two-line contact; 1/4"-20 (M6) tap on the
  bottom; pedestal holders with Ø1.25" base for CF clamping forks; CF038 /
  CF125 / CF175 forks with 0.38" / 1.24" / 1.75" counterbored slots; BE1
  Ø1.25" (31.8 mm) studded pedestal base adapter).
* Breadboards, MB series: https://www.thorlabs.com/solid-aluminum-optical-breadboards
  (12.7 mm thick; M6 on 25 mm, 12.5 mm from the edges; 1/4"-20 on 1",
  0.5" from the edges; four counterbored corner mounting holes inset 25 mm / 1").
* SM threads: https://www.thorlabs.com/threading-specifications
  (SM05 0.535"-40, SM1 1.035"-40 UNS-2A/2B, SM2 2.035"-40; SM1 internal
  minor 1.008" min).
* Lens mounts LMR1: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1433
  (SM1 internal thread with a back lip, max optic 0.28" (7.1 mm) thick,
  clear aperture Ø0.90" (22.9 mm), optical height 0.87" (22.1 mm), SM1RR
  ring, 8-32 / M4 mounting tap).
* 30 mm cage plates CP33: https://www.thorlabs.com/standard-30-mm-cage-plates
  (0.35" (8.9 mm) thick, 1.60" (40.6 mm) square, Ø6 mm rods on 30 mm,
  side M4 locking setscrews, SM1 bore, 8-32 / M4 post tap).
* Kinematic mounts KM100 / KM200:
  https://www.thorlabs.com/kinematic-mirror-mounts-with-two-adjusters
  (two 1/4"-80 adjusters, +/-4 deg, Ø1" / Ø2" optics, 8-32 / M4 mounting).
* Lens tubes SM1Lxx: https://www.thorlabs.com/item/SM1L10 (1.00" thread
  depth, 1.03" overall length).
* Translation stages: MT1 https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1908
  (1/2" travel, seven 1/4"-20 (M6) taps 0.25" deep); DT12
  https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=2952 (1/2"
  travel dovetail, 8-32 / M4 taps, axis 38.5 mm above the base when post
  mounted).
* Lenses: N-BK7 n_d = 1.5168 (SCHOTT datasheet); plano-convex LA-series
  radii from https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=112.

Values a drawing would give but no public page states are marked
``Estimated`` where they are used, and listed in each part's
``estimated`` BOM field.
"""

from __future__ import annotations

from typing import Dict, Tuple

IN = 25.4

# --------------------------------------------------------------------------- #
# screw threads used across the ecosystem (stdlib names)
# --------------------------------------------------------------------------- #

# Catalogue spelling -> stdlib.standards.threads designation.
SCREW_NAMES: Dict[str, str] = {
    "8-32": "#8-32",
    "#8-32": "#8-32",
    "4-40": "#4-40",
    "#4-40": "#4-40",
    "1/4-20": "1/4-20",
    "2-56": "#2-56",
    "#2-56": "#2-56",
    "M2": "M2",
    "M3": "M3",
    "M4": "M4",
    "M6": "M6",
}

# Unit system -> (small thread on posts / mounts, large thread on tables / post bases).
SYSTEM_THREADS: Dict[str, Tuple[str, str]] = {
    "imperial": ("8-32", "1/4-20"),
    "metric": ("M4", "M6"),
}
SYSTEMS = tuple(SYSTEM_THREADS)

# Socket-head cap screw counterbores for the large thread (head diameter
# clearance x depth). Metric: DIN 974-1 for ISO 4762 M6 (11 x 6.4);
# imperial: ASME B18.3 1/4"-20 head 0.375" -> 0.438" x 0.26" counterbore.
COUNTERBORE: Dict[str, Tuple[float, float, float]] = {
    # thread: (through d, counterbore d, counterbore depth)
    "M6": (6.6, 11.0, 6.4),
    "1/4-20": (0.266 * IN, 0.438 * IN, 0.26 * IN),
    "M4": (4.5, 8.0, 4.4),
    "8-32": (0.177 * IN, 0.312 * IN, 0.17 * IN),
}

# --------------------------------------------------------------------------- #
# SM (Thorlabs) fine threads: 40 TPI, 60 degree UN form
# --------------------------------------------------------------------------- #

# series: (basic major diameter in, threads per inch)
SM_THREADS: Dict[str, Tuple[float, int]] = {
    "SM05": (0.535, 40),
    "SM1": (1.035, 40),
    "SM2": (2.035, 40),
}
# Optic diameter each series holds.
SM_OPTIC = {"SM05": 0.5 * IN, "SM1": 1.0 * IN, "SM2": 2.0 * IN}

# --------------------------------------------------------------------------- #
# breadboards and tables
# --------------------------------------------------------------------------- #

# system: (pitch, edge offset of the first hole, thread, mounting inset)
GRIDS: Dict[str, Tuple[float, float, str, float]] = {
    "metric": (25.0, 12.5, "M6", 25.0),
    "imperial": (IN, 0.5 * IN, "1/4-20", IN),
}
BREADBOARD_THICKNESS = 0.5 * IN  # 12.7 mm (MB series)

# Size presets named after the MB part they are compatible with (nominal
# width x length).
BREADBOARD_SIZES: Dict[str, Tuple[str, float, float]] = {
    "MB1515/M": ("metric", 150.0, 150.0),
    "MB3030/M": ("metric", 300.0, 300.0),
    "MB3045/M": ("metric", 300.0, 450.0),
    "MB4545/M": ("metric", 450.0, 450.0),
    "MB6060/M": ("metric", 600.0, 600.0),
    "MB612": ("imperial", 6 * IN, 12 * IN),
    "MB1212": ("imperial", 12 * IN, 12 * IN),
    "MB1218": ("imperial", 12 * IN, 18 * IN),
    "MB2424": ("imperial", 24 * IN, 24 * IN),
}

# Honeycomb optical tables / thick breadboards: nominal thickness classes
# (8", 12", 18", 24" tables; 2.4" honeycomb breadboards) and the 3/16"
# (4.8 mm) ferromagnetic stainless top skin common to the class.
TABLE_THICKNESS = {
    "2.4 in breadboard": 2.4 * IN,
    "8 in table": 8 * IN,
    "12 in table": 12 * IN,
    "18 in table": 18 * IN,
    "24 in table": 24 * IN,
}
TABLE_SKIN = 4.8
# Estimated: depth of the sealed thread cup under each tapped hole.
TABLE_CUP_DEPTH = 19.0

# --------------------------------------------------------------------------- #
# posts and holders
# --------------------------------------------------------------------------- #

POST_D = 0.5 * IN  # Ø12.7 mm, both families
PILLAR_D = 1.0 * IN  # Ø25.4 mm pillar / pedestal posts (RS series)

# Catalogue lengths (mm).
POST_LENGTHS = {
    "metric": {f"TR{n}/M": float(n) for n in (20, 30, 40, 50, 75, 100, 150)},
    "imperial": {
        "TR075": 0.75 * IN, "TR1": 1.0 * IN, "TR1.5": 1.5 * IN, "TR2": 2.0 * IN,
        "TR3": 3.0 * IN, "TR4": 4.0 * IN, "TR6": 6.0 * IN,
    },
}  # fmt: skip
POST_LENGTH_RANGE = (19.0, 152.4)  # 0.75" .. 6" and 20 .. 150 mm

PILLAR_LENGTHS = {
    "metric": {f"RS{n}/M": float(n) for n in (25, 50, 75, 100, 150)},
    "imperial": {"RS1": IN, "RS2": 2 * IN, "RS3": 3 * IN, "RS4": 4 * IN, "RS6": 6 * IN},
}

# Estimated (drawing values not stated on the product pages):
POST_TOP_TAP_DEPTH = 0.25 * IN  # small-thread tap at the top
POST_BOTTOM_TAP_DEPTH = 0.38 * IN  # 1/4"-20 / M6 tap at the base
POST_END_CHAMFER = 0.5  # 45 deg edge break at both ends
POST_SIDE_HOLE_D = 3.2  # stated: Ø1/8" (3.2 mm) through hole
POST_SIDE_HOLE_FROM_TOP = 0.38 * IN  # Estimated

# Double-ended setscrew studs: SS8E50D (8-32 x 0.50") / SS4M12D (M4 x 12),
# and the 1/4"-20 / M6 studs that hold a post holder on a table
# (SS25E50 / SS6M12-style, 0.50" / 12 mm).
STUDS: Dict[str, Dict[str, float]] = {
    "8-32": {"length": 0.50 * IN, "hex": 5 / 64 * IN},
    "M4": {"length": 12.0, "hex": 2.0},
    "1/4-20": {"length": 0.50 * IN, "hex": 1 / 8 * IN},
    "M6": {"length": 12.0, "hex": 3.0},
}

# Post holders: catalogue lengths (body height).
HOLDER_LENGTHS = {
    "metric": {f"PH{n}/M": float(n) for n in (20, 30, 40, 50, 75, 100)},
    "imperial": {
        "PH1": IN,
        "PH1.5": 1.5 * IN,
        "PH2": 2 * IN,
        "PH3": 3 * IN,
        "PH4": 4 * IN,
        "PH6": 6 * IN,
    },
}
# Estimated: body Ø, bore, floor under the bore, thumbscrew height below
# the top, relief cut width / depth.
HOLDER_OD = 0.98 * IN
HOLDER_BORE = 0.505 * IN
HOLDER_FLOOR = 0.25 * IN
HOLDER_SCREW_FROM_TOP = 0.30 * IN
HOLDER_RELIEF_W = 0.25 * IN
HOLDER_RELIEF_DEPTH = 0.6
# Thumbscrews TS25H (1/4"-20, 3/16" hex) / TS6H/M (M6, 5 mm hex).
THUMBSCREWS = {
    "1/4-20": {"head_d": 0.50 * IN, "head_h": 0.32 * IN, "hex": 3 / 16 * IN},
    "M6": {"head_d": 12.7, "head_h": 8.1, "hex": 5.0},
}
# Pedestal base (PH-E / BE1): Ø1.25" (31.8 mm); Estimated flange height.
PEDESTAL_D = 1.25 * IN
PEDESTAL_H = 0.19 * IN

# Clamping forks: slot length (counterbored) per model.
FORKS: Dict[str, Dict[str, float]] = {
    "CF038": {"slot": 0.38 * IN},
    "CF125": {"slot": 1.24 * IN},
    "CF175": {"slot": 1.75 * IN},
}
# Estimated: fork body width, thickness.
FORK_W = 1.30 * IN
FORK_T = 0.38 * IN

# --------------------------------------------------------------------------- #
# lens / mirror mounts
# --------------------------------------------------------------------------- #

# Fixed lens mounts (LMR-style): series -> optical height (axis above the
# mounting face), clear aperture, max optic thickness, body thickness
# (Estimated), outer diameter (Estimated).
LENS_MOUNTS = {
    "SM1": {"height": 0.87 * IN, "aperture": 0.90 * IN, "max_optic": 0.28 * IN, "thick": 0.38 * IN, "od": 1.50 * IN, "foot_w": 0.50 * IN},
    "SM05": {"height": 0.62 * IN, "aperture": 0.40 * IN, "max_optic": 0.20 * IN, "thick": 0.30 * IN, "od": 0.95 * IN, "foot_w": 0.40 * IN},
    "SM2": {"height": 1.50 * IN, "aperture": 1.80 * IN, "max_optic": 0.50 * IN, "thick": 0.62 * IN, "od": 2.60 * IN, "foot_w": 0.75 * IN},
}  # fmt: skip

# Retaining rings (SMxRR): thickness and spanner slot (Estimated).
RETAINING_RINGS = {
    "SM05": {"thick": 0.08 * IN, "slot_w": 0.04 * IN, "slot_d": 0.03 * IN},
    "SM1": {"thick": 0.10 * IN, "slot_w": 0.06 * IN, "slot_d": 0.04 * IN},
    "SM2": {"thick": 0.12 * IN, "slot_w": 0.08 * IN, "slot_d": 0.05 * IN},
}

# Kinematic mirror mounts (KM100 / KM200-style). Stated: optic, adjuster
# thread 1/4"-80, +/-4 deg; optic centre 1.00" above the mounting face
# (KM100). Estimated: plate sizes, thicknesses, gap, adjuster inset.
KINEMATIC = {
    "1in": {"optic": 1.0 * IN, "plate": 1.50 * IN, "front_t": 0.40 * IN, "back_t": 0.40 * IN, "gap": 0.12 * IN, "height": 1.00 * IN, "inset": 0.20 * IN, "knob_d": 0.50 * IN, "knob_h": 0.45 * IN, "adj_len": 0.60 * IN, "seat_depth": 0.25 * IN},
    "2in": {"optic": 2.0 * IN, "plate": 2.55 * IN, "front_t": 0.50 * IN, "back_t": 0.50 * IN, "gap": 0.12 * IN, "height": 1.56 * IN, "inset": 0.25 * IN, "knob_d": 0.62 * IN, "knob_h": 0.50 * IN, "adj_len": 0.70 * IN, "seat_depth": 0.30 * IN},
}  # fmt: skip
KM_ANGLE_RANGE = 4.0  # deg
KM_ADJUSTER_TPI = 80

# Rotation mounts (RSP1-style): housing OD, thickness, rotor OD, axis height
# (all Estimated except the SM1 bore).
ROTATION_MOUNTS = {
    "SM1": {
        "od": 1.90 * IN,
        "thick": 0.45 * IN,
        "rotor_od": 1.45 * IN,
        "height": 1.15 * IN,
        "foot_w": 0.50 * IN,
    },
    "SM05": {
        "od": 1.25 * IN,
        "thick": 0.38 * IN,
        "rotor_od": 0.95 * IN,
        "height": 0.80 * IN,
        "foot_w": 0.40 * IN,
    },
}

# --------------------------------------------------------------------------- #
# cage systems
# --------------------------------------------------------------------------- #

# system: rod Ø, rod spacing (square), plate square, plate thickness, bore
# thread, rod end thread, corner chamfer (Estimated).
CAGES = {
    # 16 mm (SM05) cage: SP02-style plate 0.35" thick and 0.98" square
    # (stated); rods on 16 mm (Thorlabs cage table); Ø4 mm SR rods.
    "16mm": {"rod_d": 4.0, "spacing": 16.0, "plate": 0.98 * IN, "thick": 0.35 * IN, "thread": "SM05", "rod_thread": "2-56", "chamfer": 0.06 * IN},
    "30mm": {"rod_d": 6.0, "spacing": 30.0, "plate": 1.60 * IN, "thick": 0.35 * IN, "thread": "SM1", "rod_thread": "4-40", "chamfer": 0.12 * IN},
    "60mm": {"rod_d": 6.0, "spacing": 60.0, "plate": 2.80 * IN, "thick": 0.50 * IN, "thread": "SM2", "rod_thread": "4-40", "chamfer": 0.18 * IN},
}  # fmt: skip
CAGE_ROD_CLEAR = 0.05  # bore over rod (slip fit), Estimated
# ER-series rod lengths (inch) and the 60 mm system's same rods.
CAGE_RODS = {
    "ER05": 0.5 * IN, "ER1": 1.0 * IN, "ER1.5": 1.5 * IN, "ER2": 2.0 * IN,
    "ER3": 3.0 * IN, "ER4": 4.0 * IN, "ER6": 6.0 * IN, "ER8": 8.0 * IN,
    "ER10": 10.0 * IN, "ER12": 12.0 * IN,
}  # fmt: skip
CAGE_ROD_TAP_DEPTH = 0.20 * IN  # Estimated
# 16 mm cage SR-series rod lengths (inch); Ø4 mm, 2-56 end taps (Estimated).
MINI_CAGE_RODS = {
    "SR05": 0.5 * IN, "SR1": 1.0 * IN, "SR1.5": 1.5 * IN, "SR2": 2.0 * IN,
    "SR3": 3.0 * IN, "SR4": 4.0 * IN, "SR6": 6.0 * IN,
}  # fmt: skip
# Post / mounting tap of a cage plate per cage and system: the 16 mm plates
# take 4-40 / M3 (SP02: stated), the 30 / 60 mm plates 8-32 / M4. Locking
# setscrews: 2-56 / M2 on the 16 mm cage (Estimated).
CAGE_POST_TAP = {
    "16mm": {"imperial": "4-40", "metric": "M3", "depth": 4.0, "lock": {"imperial": "2-56", "metric": "M2"}},
    "30mm": {"imperial": "8-32", "metric": "M4", "depth": 6.0, "lock": {"imperial": "8-32", "metric": "M4"}},
    "60mm": {"imperial": "8-32", "metric": "M4", "depth": 6.0, "lock": {"imperial": "8-32", "metric": "M4"}},
}  # fmt: skip
# Cage cube (C4W / LC6W-style): edge length and rod hole depth (Estimated).
CAGE_CUBES = {
    "30mm": {"edge": 1.65 * IN, "rod_depth": 0.40 * IN},
    "60mm": {"edge": 2.90 * IN, "rod_depth": 0.55 * IN},
}

# --------------------------------------------------------------------------- #
# lens tubes
# --------------------------------------------------------------------------- #

# Lens tube outer diameter and the male thread length (Estimated: drawing
# values; overall = thread depth + 0.03" is stated for SM1L10).
TUBES = {
    "SM05": {"od": 0.70 * IN, "male": 0.10 * IN},
    "SM1": {"od": 1.20 * IN, "male": 0.10 * IN},
    "SM2": {"od": 2.25 * IN, "male": 0.15 * IN},
}
TUBE_LENGTHS = {  # internal thread depth (in), SM1Lxx naming
    "L03": 0.30, "L05": 0.50, "L10": 1.00, "L15": 1.50, "L20": 2.00,
    "L25": 2.50, "L30": 3.00, "L35": 3.50, "L40": 4.00,
}  # fmt: skip

# --------------------------------------------------------------------------- #
# stages
# --------------------------------------------------------------------------- #

STAGES = {
    # ball-bearing (MT1-style): platform square, height, travel.
    "ball": {"travel": 0.5 * IN, "w": 2.38 * IN, "l": 2.38 * IN, "h": 0.90 * IN, "carriage_h": 0.38 * IN},
    # dovetail (DT12-style): compact.
    "dovetail": {"travel": 0.5 * IN, "w": 1.00 * IN, "l": 1.38 * IN, "h": 0.55 * IN, "carriage_h": 0.25 * IN},
}  # fmt: skip
STAGE_TAP_DEPTH = 0.25 * IN  # stated for MT1

# --------------------------------------------------------------------------- #
# glass
# --------------------------------------------------------------------------- #

# Refractive index at the d line (587.6 nm).
GLASSES = {
    "N-BK7": {"n": 1.5168, "density": 2.51},  # SCHOTT N-BK7 datasheet
    "UV fused silica": {"n": 1.4585, "density": 2.20},  # Corning 7980
    "N-SF11": {"n": 1.7847, "density": 4.74},  # SCHOTT N-SF11
    "CaF2": {"n": 1.4338, "density": 3.18},
}

# Plano-convex lenses (LA-series compatible, N-BK7): R, centre thickness,
# diameter, published focal length.
PLANO_CONVEX = {
    "LA1951 f=25.4": {"R": 12.9, "ct": 11.7, "d": 1.0 * IN, "f": 25.4},
    "LA1131 f=50": {"R": 25.8, "ct": 5.3, "d": 1.0 * IN, "f": 50.0},
    "LA1509 f=100": {"R": 51.5, "ct": 3.6, "d": 1.0 * IN, "f": 100.0},
    "LA1433 f=150": {"R": 77.3, "ct": 3.4, "d": 1.0 * IN, "f": 150.0},
    "LA1708 f=200": {"R": 103.0, "ct": 2.8, "d": 1.0 * IN, "f": 200.0},
    "LA1050 f=100 (2in)": {"R": 51.5, "ct": 10.5, "d": 2.0 * IN, "f": 100.0},
    "LA1116 f=20 (1/2in)": {
        "R": 10.3,
        "ct": 3.3,
        "d": 0.5 * IN,
        "f": 20.0,
    },  # Estimated CT
}
# Bi-convex lenses (LB-series compatible, N-BK7): |R| both sides.
BI_CONVEX = {
    "LB1761 f=25.4": {"R": 24.5, "ct": 9.0, "d": 1.0 * IN, "f": 25.4},
    "LB1471 f=50": {"R": 50.6, "ct": 4.3, "d": 1.0 * IN, "f": 50.0},
    "LB1676 f=100": {"R": 102.4, "ct": 3.6, "d": 1.0 * IN, "f": 100.0},
}
# Flat mirrors: diameter -> thickness (BB1 / BB2 style: Ø1" x 6 mm, Ø2" x 12 mm).
MIRRORS = {"1/2in": (0.5 * IN, 6.0), "1in": (1.0 * IN, 6.0), "2in": (2.0 * IN, 12.0)}
MIRROR_BEVEL = 0.25  # protective bevel (Estimated)
# Beamsplitter cubes: edge (BS0xx: 1/2", 1", 10 mm, 20 mm).
CUBES = {"10mm": 10.0, "1/2in": 0.5 * IN, "20mm": 20.0, "1in": 1.0 * IN}

# --------------------------------------------------------------------------- #
# wave 2: fibre, apertures, brackets, cage mounts, rotation platforms
# --------------------------------------------------------------------------- #
#
# Sources (public pages, read 2026-11; dimensions a drawing would give but
# no page states are marked Estimated where they are used):
#
# * Fibre adapter plates SM1FC / SM1FCA / SM1SMA and SM05FC / SM05FCA /
#   SM05SMA: https://www.thorlabs.com/terminated-fiber-adapters and
#   https://www.thorlabs.com/thorproduct.cfm?partnumber=SM1FCA (external
#   SM1 / SM05 thread; FC/APC plates have a 4 deg mechanical angle; wide
#   2.2 mm FC key; two blind spanner dimples on the front; unthreaded disk
#   thicknesses FC/PC 2.5 mm, FC/APC 2.5 mm (Ø1") / 1.5 mm (Ø1/2"), SMA
#   3.2 mm; HASMA barrel 1/4"-36).
# * Connector standards: FC coupling thread M8 x 0.75, Ø2.5 mm ferrule
#   (IEC 61754-13); SMA 905 coupling thread 1/4"-36 UNS, Ø3.175 mm ferrule
#   (IEC 61754-22).
# * Fixed-focus collimators F220FC-1550:
#   https://www.thorlabs.com/fixed-focus-collimation-packages-fcpc-connectors
#   (Ø11 mm housing, M11 x 0.5 external thread, f = 11.29 mm, NA 0.24);
#   AD11F (SM1-threaded adapter with a Ø11.0 mm (0.43") bore):
#   https://www.thorlabs.com/thorproduct.cfm?partnumber=AD11F.
# * Lever iris SM1D12D (Ø0.8 - Ø12 mm, SM1 lens-tube compatible):
#   https://www.thorlabs.com/thorproduct.cfm?partnumber=SM1D12D and
#   https://www.3doptix.com/catalog/optomechanics/mount-accessories/thorlabs/SM1D12D.
# * Fixed filter / mirror mount FMP1 (Ø1" optics, Ø0.94" (23.9 mm) clear
#   aperture, 8-32 / M4 post tap): https://www.thorlabs.com/thorproduct.cfm?partnumber=FMP1.
# * Right-angle plate AP90 (face A: four 1/4"-20 (M6) clearance slots, seven
#   1/4"-20 (M6) taps, two counterbores; face B: two 1.30" (34 mm) long
#   clearance slots, two counterbores): https://www.thorlabs.com/thorproduct.cfm?partnumber=AP90.
# * Mounting bases BA1 (1" x 3" x 3/8") / BA2 (2" x 3" x 3/8"), bottom
#   relief cut: https://www.thorlabs.com/thorproduct.cfm?partnumber=BA2.
# * Kinematic cage mirror mount KCB1 (30 mm cage, Ø1" optic, two 3/16"-100
#   adjusters, +/-4 deg, four 4-40 tapped rod holes, one 8-32 and one
#   1/4"-20 tap): https://www.thorlabs.com/thorproduct.cfm?partnumber=KCB1
#   and https://www.3doptix.com/catalog/optomechanics/cage-components/thorlabs/KCB1.
# * Cage XY translator CXY1 (+/-1 mm, SM1 bore, two 3/16"-100 adjusters):
#   https://www.thorlabs.com/thorproduct.cfm?partnumber=CXY1.
# * Rotation platform RP01 (Ø2" platform, 2.45" square base, 0.63" platform
#   height, 8-32 (M4) and 1/4"-20 (M6) platform taps, 360 deg, 2 deg scale):
#   https://www.thorlabs.com/thorproduct.cfm?partnumber=RP01.

# Fibre connectors: coupling thread (name, major Ø, pitch), ferrule Ø,
# key slot width (FC), mechanical angle of the ferrule bore (deg).
# ``reach``: how far the ferrule end sits below the connector's reference
# face (where the coupling nut stops); a bulkhead puts the ferrule end
# flush with its rear face, so the receptacle boss is ``reach`` minus the
# disk thickness tall. Estimated: reach.
FIBRE_CONNECTORS: Dict[str, Dict] = {
    "FC/PC": {"thread": "M8x0.75", "major": 8.0, "pitch": 0.75, "ferrule": 2.5, "key_w": 2.2, "angle": 0.0, "reach": 8.5},
    "FC/APC": {"thread": "M8x0.75", "major": 8.0, "pitch": 0.75, "ferrule": 2.5, "key_w": 2.2, "angle": 4.0, "reach": 8.5},
    "SMA": {"thread": '1/4"-36', "major": 0.25 * IN, "pitch": IN / 36, "ferrule": 3.175, "key_w": None, "angle": 0.0, "reach": 9.7},
}  # fmt: skip
# Disk thickness per SM series and connector (stated for the unthreaded
# Ø1" / Ø1/2" disks of the same family).
FIBRE_DISK_T = {
    "SM1": {"FC/PC": 2.5, "FC/APC": 2.5, "SMA": 3.2},
    "SM05": {"FC/PC": 2.5, "FC/APC": 1.5, "SMA": 3.2},
}
FIBRE_KEY_DEPTH = 2.0  # Estimated
FIBRE_DIMPLE = (1.0, 0.8)  # Estimated spanner dimple Ø x depth

# Fixed-focus collimators (F220-style): housing Ø, thread, focal length
# (stated for F220FC-1550; the APC / SMA packages are taken as the same
# optic), clear aperture and length (Estimated; the F220SMA drawing gives
# 18.2 mm).
COLLIMATORS = {
    "F220FC-1550": {"connector": "FC/PC", "d": 11.0, "thread": "M11x0.5", "f": 11.29, "ca": 5.5, "length": 18.2},
    "F220APC-1550": {"connector": "FC/APC", "d": 11.0, "thread": "M11x0.5", "f": 11.29, "ca": 5.5, "length": 18.2},
    "F220SMA-1550": {"connector": "SMA", "d": 11.0, "thread": "M11x0.5", "f": 11.29, "ca": 5.5, "length": 18.2},
}  # fmt: skip

# Lever iris (SM1D12D-style): aperture range stated; housing Estimated.
IRIS_RANGE = (0.8, 12.0)
