# E2 Method Feature Matrix

| Dimension | Feature flag | Additional required components |
|---|---|---|
| Grammar | `requires_morphosyntax` | `morphosyntactic_analysis` |
| Grammar | `requires_syntax` | `syntactic_representation` |
| Naturalness | `requires_prosody` | `audio_signal` for prosody; `visual_signal` for visual behavior |
| Naturalness | `requires_visual_behavior` | `audio_signal` for prosody; `visual_signal` for visual behavior |
| Context | `requires_prosody` | `audio_signal` |
| Context | `requires_visual_behavior` | `visual_signal` |
| Context | `requires_cross_conversation_speaker_history` | `cross_conversation_history` |
| Meaning | `speaker_intent` | `dialogue_context`, `speaker_identity`, `listener_identity`, `participant_roles`, `situation_or_topic`, `pragmatic_evidence` |
| Meaning | `deictic_or_anaphoric` | `dialogue_context`, `discourse_referent` |
| Meaning | `ellipsis` | `dialogue_context` |
| Meaning | `requires_prosody` | `audio_signal` |
| Meaning | `requires_visual_behavior` | `visual_signal` |

A feature flag is part of the named requirement profile. The eligibility guard re-derives the required component set from that profile and rejects a record whose available component list does not satisfy it.
