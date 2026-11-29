"""Validated immutable input contract and adapter for B1-B5 reconstruction data."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from src.game.language_evaluation.evaluation_models import NormalizedParticleAssignment


class EvaluationContractError(ValueError):
    """Raised when an evaluation submission is structurally invalid."""


VALID_MODES = frozenset(("challenge", "guided"))
VALID_CONSTRUCTION_STATES = frozenset(("EMPTY", "BUILDING", "PARTIAL", "COMPLETE"))


@dataclass(frozen=True)
class EvaluationInput:
    scenario_id: str
    mode: str
    surface_text: str
    token_sequence: tuple[str, ...]
    particle_assignments: tuple[NormalizedParticleAssignment, ...]
    is_empty: bool
    construction_status: str
    missing_token_ids: tuple[str, ...] = ()
    missing_particle_slot_ids: tuple[str, ...] = ()
    reconstruction_warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text(self.scenario_id, "scenario_id")
        if not isinstance(self.mode, str) or self.mode not in VALID_MODES:
            raise EvaluationContractError("mode must be 'challenge' or 'guided'")
        if not isinstance(self.surface_text, str):
            raise EvaluationContractError("surface_text must be text")
        if type(self.is_empty) is not bool:
            raise EvaluationContractError("is_empty must be boolean")
        if not isinstance(self.construction_status, str) or self.construction_status not in VALID_CONSTRUCTION_STATES:
            raise EvaluationContractError("construction_status must be EMPTY, BUILDING, PARTIAL, or COMPLETE")

        tokens = _texts(self.token_sequence, "token_sequence")
        assignments = tuple(self.particle_assignments)
        if any(not isinstance(item, NormalizedParticleAssignment) for item in assignments):
            raise EvaluationContractError("particle_assignments must contain normalized assignment records")
        assignments = tuple(sorted(assignments))
        seen: set[tuple[str, str]] = set()
        for item in assignments:
            _text(item.token_id, "particle assignment token_id")
            _text(item.slot_id, "particle assignment slot_id")
            _text(item.particle, "particle assignment particle")
            key = (item.token_id, item.slot_id)
            if key in seen:
                raise EvaluationContractError(
                    f"duplicate or conflicting particle assignment for token {item.token_id!r}, slot {item.slot_id!r}"
                )
            seen.add(key)
        missing_tokens = _texts(self.missing_token_ids, "missing_token_ids")
        missing_slots = _texts(self.missing_particle_slot_ids, "missing_particle_slot_ids")
        warnings = _texts(self.reconstruction_warnings, "reconstruction_warnings")
        if self.construction_status == "EMPTY" and (not self.is_empty or tokens or assignments):
            raise EvaluationContractError("EMPTY construction must have is_empty=True and no selected tokens or particles")
        if self.is_empty and self.construction_status != "EMPTY":
            raise EvaluationContractError("is_empty=True requires construction_status='EMPTY'")
        object.__setattr__(self, "token_sequence", tokens)
        object.__setattr__(self, "particle_assignments", assignments)
        object.__setattr__(self, "missing_token_ids", missing_tokens)
        object.__setattr__(self, "missing_particle_slot_ids", missing_slots)
        object.__setattr__(self, "reconstruction_warnings", warnings)

    @classmethod
    def from_reconstruction(
        cls,
        reconstruction,
        *,
        construction_status: str,
        missing_token_ids: Iterable[str] = (),
        missing_particle_slot_ids: Iterable[str] = (),
    ) -> "EvaluationInput":
        """Adapt ReconstructionResult plus an explicit public progress snapshot.

        The caller obtains missing IDs from GameSession.check_completion(); this
        adapter never takes or mutates a GameSession and never invents progress.
        """
        required = ("scenario_id", "mode", "surface_text", "token_sequence",
                    "particle_assignments", "is_empty", "warnings")
        if reconstruction is None or any(not hasattr(reconstruction, name) for name in required):
            raise EvaluationContractError("reconstruction must provide the ReconstructionResult fields")
        try:
            assignments = tuple(NormalizedParticleAssignment(x.token_id, x.slot_id, x.particle)
                                for x in reconstruction.particle_assignments)
        except (AttributeError, TypeError) as exc:
            raise EvaluationContractError("reconstruction contains malformed particle assignments") from exc
        try:
            return cls(
                reconstruction.scenario_id,
                reconstruction.mode,
                reconstruction.surface_text,
                tuple(reconstruction.token_sequence),
                assignments,
                reconstruction.is_empty,
                construction_status,
                tuple(missing_token_ids),
                tuple(missing_particle_slot_ids),
                tuple(reconstruction.warnings),
            )
        except (TypeError, AttributeError) as exc:
            raise EvaluationContractError(f"malformed reconstruction or progress snapshot: {exc}") from exc


def _text(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise EvaluationContractError(f"{field} must be a non-empty string")


def _texts(value: object, field: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise EvaluationContractError(f"{field} must be a sequence of strings")
    try:
        result = tuple(value)
    except TypeError as exc:
        raise EvaluationContractError(f"{field} must be a sequence of strings") from exc
    if any(not isinstance(item, str) or not item.strip() for item in result):
        raise EvaluationContractError(f"{field} must contain non-empty strings")
    return result
