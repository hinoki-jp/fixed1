from __future__ import annotations

import json
from pathlib import Path
import unittest

from src.game.character_construction import (
    CharacterConstructionDraftEditor,
    CharacterConstructionProfileRepository,
    CharacterScenarioScopeResolver,
    CharacterSubmissionCaptureAdapter,
    CharacterSubmissionPipeline,
    ScenarioScopeRegistryRepository,
)
from src.game.character_tokens import (
    CharacterCompositionEngine,
    CompositionMode,
    ScenarioCharacterInventoryFactory,
)


class CharacterSubmissionScenarioIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"
        root = json.loads(path.read_text(encoding="utf-8"))
        cls.scenario = next(
            item for item in root["scenarios"]
            if item["identity"]["scenario_id"] == "n5_going_somewhere"
        )

    def build_submission(self, particle_surface="に"):
        scenario = self.scenario
        scenario_id = scenario["identity"]["scenario_id"]
        inventory, definitions, sources = ScenarioCharacterInventoryFactory().build(scenario)
        engine = CharacterCompositionEngine()
        composition = engine.start(
            "scenario-integration-composition",
            CompositionMode.WORD_FIRST,
            scenario_id=scenario_id,
        )

        def instances_for(prefix):
            return tuple(
                item for item in inventory.instances
                if item.source_record_id.startswith(prefix)
            )

        selected_groups = {}
        prefixes = {
            "time": f"source:{scenario_id}:vocabulary:tomorrow:",
            "school": f"source:{scenario_id}:vocabulary:school:",
            "verb": f"source:{scenario_id}:vocabulary:go:",
            "period": f"source:{scenario_id}:punctuation:n5_going_somewhere_period_2:",
        }
        for name, prefix in prefixes.items():
            selected_groups[name] = []
            for instance in instances_for(prefix):
                definition = definitions[instance.character_definition_id]
                source = sources[instance.source_record_id]
                composition, inventory = engine.select_instance(
                    composition,
                    inventory,
                    instance.character_instance_id,
                    definition,
                    source,
                    f"occ-{name}-{len(selected_groups[name])}",
                )
                selected_groups[name].append(f"occ-{name}-{len(selected_groups[name])}")

        if particle_surface is not None:
            choice_index = 0 if particle_surface == "に" else 1
            prefix = (
                f"source:{scenario_id}:particle-slot:destination_particle:"
                f"choice:{choice_index}:"
            )
            selected_groups["particle"] = []
            for instance in instances_for(prefix):
                definition = definitions[instance.character_definition_id]
                source = sources[instance.source_record_id]
                composition, inventory = engine.select_instance(
                    composition,
                    inventory,
                    instance.character_instance_id,
                    definition,
                    source,
                    f"occ-particle-{len(selected_groups['particle'])}",
                )
                selected_groups["particle"].append(
                    f"occ-particle-{len(selected_groups['particle'])}"
                )

        output = engine.to_output(composition)
        editor = CharacterConstructionDraftEditor()
        draft = editor.create(output)
        draft = editor.add_lexical(draft, output, "lex-time", tuple(selected_groups["time"]))
        draft = editor.add_lexical(draft, output, "lex-school", tuple(selected_groups["school"]))
        if particle_surface is not None:
            draft = editor.add_particle(
                draft, output, "particle-destination",
                tuple(selected_groups["particle"]),
                "destination_particle", "lex-school",
            )
        draft = editor.add_lexical(draft, output, "lex-verb", tuple(selected_groups["verb"]))
        order = ["lex-time", "lex-school"]
        if particle_surface is not None:
            order.append("particle-destination")
        order.extend(("lex-verb", *selected_groups["period"]))
        draft = editor.set_construction_order(draft, output, tuple(order))

        profile = CharacterConstructionProfileRepository().get(
            scenario_id, "scenario-v1-particle-slots-v1"
        )
        scope = CharacterScenarioScopeResolver().resolve(
            scenario_id,
            scenario.get("context", {}),
            scenario.get("communicative_intent", {}),
            ScenarioScopeRegistryRepository().get(scenario_id),
        )
        capture = CharacterSubmissionCaptureAdapter().capture(
            output, draft, profile, definitions, sources, scope
        )
        return CharacterSubmissionPipeline().execute(capture)

    def test_real_n5_scenario_builds_complete_s5_snapshot_with_ni(self):
        result = self.build_submission("に")
        self.assertEqual(result.construction.status.value, "READY")
        self.assertEqual(result.snapshot.status.value, "READY")
        snapshot = result.snapshot.envelope.snapshot
        self.assertEqual(snapshot.surface_text, "明日学校に行きます。")
        self.assertEqual(snapshot.construction.state.value, "COMPLETE")
        self.assertEqual(snapshot.construction.structural_outcome.value, "VALID")
        self.assertEqual(snapshot.particle_assignments[0].particle, "に")
        self.assertEqual(snapshot.particle_assignments[0].host_occurrence_id, "lex-school")

    def test_real_n5_scenario_builds_complete_s5_snapshot_with_he(self):
        result = self.build_submission("へ")
        self.assertEqual(result.snapshot.envelope.snapshot.surface_text, "明日学校へ行きます。")
        self.assertEqual(result.snapshot.envelope.snapshot.particle_assignments[0].particle, "へ")

    def test_missing_required_particle_slot_is_partial_not_evaluated(self):
        result = self.build_submission(None)
        self.assertEqual(result.construction.status.value, "READY")
        snapshot = result.snapshot.envelope.snapshot
        self.assertEqual(snapshot.construction.state.value, "PARTIAL")
        self.assertEqual(snapshot.construction.structural_outcome.value, "NOT_EVALUATED")
        self.assertEqual(snapshot.surface_text, "明日学校行きます。")


if __name__ == "__main__":
    unittest.main()
