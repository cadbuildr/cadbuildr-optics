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
* Fibre (:mod:`.fibre`): SM1 / SM05 FC/PC, FC/APC and SMA adapter plates,
  connector envelopes, F220-style collimators and their SM1 adapter.
* Apertures (:mod:`.apertures`): SM1 lever iris, FMP1-style filter mount.
* Brackets (:mod:`.brackets`): AP90-style right-angle plate, BA1 / BA2
  base plates.
* Cage mounts (:mod:`.cage_mounts`): KCB1-style right-angle kinematic cage
  mirror, CXY1-style cage XY translator; 16 mm (SM05) cage plates and rods
  in :mod:`.cage`.
* Rotation platforms (:mod:`.stages`): RP01-style Ø2" platform.
* Heights (:mod:`.heights`): post / holder plans for a target beam height.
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
        {
            "id": "cage",
            "label": "Cage system",
            "items": [
                "CageRod", "CagePlate", "CageCube", "KinematicCageMirror", "KCBBody", "KCBPlate", "FineAdjuster",
                "CageXYMount", "CageXYFrame", "CageXYRing",
            ],
        },
        {
            "id": "fibre",
            "label": "Fibre",
            "items": ["FibreAdapterPlate", "FibreConnectorEnvelope", "FibreCollimator", "CollimatorAdapter"],
        },
        {"id": "apertures", "label": "Irises and filters", "items": ["LeverIris", "FixedFilterMount"]},
        {"id": "brackets", "label": "Brackets and bases", "items": ["RightAngleBracket", "BasePlate"]},
        {"id": "tubes", "label": "Lens tubes", "items": ["LensTube", "LensTubeCoupler", "ThreadAdapter"]},
        {
            "id": "stages",
            "label": "Stages",
            "items": [
                "TranslationStage", "StageBaseEnvelope", "StagePlatformEnvelope", "StageActuatorEnvelope",
                "RotationPlatform", "RotationPlatformBase", "RotationPlatformTop",
            ],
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
from .apertures import FixedFilterMount, LeverIris, iris_lever_angle  # noqa: E402
from .brackets import BasePlate, RightAngleBracket  # noqa: E402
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
from .cage_mounts import (  # noqa: E402
    CageXYFrame,
    CageXYMount,
    CageXYRing,
    FineAdjuster,
    KCBBody,
    KCBPlate,
    KinematicCageMirror,
)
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
from .fibre import (  # noqa: E402
    CollimatorAdapter,
    FibreAdapterPlate,
    FibreCollimator,
    FibreConnectorEnvelope,
)
from .heights import axis_height, post_height_plan  # noqa: E402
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
    CollimatorBody,
    CollimatorBore,
    FibrePlug,
    FibrePort,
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
    XYCarrier,
    XYSeat,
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
    RotationPlatform,
    RotationPlatformBase,
    RotationPlatformTop,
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
    "BasePlate", "CageXYFrame", "CageXYMount", "CageXYRing", "CollimatorAdapter", "CollimatorBody",
    "CollimatorBore", "FibreAdapterPlate", "FibreCollimator", "FibreConnectorEnvelope", "FibrePlug",
    "FibrePort", "FineAdjuster", "FixedFilterMount", "KCBBody", "KCBPlate", "KinematicCageMirror",
    "LeverIris", "RightAngleBracket", "RotationPlatform", "RotationPlatformBase", "RotationPlatformTop",
    "XYCarrier", "XYSeat", "axis_height", "iris_lever_angle", "post_height_plan",
    "afocal_spacing", "axis_pose", "beam_path_issues", "cage_on_rods", "collimation", "lens_profile",
    "lens_train", "lensmaker", "ring_offset", "rod_positions", "sm_thread", "system_matrix", "thick_lens",
]  # fmt: skip
