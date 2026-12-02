from __future__ import annotations
import unittest
from fixtures import sample_inventory
from research.ecp_mc.composition_operations import create_workspace, place_instance, switch_mode, place_punctuation, move_punctuation
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance

class UtteranceReconstructorTests(unittest.TestCase):
    def _filled(self, mode):
        ws=create_workspace(sample_inventory(), mode)
        ids=[t.character_instance_id for t in ws.tokens]
        for item in ids:
            index=len(ws.sentence_order) if mode=="SENTENCE_FIRST" else len(ws.word_order)
            ws=place_instance(ws, item, index, ws.revision)
        for punctuation in ws.punctuation:
            ws=place_punctuation(ws, punctuation.punctuation_instance_id, len(ids), ws.revision)
        return ws

    def test_reconstructs_japanese_and_punctuation_without_identity_loss(self):
        ws=self._filled("SENTENCE_FIRST")
        result=reconstruct_utterance(ws)
        self.assertEqual(result.assembled_utterance, "ああか\u3099。")
        self.assertEqual(len(result.ordered_character_instance_ids), 3)
        self.assertEqual(len(result.punctuation_instances), 1)

    def test_word_first_and_sentence_first_normalized_outputs_are_equivalent(self):
        sentence=self._filled("SENTENCE_FIRST")
        word=switch_mode(sentence, "WORD_FIRST", sentence.revision)
        left=reconstruct_utterance(sentence).to_dict()
        right=reconstruct_utterance(word).to_dict()
        for key in ("ordered_character_instance_ids","ordered_graphemes","punctuation_instances","assembled_utterance"):
            self.assertEqual(left[key], right[key])

    def test_shared_output_retains_turn_speaker_pattern_and_provenance_contract(self):
        ws=self._filled("SENTENCE_FIRST")
        result=reconstruct_utterance(ws).to_dict()
        self.assertEqual(result["dialogue_id"], "dialogue-01")
        self.assertEqual(result["turn_id"], "turn-01")
        self.assertEqual(result["speaker_id"], "learner")
        self.assertEqual(result["construction_history_ref"], ws.workspace_id)
        self.assertEqual(len(result["source_provenance"]), 3)
        self.assertEqual(result["patterns"][0]["evaluation_status"], {
            "Grammar":"Unverified","Naturalness":"Unverified",
            "Context":"Unverified","Meaning":"Unverified"
        })

    def test_punctuation_identity_and_position_survive_mode_round_trip(self):
        sentence=self._filled("SENTENCE_FIRST")
        original=reconstruct_utterance(sentence).to_dict()
        word=switch_mode(sentence, "WORD_FIRST", sentence.revision)
        returned=switch_mode(word, "SENTENCE_FIRST", word.revision)
        round_trip=reconstruct_utterance(returned).to_dict()
        for key in ("ordered_character_instance_ids","punctuation_instances","assembled_utterance"):
            self.assertEqual(round_trip[key], original[key])

    def test_punctuation_identity_and_position_are_preserved(self):
        ws=self._filled("SENTENCE_FIRST")
        item=ws.punctuation[0]
        ws=move_punctuation(ws, item.punctuation_instance_id, 1, ws.revision)
        result=reconstruct_utterance(ws)
        self.assertEqual(result.assembled_utterance, "あ。あか\u3099")
        self.assertEqual(result.punctuation_instances[0]["punctuation_instance_id"], item.punctuation_instance_id)

if __name__ == "__main__":
    unittest.main()
