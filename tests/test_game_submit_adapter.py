import json
import unittest
from dataclasses import replace
from pathlib import Path

from src.game.game_session import GameSession
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder
from src.game.sentence_reconstructor import SentenceReconstructor
from src.game.language_evaluation.c2_contracts import (
    ProfileCompleteness, SourceTrust, StructuralOutcome, ConstructionState,
    assert_mode_equivalent,
)
from src.game.language_evaluation.runtime_orchestrator import (
    RuntimeEvidencePath, RuntimeOrchestrationError, RuntimeOrchestrator,
)
from src.game.language_evaluation.submission_matcher import MatchOutcome, ExactStructuralMatcher
from src.game.language_evaluation.evidence_contracts import DecisionStatus

from src.game.language_evaluation.game_submit_adapter import (
    AdapterInputError, AdapterRuntimeError, GameLikeSubmission,
    GameToSnapshotAdapter, ParticleChoiceInput, ReconstructionCapture,
    ScopeRegistryRecord, SelectedTileInput, TileInput,
    capture_game_like_submission, scenario_digest,
)


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class CountingProvider:
    version = "must-not-be-called-in-c2-5"

    def __init__(self):
        self.calls = []

    def load_bundle(self, snapshot):
        self.calls.append(snapshot.digest)
        raise AssertionError("C2.5 test-only adapter must not call a provider")


def _choice(choice):
    return ParticleChoiceInput(choice.slot_id, choice.particle)


def _tile(tile):
    return TileInput(
        tile.tile_id, tile.display_text, tile.kind, tile.token_id,
        tuple(tile.slot_ids), tuple(_choice(x) for x in tile.particle_choices),
    )


def _selected(tile):
    return SelectedTileInput(
        tile.tile_id, tile.display_text, tile.kind, tile.token_id,
        tuple(tile.slot_ids), tuple(tile.assigned_slot_ids),
        tuple(_choice(x) for x in tile.particle_choices),
    )


def make_capture(scenario, mode="challenge", *, complete=True, particle_first=True,
                 tile_display_overrides=None, extra_selected=(), bank_filter=None,
                 session_scenario_id=None):
    """Build a frozen adapter fixture using real Composer/Builder/Session/Reconstructor."""
    raw = scenario.to_dict() if isinstance(scenario, GameScenario) else scenario
    record = GameScenario.from_dict(raw)
    composition = ParticleComposer().compose(record, mode)
    bank = ScenarioTileBuilder().build(composition, shuffle=False)
    tiles = list(bank.tiles)
    overrides = tile_display_overrides or {}
    tiles = [replace(t, display_text=overrides.get(t.tile_id, t.display_text)) for t in tiles]
    if bank_filter is not None:
        tiles = [t for t in tiles if t.tile_id in bank_filter]
    bank = replace(bank, tiles=tuple(tiles))
    session = GameSession.start(record, bank)

    blueprint = record.data[f"{mode}_blueprint"]
    required_tokens = session.completion_requirements.required_token_ids
    required_slots = session.completion_requirements.required_particle_slot_ids
    target_by_token = {}
    for slot in record.data["particle_slots"]:
        if slot["required"] and slot["slot_id"] in required_slots:
            target_by_token.setdefault(slot["token_id"], {})[slot["slot_id"]] = slot["allowed_particles"][0]

    if mode == "challenge":
        particle_steps = []
        for token_id, choices in target_by_token.items():
            for slot_id, particle in choices.items():
                tile = next(
                    t for t in bank.tiles
                    if t.kind == "particle" and t.token_id == token_id
                    and any(c.slot_id == slot_id and c.particle == particle for c in t.particle_choices)
                )
                particle_steps.append((tile.tile_id, slot_id))
        lexical_steps = [
            next(t.tile_id for t in bank.tiles if t.kind == "vocabulary" and t.token_id == token_id)
            for token_id in blueprint["token_ids"]
        ]
        steps = (particle_steps + [(tile_id, None) for tile_id in lexical_steps]
                 if particle_first else [(tile_id, None) for tile_id in lexical_steps] + particle_steps)
        if not complete:
            # Keep a structurally valid non-empty prefix but omit one required lexical tile.
            omitted = required_tokens[-1] if required_tokens else None
            steps = [step for step in steps if not (
                step[1] is None and any(
                    t.tile_id == step[0] and t.token_id == omitted and t.kind == "vocabulary"
                    for t in bank.tiles
                )
            )]
        for tile_id, slot_id in steps:
            session = session.select_tile(tile_id, slot_id=slot_id)
    else:
        steps = []
        for token_id in blueprint["token_ids"]:
            target = target_by_token.get(token_id, {})
            tile = next(
                t for t in bank.tiles if t.kind == "guided" and t.token_id == token_id
                and {c.slot_id: c.particle for c in t.particle_choices} == target
            )
            steps.append(tile.tile_id)
        if not complete and required_tokens:
            steps = [tile_id for tile_id in steps if not any(
                t.tile_id == tile_id and t.token_id == required_tokens[-1] for t in bank.tiles
            )]
        for tile_id in steps:
            session = session.select_tile(tile_id)
    for tile_id in extra_selected:
        session = session.select_tile(tile_id)

    reconstruction = SentenceReconstructor().reconstruct(session, record)
    capture = ReconstructionCapture(
        reconstruction.scenario_id, reconstruction.mode,
        reconstruction.selected_tile_ids, reconstruction.surface_text,
        reconstruction.token_sequence,
        tuple((x.tile_id, x.token_id, x.slot_id, x.particle)
              for x in reconstruction.particle_assignments),
        reconstruction.warnings, reconstruction.applied_punctuation_rule_ids,
    )
    source_tiles = tuple(_tile(t) for t in bank.tiles)
    selected = tuple(_selected(t) for t in session.construction.selected_tiles)
    if session_scenario_id is not None:
        session_id = session_scenario_id
    else:
        session_id = session.scenario_id
    return capture_game_like_submission(
        scenario_data=record.to_dict(),
        session_scenario_id=session_id,
        tile_bank_scenario_id=bank.scenario_id,
        reconstruction=capture,
        play_mode=mode,
        tile_bank_mode=bank.mode,
        tile_bank=source_tiles,
        selected_tiles=selected,
        required_token_ids=tuple(session.completion_requirements.required_token_ids),
        required_particle_slot_ids=tuple(session.completion_requirements.required_particle_slot_ids),
        valid_particle_slot_ids=tuple(session.valid_particle_slot_ids),
    )


