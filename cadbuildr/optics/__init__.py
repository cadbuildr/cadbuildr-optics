"""cadbuildr-optics: optomechanics compatible with the Thorlabs-style
Ø1/2" post / SM-thread / 30 mm cage ecosystem, from public catalogue
dimensions (vendor part numbers are used for compatibility only).

* Breadboards and tables (:mod:`.breadboards`): MB-style aluminium
  breadboards (M6 on 25 mm / 1/4"-20 on 1"), honeycomb table envelopes;
  ``TableSurface`` (planar) and on-demand ``TappedHole`` grid interfaces.
* Posts (:mod:`.posts`): Ø12.7 mm posts, Ø25.4 mm pillar posts, studs,
  post holders with thumbscrew, relief cut and bore, pedestal holders,
  base adapters, clamping forks; ``Post`` in ``PostBore`` is a slider.
* Mounts (:mod:`.mounts`): SM05 / SM1 / SM2 fixed lens mounts, retaining
  rings, KM100 / KM200-style kinematic mirror mounts, rotation mounts.
* Cage (:mod:`.cage`): 30 / 60 mm cage rods, plates (slide along their
  rods), cubes. Lens tubes (:mod:`.tubes`): tubes, couplers, adapters.
* Stages (:mod:`.stages`): ball-bearing / dovetail stage envelopes with
  the real taps and travel limits.
* Optics (:mod:`.elements`): spherical lenses as true spherical caps,
  mirrors, beamsplitter cubes; paraxial checks (:mod:`.paraxial`).
* Demos (:mod:`.demos`): mounted lens, beam expander, cage collimator.
"""

LIBRARY_ID = "optics"
LIBRARY_NAME = "Optics"
LIBRARY_TAB = "Optics"

TOOLBAR = {
    "tab": LIBRARY_TAB,
    "sections": [
        {"id": "tables", "label": "Breadboards", "items": ["Breadboard", "OpticalTableEnvelope"]},
        {
            "id": "posts",
            "label": "Posts",
            "items": [
                "OpticalPost", "PillarPost", "SetscrewStud", "PostHolder", "PedestalPostHolder",
                "Thumbscrew", "PedestalBaseAdapter", "ClampingFork", "PostAssembly",
            ],
        },
        {
            "id": "mounts",
            "label": "Mounts",
            "items": [
                "FixedLensMount", "RetainingRing", "KinematicMirrorMount", "KMBackPlate", "KMFrontPlate",
                "KMAdjuster", "PivotBall", "RotationMount", "RotationMountHousing", "RotationMountRotor",
            ],
        },
        {"id": "cage", "label": "Cage system", "items": ["CageRod", "CagePlate", "CageCube"]},
        {"id": "tubes", "label": "Lens tubes", "items": ["LensTube", "LensTubeCoupler", "ThreadAdapter"]},
        {
            "id": "stages",
            "label": "Stages",
            "items": ["TranslationStage", "StageBaseEnvelope", "StagePlatformEnvelope", "StageActuatorEnvelope"],
        },
        {
            "id": "optics",
            "label": "Optics",
            "items": ["PlanoConvexLens", "BiConvexLens", "SphericalLens", "FlatMirror", "BeamsplitterCube"],
        },
        {"id": "assemblies", "label": "Assemblies", "items": ["MountedLens", "BeamExpander", "CageCollimator"]},
    ],
}  # fmt: skip

from . import interfaces  # noqa: E402,F401  (registers the mate rules)
from .breadboards import (
    HOLE_DETAIL,
    Breadboard,
    GridPlate,
    OpticalTableEnvelope,
)  # noqa: E402
from .cage import (
    CageCube,
    CagePlate,
    CageRod,
    cage_on_rods,
    rod_positions,
)  # noqa: E402
from .demos import BeamExpander, CageCollimator, MountedLens, ring_offset  # noqa: E402
from .elements import (  # noqa: E402
    BeamsplitterCube,
    BiConvexLens,
    FlatMirror,
    Lens,
    PlanoConvexLens,
    SphericalLens,
    lens_profile,
)
from .errors import (
    BeamPathError,
    OpticsError,
    OutOfRange,
    ThreadMismatch,
    UnknownSize,
)  # noqa: E402
from .interfaces import (  # noqa: E402
    CageRodBore,
    CageRodEnd,
    ForkJaw,
    OpticFace,
    OpticSeat,
    PedestalFlange,
    Post,
    PostBore,
    SMThread,
    StageCarriage,
    StageRail,
    StudEnd,
    TableFoot,
    TableSurface,
    TappedHole,
)
from .interfaces import CageRod as CageRodAxis  # noqa: E402
from .mounts import (  # noqa: E402
    FixedLensMount,
    KMAdjuster,
    KMBackPlate,
    KMFrontPlate,
    KinematicMirrorMount,
    PivotBall,
    RetainingRing,
    RotationMount,
    RotationMountHousing,
    RotationMountRotor,
)
from .paraxial import (  # noqa: E402
    Surface,
    afocal_spacing,
    axis_pose,
    beam_path_issues,
    collimation,
    lens_train,
    lensmaker,
    system_matrix,
    thick_lens,
)
from .posts import (  # noqa: E402
    ClampingFork,
    OpticalPost,
    PedestalBaseAdapter,
    PedestalPostHolder,
    PillarPost,
    PostAssembly,
    PostHolder,
    SetscrewStud,
    Thumbscrew,
)
from ._base import sm_thread  # noqa: E402
from .stages import (  # noqa: E402
    StageActuatorEnvelope,
    StageBaseEnvelope,
    StagePlatformEnvelope,
    TranslationStage,
)
from .tubes import LensTube, LensTubeCoupler, ThreadAdapter  # noqa: E402

__all__ = [
    "HOLE_DETAIL", "LIBRARY_ID", "TOOLBAR",
    "BeamExpander", "BeamPathError", "BeamsplitterCube", "BiConvexLens", "Breadboard",
    "CageCollimator", "CageCube", "CagePlate", "CageRod", "CageRodAxis", "CageRodBore", "CageRodEnd",
    "ClampingFork", "FixedLensMount", "FlatMirror", "ForkJaw", "GridPlate", "KMAdjuster", "KMBackPlate",
    "KMFrontPlate", "KinematicMirrorMount", "Lens", "LensTube", "LensTubeCoupler", "MountedLens",
    "OpticFace", "OpticSeat", "OpticalPost", "OpticalTableEnvelope", "OpticsError", "OutOfRange",
    "PedestalBaseAdapter", "PedestalFlange", "PedestalPostHolder", "PillarPost", "PivotBall",
    "PlanoConvexLens", "Post", "PostAssembly", "PostBore", "PostHolder", "RetainingRing",
    "RotationMount", "RotationMountHousing", "RotationMountRotor", "SMThread", "SetscrewStud",
    "SphericalLens", "StageActuatorEnvelope", "StageBaseEnvelope", "StageCarriage",
    "StagePlatformEnvelope", "StageRail", "StudEnd", "Surface", "TableFoot", "TableSurface",
    "TappedHole", "ThreadAdapter", "ThreadMismatch", "Thumbscrew", "TranslationStage", "UnknownSize",
    "afocal_spacing", "axis_pose", "beam_path_issues", "cage_on_rods", "collimation", "lens_profile",
    "lens_train", "lensmaker", "ring_offset", "rod_positions", "sm_thread", "system_matrix", "thick_lens",
]  # fmt: skip
