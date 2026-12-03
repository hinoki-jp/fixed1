# E2 Method Feature Matrix

| Dimension | Feature flag | Additional required components |
|---|---|---|
| Grammar | `requires_tokenization` | `tokenization` |\n| Grammar | `requires_morphosyntax` | `morphosyntactic_analysis` |
| Grammar | `requires_syntax` | `syntactic_representation` |
| Naturalness | `requires_prosody` | `audio_signal` |
| Naturalness | `requires_visual_behavior` | `visual_signal` |
| Context | `requires_prosody` | `audio_signal` |
| Context | `requires_visual_behavior` | `visual_signal` |
| Context | `requires_relationship_metadata` | `participant_relationship` |\n| Context | `requires_cross_conversation_speaker_history` | `cross_conversation_history` |
| Meaning | `speaker_intent` | `dialogue_context`, `speaker_identity`, `listener_identity`, `participant_roles`, `participant_relationship`, `situation_or_topic`, `pragmatic_evidence` |
| Meaning | `deictic_or_anaphoric` | `dialogue_context`, `discourse_referent` |
| Meaning | `ellipsis` | `dialogue_context` |
| Meaning | `requires_prosody` | `audio_signal` |
| Meaning | `requires_visual_behavior` | `visual_signal` |\n| Meaning | `requires_relationship_metadata` | `participant_relationship` |

A feature flag is part of the named requirement profile. The eligibility guard re-derives the required component set from that profile and rejects a record whose available component list does not satisfy it.
