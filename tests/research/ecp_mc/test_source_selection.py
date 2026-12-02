"""Fail-closed tests for the immutable Project-Owner-approved 3E source fixture."""

import json
import unittest
from pathlib import Path

from research.ecp_mc.article.source_selection import (
    SOURCE_FIXTURE_GIT_BLOB_SHA,
    SourceSelectionError,
    _build_selection,
    load_source_selection,
)


class SourceSelectionTests(unittest.TestCase):
    def test_selects_only_explicit_dialogues_and_pins_revisions(self):
        selection = load_source_selection(("MC-D01", "MC-D03"))
        self.assertEqual(selection.dialogue_ids, ("MC-D01", "MC-D03"))
        self.assertEqual(selection.fixture_git_blob_sha, SOURCE_FIXTURE_GIT_BLOB_SHA)
        self.assertEqual(selection.source_revision, f"git-blob:{SOURCE_FIXTURE_GIT_BLOB_SHA}")
        self.assertEqual(selection.fixture_origin, "AI_GENERATED")
        self.assertEqual(selection.fixture_creator_agent, "ChatGPT")
        self.assertEqual(selection.original_references_status, "UNAVAILABLE_UNVERIFIED")
        self.assertEqual(selection.eligibility_status, "ACCEPTED_BY_PROJECT_OWNER")
        self.assertEqual(selection.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertEqual(selection.human_review_status, "NOT_PERFORMED")
        self.assertEqual(dict(selection.linguistic_dimensions), {
            "Grammar": "Unverified", "Naturalness": "Unverified",
            "Context": "Unverified", "Meaning": "Unverified",
        })
        self.assertIn("MC-D01-S03", [row[1] for row in selection.context_snapshot_refs])
        self.assertIn("meeting-time-1__D01-T03__COMMUNICATED_TO__B",
                      [row[1] for row in selection.participant_knowledge_refs])

    def test_preserves_turn_origin_as_unverified_not_fixture_creator(self):
        selection = load_source_selection(("MC-D01",))
        self.assertEqual(selection.source_attributions[0].reported_origin,
                         "human-authored draft for ECP-MC pilot")
        self.assertEqual(selection.source_attributions[0].verification_status, "UNVERIFIED")
        self.assertEqual(selection.fixture_creator_agent, "ChatGPT")

    def test_requires_explicit_dialogue_scope(self):
        with self.assertRaises(SourceSelectionError):
            load_source_selection(())
        with self.assertRaises(SourceSelectionError):
            load_source_selection(None)

    def test_rejects_unknown_and_duplicate_dialogues(self):
        with self.assertRaises(SourceSelectionError):
            load_source_selection(("MC-D99",))
        with self.assertRaises(SourceSelectionError):
            load_source_selection(("MC-D01", "MC-D01"))

    def test_rejects_unapproved_path(self):
        with self.assertRaises(SourceSelectionError):
            load_source_selection(("MC-D01",), "docs/research/fixtures/other.json")

    def test_rejects_changed_fixture_revision(self):
        path = Path("docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
        fixture = json.loads(path.read_text(encoding="utf-8"))
        with self.assertRaises(SourceSelectionError):
            _build_selection(fixture, ("MC-D01",), "0" * 40)

    def test_rejects_scope_or_origin_metadata_inconsistency(self):
        path = Path("docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
        fixture = json.loads(path.read_text(encoding="utf-8"))
        fixture["usage_scope"] = "external publication"
        with self.assertRaises(SourceSelectionError):
            _build_selection(fixture, ("MC-D01",), SOURCE_FIXTURE_GIT_BLOB_SHA)
        fixture = json.loads(path.read_text(encoding="utf-8"))
        fixture["release_status"] = "APPROVED"
        with self.assertRaises(SourceSelectionError):
            _build_selection(fixture, ("MC-D01",), SOURCE_FIXTURE_GIT_BLOB_SHA)

    def test_rejects_missing_context_lineage(self):
        path = Path("docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
        fixture = json.loads(path.read_text(encoding="utf-8"))
        fixture["dialogues"][0]["turns"][0]["context_before_snapshot_id"] = "missing"
        with self.assertRaises(SourceSelectionError):
            _build_selection(fixture, ("MC-D01",), SOURCE_FIXTURE_GIT_BLOB_SHA)

    def test_rejects_unreconstructable_source_segment(self):
        path = Path("docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
        fixture = json.loads(path.read_text(encoding="utf-8"))
        fixture["dialogues"][0]["turns"][0]["candidate_patterns"][0]["utterance_segments"][0]["text"] = "改変"
        with self.assertRaises(SourceSelectionError):
            _build_selection(fixture, ("MC-D01",), SOURCE_FIXTURE_GIT_BLOB_SHA)


if __name__ == "__main__":
    unittest.main()
