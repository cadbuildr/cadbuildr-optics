# Changelog

All notable changes to `cadbuildr-optics` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-11-29

### Added

- Fibre (`fibre.py`): `FibreAdapterPlate` (SM1FC / SM1FCA / SM1SMA and
  SM05FC / SM05FCA / SM05SMA compatible: external SM thread, FC M8 x 0.75
  receptacle with the 2.2 mm key slot or SMA 1/4"-36, ferrule bore tilted
  4 deg on FC/APC, blind spanner dimples), `FibreConnectorEnvelope`,
  `FibreCollimator` (F220-style Ø11 mm, M11 x 0.5, f = 11.29 mm),
  `CollimatorAdapter` (AD11F); `FibrePort` / `FibrePlug` (rigid, the
  connector family must match) and `CollimatorBore` / `CollimatorBody`
  (slider) interfaces.
- Irises and filters (`apertures.py`): `LeverIris` (SM1D12D-style,
  Ø0.8-12 mm, leaf annulus and lever at the set aperture),
  `FixedFilterMount` (FMP1-style, Ø23.9 mm clear aperture).
- Brackets and bases (`brackets.py`): `RightAngleBracket` (AP90-style:
  seven taps, four slots, two counterbores on the face; two 1.30" slots
  and two counterbores on the base), `BasePlate` (BA1 / BA2 outline,
  slots, taps, bottom relief cut).
- Cage mounts (`cage_mounts.py`): `KinematicCageMirror` (KCB1-style 45 deg
  body with SM1 bores and 4-40 tapped rod holes, kinematic plate, Ø1"
  mirror on the beam crossing, two 3/16"-100 `FineAdjuster`s),
  `CageXYMount` (CXY1-style SM1 ring on a planar joint, +/-1 mm);
  `XYSeat` / `XYCarrier` interfaces.
- 16 mm (SM05) cage: `CagePlate("16mm")` (SP02-style, 4-40 / M3 post tap),
  `CageRod(length, "16mm")` (Ø4 mm SR-style, 2-56 taps).
- `RotationPlatform` (RP01-style Ø2" platform on a revolute joint, 2.45"
  base, 0.63" platform height, 8-32 / 1/4"-20 platform taps).
- `post_height_plan` / `axis_height` (`heights.py`): catalogue post +
  holder pairs for a target beam height.
- Tests: kernel-free Monte-Carlo check of every new part's closed-form
  volume against its built operations (`tests/_montecarlo.py`), hand
  volumes, bounding boxes, mates and limits.

### Changed

- `CageRod` takes `cage` (default `30mm`); `CagePlate` takes `cage="16mm"`.
  Thread names `2-56` and `M2` are accepted for taps.

## [0.1.0] - 2026-11-28

### Added

- Breadboards and tables: `Breadboard` (MB-series compatible, 12.7 mm, M6 on
  25 mm / 1/4"-20 on 1", countersunk tapped through grid, counterbored corner
  mounting holes), `OpticalTableEnvelope` (honeycomb table / breadboard
  envelope with the real top grid); `TableSurface` planar placement and
  on-demand `TappedHole` grid interfaces (`hole(i, j)`); `hole_detail` for
  fast previews.
- Posts: `OpticalPost` (TR-series compatible Ø12.7 mm, 8-32 / M4 and
  1/4"-20 / M6 taps, side hole, metric groove), `PillarPost` (Ø1"),
  `SetscrewStud`, `PostHolder` and `PedestalPostHolder` (real bore, relief
  cut, thumbscrew tap), `Thumbscrew`, `PedestalBaseAdapter`, `ClampingFork`
  (CF038 / CF125 / CF175 slots), `PostAssembly` with the height as a limited
  slider (`Post` <-> `PostBore`).
- Mounts: `FixedLensMount` (SM05 / SM1 / SM2), `RetainingRing`,
  `KinematicMirrorMount` (KM100 / KM200-style plates, pivot ball, two 1/4"-80
  adjusters), `RotationMount` (revolute rotor).
- Cage systems: `CageRod` (ER lengths), `CagePlate` (30 mm SM1 / 60 mm SM2,
  locking setscrew taps), `CageCube`; plates slide on rods (`cage_on_rods`).
- Lens tubes: `LensTube` (SMxLyy lengths), `LensTubeCoupler`, `ThreadAdapter`.
- Stages: `TranslationStage` (MT1 ball-bearing / DT12 dovetail envelopes with
  the real taps; travel as a limited slider).
- Optics: `PlanoConvexLens` (LA-series), `BiConvexLens` (LB-series),
  `SphericalLens` (any R1 / R2 / CT / Ø) as true spherical-cap solids,
  `FlatMirror`, `BeamsplitterCube`; thick-lens lensmaker and ABCD
  matrices (`paraxial`), beam-path coaxiality checks.
- Demos: `MountedLens`, `BeamExpander` (afocal spacing from the ABCD
  solution, pedestal + fork placement), `CageCollimator` (source plate slid to
  the front focal point), with paraxial `__checks__`.
