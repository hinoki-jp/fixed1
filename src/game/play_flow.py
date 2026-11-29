"""Immutable application flow joining Game Engine v0.2 stages without UI code."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from src.game.construction_state import ConstructionProgress
from src.game.game_session import GameSession
from src.game.language_evaluation import EvaluationInput, EvaluationResult, LanguageEvaluationEngine
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import DEFAULT_SCENARIO_DATASET, ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder
from src.game.sentence_reconstructor import ReconstructionResult, SentenceReconstructor


PlayMode = Literal["challenge", "guided"]


class PlayFlowError(ValueError):
    """Raised when a play flow cannot start or an action is invalid."""


@dataclass(frozen=True)
class GamePlayState:
    scenario: GameScenario
    session: GameSession
    last_progress: ConstructionProgress | None = None
    reconstruction: ReconstructionResult | None = None
    evaluation: EvaluationResult | None = None


class GamePlayFlow:
    """Coordinate real B1-B5 modules; all state-changing actions return new values."""

    def __init__(
        self,
        scenario_repository: ScenarioRepository | None = None,
        *,
        composer: ParticleComposer | None = None,
        tile_builder: ScenarioTileBuilder | None = None,
        reconstructor: SentenceReconstructor | None = None,
        evaluation_engine: LanguageEvaluationEngine | None = None,
    ):
        self.scenario_repository = scenario_repository or ScenarioRepository(DEFAULT_SCENARIO_DATASET)
        self.composer = composer or ParticleComposer()
        self.tile_builder = tile_builder or ScenarioTileBuilder()
        self.reconstructor = reconstructor or SentenceReconstructor()
        self.evaluation_engine = evaluation_engine or LanguageEvaluationEngine()

    def start(self, scenario_id: str, mode: PlayMode) -> GamePlayState:
        scenario = self.scenario_repository.get(scenario_id)
        if scenario is None:
            raise PlayFlowError(f"Unknown scenario_id: {scenario_id!r}")
        composition = self.composer.compose(scenario, mode)
        tile_bank = self.tile_builder.build(composition)
        session = GameSession.start(scenario, tile_bank)
        return GamePlayState(scenario=scenario, session=session)

    def select_tile(self, play: GamePlayState, tile_id: str, *, slot_id: str | None = None) -> GamePlayState:
        return self._after_edit(play, session=play.session.select_tile(tile_id, slot_id=slot_id))

    def remove_tile(self, play: GamePlayState, tile_id: str) -> GamePlayState:
        return self._after_edit(play, session=play.session.remove_tile(tile_id))

    def reorder_tile(self, play: GamePlayState, tile_id: str, new_index: int) -> GamePlayState:
        return self._after_edit(play, session=play.session.reorder_tile(tile_id, new_index))

    def clear(self, play: GamePlayState) -> GamePlayState:
        return self._after_edit(play, session=play.session.clear_construction())

    def check_completion(self, play: GamePlayState) -> tuple[GamePlayState, ConstructionProgress]:
        checked_session, progress = play.session.check_completion()
        return replace(
            play,
            session=checked_session,
            last_progress=progress,
            reconstruction=None,
            evaluation=None,
        ), progress

    def submit(self, play: GamePlayState) -> GamePlayState:
        """Reconstruct and evaluate once, only when this explicit action is called."""
        checked_session, progress = play.session.check_completion()
        reconstruction = self.reconstructor.reconstruct(checked_session, play.scenario)
        # GameSession.check_completion reports an empty construction as PARTIAL.
        # Preserve the explicit EMPTY input state while still passing actual
        # missing requirements from its public progress result.
        status = "EMPTY" if reconstruction.is_empty else checked_session.construction_status.value
        evaluation_input = EvaluationInput.from_reconstruction(
            reconstruction,
            construction_status=status,
            missing_token_ids=progress.missing_token_ids,
            missing_particle_slot_ids=progress.missing_particle_slot_ids,
        )
        result = self.evaluation_engine.evaluate(evaluation_input, play.scenario)
        return replace(
            play,
            session=checked_session,
            last_progress=progress,
            reconstruction=reconstruction,
            evaluation=result,
        )

    @staticmethod
    def _after_edit(play: GamePlayState, *, session: GameSession) -> GamePlayState:
        return replace(play, session=session, last_progress=None, reconstruction=None, evaluation=None)
