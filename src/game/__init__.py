"""Game-only models and logic for the Sentence Builder prototype."""

"""Game-only components, separate from Sentence Engine records."""

from src.game.scenario_model import GameScenario, ScenarioDataError
from src.game.scenario_repository import ScenarioRepository, ScenarioRepositoryError
from src.game.scenario_validator import ScenarioValidationResult, ScenarioValidator
from src.game.particle_composer import (
    ComposedTile,
    ParticleChoice,
    ParticleComposer,
    ParticleComposition,
    ParticleCompositionError,
)
from src.game.scenario_tile_builder import (
    ScenarioGameTile,
    ScenarioTileBank,
    ScenarioTileBuildError,
    ScenarioTileBuilder,
)
from src.game.construction_state import (
    CompletionRequirements,
    ConstructionProgress,
    ConstructionState,
    ConstructionStatus,
    SelectedTile,
)
from src.game.game_session import GameSession, GameSessionError, ParticleSlotAssignmentRequired
from src.game.sentence_reconstructor import (
    ParticleAssignment,
    ReconstructionResult,
    SentenceReconstructionError,
    SentenceReconstructor,
)

__all__ = [
    "GameScenario", "ScenarioDataError", "ScenarioRepository", "ScenarioRepositoryError",
    "ScenarioValidationResult", "ScenarioValidator",
    "ComposedTile", "ParticleChoice", "ParticleComposer", "ParticleComposition",
    "ParticleCompositionError",
    "ScenarioGameTile", "ScenarioTileBank", "ScenarioTileBuildError", "ScenarioTileBuilder",
    "CompletionRequirements", "ConstructionProgress", "ConstructionState",
    "ConstructionStatus", "SelectedTile", "GameSession", "GameSessionError",
    "ParticleSlotAssignmentRequired",
    "ParticleAssignment", "ReconstructionResult", "SentenceReconstructionError",
    "SentenceReconstructor",
]
