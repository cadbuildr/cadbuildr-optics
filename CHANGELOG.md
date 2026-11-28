# Changelog

All notable changes to `cadbuildr-optics` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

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