def make_registry(scenario, *, registry_version="registry-v1", context_digest=None):
    return ScopeRegistryRecord(
        registry_schema_version=registry_version,
        record_id="scope-record-1",
        scenario_id=scenario.scenario_id,
        context_digest=context_digest or scenario_digest(scenario.data["context"]),
        intent_digest=scenario_digest(scenario.data["communicative_intent"]),
        context_id="context-test-1",
        context_profile_version="context-profile-v1",
        context_completeness="COMPLETE",
        intent_id="intent-test-1",
        intent_profile_version="intent-profile-v1",
        intent_completeness="COMPLETE",
        provenance="C2.5 synthetic scope fixture only",
    )


class GameSubmitAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {x.scenario_id: x for x in cls.scenarios}
        cls.scenario = cls.by_id["n5_going_somewhere"]

    def setUp(self):
        self.provider = CountingProvider()
        self.adapter = GameToSnapshotAdapter(RuntimeOrchestrator(self.provider))

    def test_challenge_complete_snapshot_maps_occurrences_and_runs_test_only_runtime(self):
        capture = make_capture(self.scenario, "challenge")
        result = self.adapter.submit(capture)
        self.assertEqual(result.snapshot.construction.state, ConstructionState.COMPLETE)
        self.assertEqual(result.snapshot.construction.structural_outcome, StructuralOutcome.VALID)
        self.assertEqual(result.snapshot.tile_mode.value, "SEPARATE")
        self.assertEqual(result.runtime_execution.evidence_path, RuntimeEvidencePath.TEST_ONLY_ISOLATED)
        self.assertEqual(self.provider.calls, [])
        self.assertEqual(len(result.snapshot.token_occurrences), 4)
        self.assertTrue(all(x.status is DecisionStatus.UNVERIFIED
                            for x in result.runtime_execution.evaluation.decision.dimensions.values()))

    def test_guided_lexical_text_is_scenario_text_and_particle_is_one_occurrence(self):
        capture = make_capture(self.scenario, "guided")
        result = self.adapter.submit(capture)
        occurrences = result.snapshot.token_occurrences
        school = next(x for x in occurrences if x.text == "学校")
        particle = next(x for x in occurrences if x.text == "に")
        self.assertEqual(school.kind.value, "LEXICAL")
        self.assertEqual(particle.kind.value, "PARTICLE")
        self.assertEqual(len([x for x in occurrences if x.text == "学校に"]), 0)
        assignment = next(x for x in result.snapshot.particle_assignments if x.particle == "に")
        self.assertEqual(assignment.host_occurrence_id, school.occurrence_id)

    def test_challenge_particle_selected_before_host_still_attaches_to_exact_host(self):
        capture = make_capture(self.scenario, "challenge", particle_first=True)
        result = self.adapter.submit(capture)
        assignment = next(x for x in result.snapshot.particle_assignments if x.particle == "に")
        host = next(x for x in result.snapshot.token_occurrences
                    if x.occurrence_id == assignment.host_occurrence_id)
        self.assertEqual(host.text, "学校")
        self.assertEqual(result.snapshot.surface_text, capture.reconstruction.surface_text)

    def test_punctuation_boundary_counts_lexical_host_and_particle(self):
        raw = self.scenario.to_dict()
        raw["punctuation_rules"].append({
            "rule_id": "comma-after-school", "after_token_id": "school", "text": "、"
        })
        scenario = GameScenario.from_dict(raw)
        for mode in ("challenge", "guided"):
            capture = make_capture(scenario, mode)
            result = self.adapter.submit(capture)
            mark = next(x for x in result.snapshot.punctuation if x.punctuation_id == "comma-after-school")
            school = next(x for x in result.snapshot.token_occurrences if x.text == "学校")
            particle = next(x for x in result.snapshot.token_occurrences if x.text == "に")
            self.assertEqual(mark.boundary_index, school.sequence_index + 2)
            self.assertEqual(particle.sequence_index, school.sequence_index + 1)

    def test_challenge_display_mismatch_is_invalid_structure_not_wrong_japanese(self):
        base = make_capture(self.scenario, "challenge")
        bank = list(base.tile_bank)
        selected = list(base.selected_tiles)
        target = next(x for x in bank if x.kind == "vocabulary" and x.token_id == "school")
        bad = replace(target, display_text="学校へ")
        bank[bank.index(target)] = bad
        selected_target = next(x for x in selected if x.tile_id == target.tile_id)
        selected[selected.index(selected_target)] = replace(selected_target, display_text="学校へ")
        reconstruction = replace(base.reconstruction, surface_text=base.reconstruction.surface_text.replace("学校", "学校へ"))
        altered = replace(base, tile_bank=tuple(bank), selected_tiles=tuple(selected), reconstruction=reconstruction)
        result = self.adapter.submit(altered)
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("CHALLENGE_DISPLAY_TEXT_MISMATCH", result.snapshot.construction.issue_codes)
        self.assertEqual(self.provider.calls, [])
        self.assertTrue(all(x.status is DecisionStatus.NOT_EVALUATED
                            for x in result.runtime_execution.evaluation.decision.dimensions.values()))

    def test_guided_display_mismatch_is_invalid_structure(self):
        base = make_capture(self.scenario, "guided")
        bank = list(base.tile_bank)
        selected = list(base.selected_tiles)
        target = next(x for x in bank if x.kind == "guided" and x.token_id == "school")
        bad = replace(target, display_text="学校へ")
        bank[bank.index(target)] = bad
        selected_target = next(x for x in selected if x.tile_id == target.tile_id)
        selected[selected.index(selected_target)] = replace(selected_target, display_text="学校へ")
        reconstruction = replace(base.reconstruction, surface_text=base.reconstruction.surface_text.replace("学校に", "学校へ"))
        result = self.adapter.submit(replace(base, tile_bank=tuple(bank), selected_tiles=tuple(selected), reconstruction=reconstruction))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("GUIDED_DISPLAY_TEXT_MISMATCH", result.snapshot.construction.issue_codes)

    def test_two_guided_variants_for_one_token_are_ambiguous(self):
        base = make_capture(self.scenario, "guided")
        school_tiles = [x for x in base.tile_bank if x.kind == "guided" and x.token_id == "school"]
        self.assertGreaterEqual(len(school_tiles), 2)
        session_selected = list(base.selected_tiles)
        first = next(x for x in session_selected if x.token_id == "school")
        second_tile = next(x for x in school_tiles if x.tile_id != first.tile_id)
        second = SelectedTileInput(
            second_tile.tile_id, second_tile.display_text, second_tile.kind,
            second_tile.token_id, second_tile.slot_ids,
            tuple(x.slot_id for x in second_tile.particle_choices), second_tile.particle_choices,
        )
        selected = tuple(session_selected + [second])
        reconstruction = replace(
            base.reconstruction,
            selected_tile_ids=base.reconstruction.selected_tile_ids + (second.tile_id,),
            token_sequence=base.reconstruction.token_sequence + ("school",),
            surface_text=base.reconstruction.surface_text + second_tile.display_text,
        )
        result = self.adapter.submit(replace(base, selected_tiles=selected, reconstruction=reconstruction))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS", result.snapshot.construction.issue_codes)

    def test_missing_selected_tile_in_bank_is_operational_input_error(self):
        base = make_capture(self.scenario, "challenge")
        selected_id = base.selected_tiles[0].tile_id
        reduced = tuple(x for x in base.tile_bank if x.tile_id != selected_id)
        with self.assertRaisesRegex(AdapterInputError, "ADAPTER_INPUT_INVALID"):
            self.adapter.submit(replace(base, tile_bank=reduced))

    def test_scenario_identity_mismatch_is_operational_input_error(self):
        base = make_capture(self.scenario, "challenge")
        with self.assertRaisesRegex(AdapterInputError, "identity mismatch"):
            self.adapter.submit(replace(base, session_scenario_id="another-scenario"))

    def test_malformed_captured_scenario_is_operational_input_error(self):
        base = make_capture(self.scenario, "challenge")
        with self.assertRaisesRegex(AdapterInputError, "ADAPTER_INPUT_INVALID"):
            self.adapter.submit(replace(base, scenario_json="{"))

    def test_duplicate_selected_tile_id_is_operational_input_error(self):
        base = make_capture(self.scenario, "challenge")
        duplicated = base.selected_tiles + (base.selected_tiles[0],)
        with self.assertRaisesRegex(AdapterInputError, "duplicate selected tile IDs"):
            self.adapter.submit(replace(base, selected_tiles=duplicated))

    def test_empty_submission_is_empty_not_evaluated(self):
        base = make_capture(self.scenario, "challenge")
        empty = replace(
            base, selected_tiles=(),
            reconstruction=replace(base.reconstruction, selected_tile_ids=(), surface_text="",
                                   token_sequence=(), particle_assignments=(),
                                   applied_punctuation_rule_ids=()),
        )
        result = self.adapter.submit(empty)
        self.assertEqual(result.snapshot.construction.state, ConstructionState.EMPTY)
        self.assertEqual(result.runtime_execution.evidence_path, RuntimeEvidencePath.NOT_EVALUABLE)
        self.assertEqual(self.provider.calls, [])

    def test_valid_incomplete_submission_is_partial(self):
        capture = make_capture(self.scenario, "challenge", complete=False)
        result = self.adapter.submit(capture)
        self.assertEqual(result.snapshot.construction.state, ConstructionState.PARTIAL)
        self.assertEqual(result.snapshot.construction.structural_outcome, StructuralOutcome.NOT_EVALUATED)
        self.assertEqual(self.provider.calls, [])

    def test_structural_defect_takes_precedence_over_incomplete(self):
        base = make_capture(self.scenario, "challenge", complete=False)
        selected = list(base.selected_tiles)
        lexical = next(x for x in selected if x.kind == "vocabulary")
        selected[selected.index(lexical)] = replace(lexical, display_text="ผิด")
        bank = list(base.tile_bank)
        bank_tile = next(x for x in bank if x.tile_id == lexical.tile_id)
        bank[bank.index(bank_tile)] = replace(bank_tile, display_text="ผิด")
        reconstruction = replace(base.reconstruction, surface_text=base.reconstruction.surface_text.replace(
            lexical.display_text, "ผิด"
        ))
        result = self.adapter.submit(replace(
            base, selected_tiles=tuple(selected), tile_bank=tuple(bank), reconstruction=reconstruction
        ))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("CHALLENGE_DISPLAY_TEXT_MISMATCH", result.snapshot.construction.issue_codes)

    def test_missing_scope_registry_keeps_structure_valid_and_returns_four_unverified(self):
        result = self.adapter.submit(make_capture(self.scenario, "challenge"))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.COMPLETE)
        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertEqual(result.snapshot.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.snapshot.context_id)
        self.assertIsNone(result.snapshot.intent_id)
        for item in result.runtime_execution.evaluation.decision.dimensions.values():
            self.assertEqual(item.status, DecisionStatus.UNVERIFIED)
            self.assertEqual(item.reason_code.value, "CONTEXT_SCOPE_INCOMPLETE")
        self.assertEqual(self.provider.calls, [])

    def test_complete_valid_with_incomplete_context_and_intent_is_four_unverified(self):
        registry = ScopeRegistryRecord(
            registry_schema_version="registry-v1",
            record_id="scope-incomplete-both",
            scenario_id=self.scenario.scenario_id,
            context_digest=scenario_digest(self.scenario.data["context"]),
            intent_digest=scenario_digest(self.scenario.data["communicative_intent"]),
            context_id=None,
            context_profile_version=None,
            context_completeness="INCOMPLETE",
            intent_id=None,
            intent_profile_version=None,
            intent_completeness="INCOMPLETE",
            provenance="explicit incomplete test fixture",
        )
        result = self.adapter.submit(
            make_capture(self.scenario, "challenge"), scope_registry=registry
        )
        self.assertEqual(result.snapshot.construction.state, ConstructionState.COMPLETE)
        self.assertEqual(result.snapshot.construction.structural_outcome, StructuralOutcome.VALID)
        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.INCOMPLETE)
        self.assertEqual(result.snapshot.intent_completeness, ProfileCompleteness.INCOMPLETE)
        dimensions = result.runtime_execution.evaluation.decision.dimensions
        self.assertEqual(set(dimensions), {"grammar", "naturalness", "context", "meaning"})
        for decision in dimensions.values():
            self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
            self.assertEqual(decision.reason_code.value, "CONTEXT_SCOPE_INCOMPLETE")
        self.assertEqual(self.provider.calls, [])

    def test_stale_context_digest_rejects_only_context_binding(self):
        registry = make_registry(self.scenario, context_digest="stale-digest")
        result = self.adapter.submit(make_capture(self.scenario), scope_registry=registry)
        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.snapshot.context_id)
        self.assertEqual(result.snapshot.intent_completeness, ProfileCompleteness.COMPLETE)
        self.assertEqual(result.snapshot.intent_id, "intent-test-1")
        self.assertEqual(result.runtime_execution.evaluation.decision.dimensions["context"].reason_code.value,
                         "CONTEXT_SCOPE_INCOMPLETE")

    def test_duplicate_guided_token_occurrence_keeps_each_raw_tile_host_identity(self):
        capture = make_capture(self.scenario, "guided")
        guided = next(x for x in capture.tile_bank if x.kind == "guided" and x.token_id == "school"
                      and x.particle_choices)
        duplicate = replace(guided, tile_id=guided.tile_id + "::duplicate-occurrence")
        duplicate_selected = SelectedTileInput(
            duplicate.tile_id, duplicate.display_text, duplicate.kind, duplicate.token_id,
            duplicate.slot_ids, tuple(choice.slot_id for choice in duplicate.particle_choices),
            duplicate.particle_choices,
        )
        duplicate_assignments = tuple(
            (duplicate.tile_id, duplicate.token_id, choice.slot_id, choice.particle)
            for choice in duplicate.particle_choices
        )
        reconstruction = replace(
            capture.reconstruction,
            selected_tile_ids=capture.reconstruction.selected_tile_ids + (duplicate.tile_id,),
            surface_text=capture.reconstruction.surface_text + duplicate.display_text,
            token_sequence=capture.reconstruction.token_sequence + (duplicate.token_id,),
            particle_assignments=capture.reconstruction.particle_assignments + duplicate_assignments,
        )
        ambiguous = replace(
            capture,
            tile_bank=capture.tile_bank + (duplicate,),
            selected_tiles=capture.selected_tiles + (duplicate_selected,),
            reconstruction=reconstruction,
        )

        result = self.adapter.submit(ambiguous)

        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS", result.snapshot.construction.issue_codes)
        facts = [
            (fact["tile_id"], choice)
            for fact in result.trace.to_dict()["raw_selected_assignments"]
            if fact["token_id"] == "school"
            for choice in fact["particle_choices"]
        ]
        self.assertEqual(len(facts), 2)
        self.assertTrue(all(choice["host_occurrence_id"] for _, choice in facts), facts)
        self.assertNotEqual(facts[0][1]["host_occurrence_id"], facts[1][1]["host_occurrence_id"])
        self.assertEqual(
            sorted(choice["disposition"] for _, choice in facts),
            ["NOT_EMITTED_BY_STRUCTURAL_MAPPING", "REJECTED_DUPLICATE_SLOT_ASSIGNMENT"],
        )

    def test_stale_intent_digest_rejects_only_intent_binding(self):
        registry = replace(make_registry(self.scenario), intent_digest="stale-intent-digest")
        result = self.adapter.submit(make_capture(self.scenario), scope_registry=registry)

        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.COMPLETE)
        self.assertEqual(result.snapshot.context_id, "context-test-1")
        self.assertEqual(result.snapshot.intent_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertIsNone(result.snapshot.intent_id)

    def test_registry_schema_version_changes_qualified_versions_and_snapshot_digest(self):
        capture = make_capture(self.scenario)
        first = self.adapter.submit(capture, scope_registry=make_registry(self.scenario, registry_version="registry-v1"))
        second = self.adapter.submit(capture, scope_registry=make_registry(self.scenario, registry_version="registry-v2"))
        self.assertNotEqual(first.snapshot.context_profile_version, second.snapshot.context_profile_version)
        self.assertNotEqual(first.snapshot.intent_profile_version, second.snapshot.intent_profile_version)
        self.assertNotEqual(first.snapshot.digest, second.snapshot.digest)
        self.assertEqual(first.trace.raw_context_profile_version, "context-profile-v1")
        self.assertEqual(second.trace.raw_registry_schema_version, "registry-v2")
        self.assertEqual(first.runtime_execution.snapshot_digest, first.snapshot.digest)

    def test_identical_registry_inputs_are_deterministic(self):
        capture = make_capture(self.scenario)
        registry = make_registry(self.scenario)
        first = self.adapter.submit(capture, scope_registry=registry)
        second = self.adapter.submit(capture, scope_registry=registry)
        self.assertEqual(first.snapshot.digest, second.snapshot.digest)
        self.assertEqual(first.trace.to_dict(), second.trace.to_dict())
        self.assertEqual(first.serialized_result, second.serialized_result)
        self.assertEqual(first.digest, second.digest)

    def test_attached_and_separate_modes_have_equal_logical_signature(self):
        challenge = self.adapter.submit(make_capture(self.scenario, "challenge"))
        guided = self.adapter.submit(make_capture(self.scenario, "guided"))
        assert_mode_equivalent(
            challenge.snapshot, guided.snapshot, punctuation_sensitive=True
        )

    def test_result_serialization_preserves_snapshot_and_runtime_provenance(self):
        result = self.adapter.submit(
            make_capture(self.scenario),
            scope_registry=make_registry(self.scenario),
        )
        payload = json.loads(result.serialized_result)
        self.assertEqual(payload["snapshot_digest"], result.snapshot.digest)
        self.assertEqual(payload["snapshot"]["construction"]["structural_outcome"], "VALID")
        self.assertEqual(payload["runtime_execution"]["evaluation"]["decision"]["snapshot_digest"], result.snapshot.digest)
        self.assertEqual(payload["runtime_execution"]["runtime_contract_version"], result.runtime_execution.runtime_contract_version)
        self.assertEqual(payload["adapter_trace"]["scenario_digest"], scenario_digest(self.scenario.data))
        self.assertEqual(payload["adapter_trace"]["raw_registry_schema_version"], "registry-v1")
        self.assertEqual(payload["adapter_trace"]["raw_context_profile_version"], "context-profile-v1")
        self.assertEqual(payload["snapshot"]["particle_assignments"], result.snapshot.to_dict()["particle_assignments"])

    def test_runtime_failure_is_operational_and_never_falls_back_to_c1(self):
        from unittest.mock import patch
        base = make_capture(self.scenario, "challenge")
        with patch.object(self.adapter.runtime, "evaluate", side_effect=RuntimeOrchestrationError("provider failed")):
            with self.assertRaisesRegex(AdapterRuntimeError, "no C1 fallback"):
                self.adapter.submit(base)

    def test_serializer_failure_is_operational_not_unverified(self):
        from unittest.mock import patch
        base = make_capture(self.scenario, "challenge")
        with patch.object(self.adapter.runtime, "serialize", side_effect=ValueError("serialize failed")):
            with self.assertRaisesRegex(AdapterRuntimeError, "serialization failed"):
                self.adapter.submit(base)


    def test_one_submit_calls_runtime_once_and_two_submits_are_independent(self):
        from unittest.mock import patch
        capture = make_capture(self.scenario, "challenge")
        original = self.adapter.runtime.evaluate
        with patch.object(self.adapter.runtime, "evaluate", wraps=original) as spy:
            first = self.adapter.submit(capture)
            self.assertEqual(spy.call_count, 1)
            second = self.adapter.submit(capture)
            self.assertEqual(spy.call_count, 2)
        self.assertEqual(first.snapshot.digest, second.snapshot.digest)
        self.assertEqual(self.provider.calls, [])

    def test_challenge_multi_slot_particle_tile_records_only_the_explicitly_selected_slot(self):
        raw = self.scenario.to_dict()
        raw["particle_slots"].append({
            "slot_id": "optional_destination_alias", "token_id": "school",
            "allowed_particles": ["に"], "required": False,
        })
        raw["challenge_blueprint"]["particle_slot_ids"].append("optional_destination_alias")
        raw["guided_blueprint"]["particle_slot_ids"].append("optional_destination_alias")
        scenario = GameScenario.from_dict(raw)
        capture = make_capture(scenario, "challenge")
        particle_tile = next(
            x for x in capture.selected_tiles if x.kind == "particle" and x.token_id == "school"
        )
        bank_tile = next(x for x in capture.tile_bank if x.tile_id == particle_tile.tile_id)
        self.assertEqual(bank_tile.slot_ids, ("destination_particle", "optional_destination_alias"))
        self.assertEqual(particle_tile.assigned_slot_ids, ("destination_particle",))
        result = self.adapter.submit(capture)
        self.assertEqual(
            [x.slot_id for x in result.snapshot.particle_assignments],
            ["destination_particle"],
        )

    def test_identical_surface_text_with_distinct_token_ids_remains_distinct_occurrences(self):
        raw = self.by_id["n5_with_a_friend"].to_dict()
        friend_text = next(x["text"] for x in raw["vocabulary"] if x["token_id"] == "friend")
        next(x for x in raw["vocabulary"] if x["token_id"] == "movie")["text"] = friend_text
        scenario = GameScenario.from_dict(raw)
        result = self.adapter.submit(make_capture(scenario, "challenge"))
        repeated = [x for x in result.snapshot.token_occurrences if x.text == friend_text]
        self.assertGreaterEqual(len(repeated), 2)
        self.assertNotEqual(repeated[0].occurrence_id, repeated[1].occurrence_id)
        self.assertNotEqual(repeated[0].sequence_index, repeated[1].sequence_index)

    def test_duplicate_particle_slot_is_invalid_but_snapshot_contract_remains_valid(self):
        base = make_capture(self.scenario, "challenge")
        particle = next(x for x in base.tile_bank if x.kind == "particle" and x.token_id == "school" and
                        any(c.slot_id == "destination_particle" and c.particle == "へ" for c in x.particle_choices))
        choice = next(c for c in particle.particle_choices if c.slot_id == "destination_particle")
        selected = SelectedTileInput(
            particle.tile_id, particle.display_text, particle.kind, particle.token_id,
            particle.slot_ids, ("destination_particle",), (choice,),
        )
        updated = replace(
            base,
            selected_tiles=base.selected_tiles + (selected,),
            reconstruction=replace(
                base.reconstruction,
                selected_tile_ids=base.reconstruction.selected_tile_ids + (particle.tile_id,),
                particle_assignments=base.reconstruction.particle_assignments + (
                    (particle.tile_id, particle.token_id, choice.slot_id, choice.particle),
                ),
                surface_text=base.reconstruction.surface_text.replace("学校に", "学校にへ"),
            ),
        )
        result = self.adapter.submit(updated)
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("DUPLICATE_PARTICLE_SLOT_ASSIGNMENT", result.snapshot.construction.issue_codes)
        self.assertEqual(len(result.snapshot.particle_assignments), 1)

        # The normalized S5.0 diagnostic array may contain only one assignment,
        # but AdapterTrace must retain both original selections and identify the
        # exact occurrence rejected for the duplicate slot.
        raw_trace = result.trace.to_dict()
        raw_facts = raw_trace["raw_selected_assignments"]
        same_slot = [
            (fact, choice)
            for fact in raw_facts
            for choice in fact["particle_choices"]
            if choice["slot_id"] == "destination_particle"
        ]
        self.assertEqual(len(same_slot), 2)
        self.assertEqual(
            [choice["disposition"] for _, choice in same_slot],
            ["PRESENT_IN_DIAGNOSTIC_SNAPSHOT", "REJECTED_DUPLICATE_SLOT_ASSIGNMENT"],
        )
        self.assertTrue(all(choice["occurrence_id"] for _, choice in same_slot))
        self.assertTrue(all(choice["host_occurrence_id"] for _, choice in same_slot))
        self.assertEqual(
            raw_trace["raw_reconstruction_particle_assignments"],
            [list(item) for item in updated.reconstruction.particle_assignments],
        )
        duplicate_fact, duplicate_choice = same_slot[1]
        self.assertEqual(duplicate_fact["tile_id"], selected.tile_id)
        self.assertEqual(duplicate_fact["assigned_slot_ids"], ["destination_particle"])
        self.assertEqual(duplicate_choice["particle"], "へ")
        self.assertNotEqual(same_slot[0][1]["occurrence_id"], duplicate_choice["occurrence_id"])

    def test_incomplete_scope_registry_record_may_omit_profile_id_and_version(self):
        registry = ScopeRegistryRecord(
            "registry-v2", "scope-incomplete", self.scenario.scenario_id,
            scenario_digest(self.scenario.data["context"]),
            scenario_digest(self.scenario.data["communicative_intent"]),
            None, None, "INCOMPLETE", None, None, "NOT_DEFINED",
            "explicit incomplete synthetic registry fixture",
        )
        result = self.adapter.submit(make_capture(self.scenario), scope_registry=registry)
        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.INCOMPLETE)
        self.assertIsNone(result.snapshot.context_id)
        self.assertEqual(result.snapshot.intent_completeness, ProfileCompleteness.NOT_DEFINED)

    def test_unknown_blueprint_slot_is_structural_not_an_unhandled_exception(self):
        capture = make_capture(self.scenario, "challenge")
        raw = json.loads(capture.scenario_json)
        raw["challenge_blueprint"]["particle_slot_ids"].append("missing-slot")
        encoded = json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        result = self.adapter.submit(replace(capture, scenario_json=encoded))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("UNKNOWN_BLUEPRINT_PARTICLE_SLOT", result.snapshot.construction.issue_codes)

    def test_registry_scenario_mismatch_is_incomplete_and_preserves_registry_trace(self):
        registry = replace(make_registry(self.scenario), scenario_id="another-scenario")
        result = self.adapter.submit(make_capture(self.scenario), scope_registry=registry)
        self.assertEqual(result.snapshot.context_completeness, ProfileCompleteness.NOT_DEFINED)
        self.assertEqual(result.trace.registry_record_id, "scope-record-1")
        self.assertEqual(result.trace.raw_registry_schema_version, "registry-v1")


    def test_result_binding_is_current_only_for_the_exact_snapshot(self):
        result = self.adapter.submit(make_capture(self.scenario, "challenge"))
        self.assertTrue(result.is_current_for(result.snapshot))
        edited_snapshot = replace(result.snapshot, surface_text=result.snapshot.surface_text + "編集")
        self.assertFalse(result.is_current_for(edited_snapshot))
        self.assertFalse(result.is_current_for(None))

    def test_partial_submission_never_calls_provider_or_matcher(self):
        class CountingMatcher(ExactStructuralMatcher):
            def __init__(self):
                super().__init__()
                self.calls = 0

            def match(self, snapshot, bundle):
                self.calls += 1
                return super().match(snapshot, bundle)

        provider = CountingProvider()
        matcher = CountingMatcher()
        runtime = RuntimeOrchestrator(provider, matcher=matcher)
        adapter = GameToSnapshotAdapter(runtime)
        result = adapter.submit(make_capture(self.scenario, "challenge", complete=False))
        self.assertEqual(result.snapshot.construction.state, ConstructionState.PARTIAL)
        self.assertEqual(provider.calls, [])
        self.assertEqual(matcher.calls, 0)

    def test_structural_validator_failure_is_operational_and_does_not_call_runtime(self):
        from unittest.mock import patch
        provider = CountingProvider()
        adapter = GameToSnapshotAdapter(RuntimeOrchestrator(provider))
        with patch.object(GameToSnapshotAdapter, "_map_structure", side_effect=RuntimeError("validator unavailable")):
            with self.assertRaisesRegex(AdapterInputError, "SNAPSHOT_MAPPING_INVALID"):
                adapter.submit(make_capture(self.scenario, "challenge"))
        self.assertEqual(provider.calls, [])

    def test_canonical_digest_ignores_object_key_order_but_preserves_unicode_codepoints(self):
        self.assertEqual(scenario_digest({"a": 1, "b": 2}), scenario_digest({"b": 2, "a": 1}))
        self.assertNotEqual(scenario_digest({"text": "が"}), scenario_digest({"text": "か\u3099"}))

    def test_capture_deep_copies_nested_scenario_before_source_mutation(self):
        raw = self.scenario.to_dict()
        capture = make_capture(raw, "challenge")
        before = capture.scenario_json
        raw["context"]["participants"].append("MUTATED")
        self.assertEqual(capture.scenario_json, before)
        self.assertNotIn("MUTATED", capture.scenario_json)

    def test_occurrence_ids_are_deterministic_and_tile_instance_based(self):
        capture = make_capture(self.scenario, "challenge")
        first = self.adapter.submit(capture)
        second = self.adapter.submit(capture)
        ids1 = tuple(x.occurrence_id for x in first.snapshot.token_occurrences)
        ids2 = tuple(x.occurrence_id for x in second.snapshot.token_occurrences)
        self.assertEqual(ids1, ids2)
        self.assertTrue(all("game-tile-occurrence-v1" in value for value in ids1))


    def test_duplicate_token_occurrence_is_invalid_and_raw_trace_does_not_guess_host(self):
        capture = make_capture(self.scenario, "challenge")
        lexical = next(x for x in capture.tile_bank if x.kind == "vocabulary" and x.token_id == "school")
        duplicate = replace(lexical, tile_id=lexical.tile_id + "::duplicate-occurrence")
        selected_duplicate = SelectedTileInput(
            duplicate.tile_id, duplicate.display_text, duplicate.kind, duplicate.token_id,
            duplicate.slot_ids, (), duplicate.particle_choices,
        )
        reconstruction = replace(
            capture.reconstruction,
            selected_tile_ids=capture.reconstruction.selected_tile_ids + (duplicate.tile_id,),
            surface_text=capture.reconstruction.surface_text + duplicate.display_text,
            token_sequence=capture.reconstruction.token_sequence + (duplicate.token_id,),
        )
        ambiguous = replace(
            capture,
            tile_bank=capture.tile_bank + (duplicate,),
            selected_tiles=capture.selected_tiles + (selected_duplicate,),
            reconstruction=reconstruction,
        )

        result = self.adapter.submit(ambiguous)

        self.assertEqual(result.snapshot.construction.state, ConstructionState.INVALID_STRUCTURE)
        self.assertIn("DUPLICATE_TOKEN_OCCURRENCE", result.snapshot.construction.issue_codes)
        self.assertFalse(
            any(item.slot_id == "destination_particle" for item in result.snapshot.particle_assignments),
            "an invalid repeated-token snapshot must not retain a guessed particle host",
        )
        school_particle_facts = [
            choice
            for fact in result.trace.to_dict()["raw_selected_assignments"]
            if fact["token_id"] == "school"
            for choice in fact["particle_choices"]
        ]
        self.assertTrue(school_particle_facts)
        self.assertTrue(all(choice["host_occurrence_id"] is None for choice in school_particle_facts),
                        school_particle_facts)
        self.assertTrue(all(choice["disposition"] == "NOT_EMITTED_BY_STRUCTURAL_MAPPING"
                            for choice in school_particle_facts), school_particle_facts)


if __name__ == "__main__":
    unittest.main()
