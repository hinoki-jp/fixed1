"""Isolated Streamlit Character Composition / Construction Workspace Test Lab.

Run with: streamlit run character_workspace_test_app.py
This does not replace gameplay_test_app.py, change app.py, or invoke C1/S5.3.
"""
from __future__ import annotations

import json
from pathlib import Path
import streamlit as st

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

st.set_page_config(page_title="Character Workspace Test Lab", page_icon="🈁", layout="wide")

ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = ROOT / "data" / "game_scenarios" / "n5_scenarios.json"

@st.cache_data
def load_scenarios():
    root = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))
    if root.get("schema_version") != 1:
        raise ValueError("Only Scenario Schema v1 is supported.")
    return {item["identity"]["scenario_id"]: item for item in root["scenarios"]}

SCENARIOS = load_scenarios()
PROFILE_REPOSITORY = CharacterConstructionProfileRepository()
SCOPE_REPOSITORY = ScenarioScopeRegistryRepository()
INVENTORY_FACTORY = ScenarioCharacterInventoryFactory()
ENGINE = CharacterCompositionEngine()
DRAFT_EDITOR = CharacterConstructionDraftEditor()
SCOPE_RESOLVER = CharacterScenarioScopeResolver()
CAPTURE_ADAPTER = CharacterSubmissionCaptureAdapter()
PIPELINE = CharacterSubmissionPipeline()


def reset_workspace(scenario):
    scenario_id = scenario["identity"]["scenario_id"]
    inventory, definitions, sources = INVENTORY_FACTORY.build(scenario)
    composition = ENGINE.start(
        f"workspace:{scenario_id}", CompositionMode.WORD_FIRST, scenario_id=scenario_id
    )
    output = ENGINE.to_output(composition)
    profile = PROFILE_REPOSITORY.get(scenario_id, "scenario-v1-particle-slots-v1")
    if profile is None:
        raise ValueError(f"No exact Character Construction profile for {scenario_id}")
    scope = SCOPE_RESOLVER.resolve(
        scenario_id,
        scenario.get("context", {}),
        scenario.get("communicative_intent", {}),
        SCOPE_REPOSITORY.get(scenario_id),
    )
    st.session_state.character_workspace = {
        "scenario_id": scenario_id,
        "inventory": inventory,
        "definitions": definitions,
        "sources": sources,
        "composition": composition,
        "profile": profile,
        "scope": scope,
        "draft": DRAFT_EDITOR.create(output),
    }
    st.session_state.character_workspace_result = None


def current_output(workspace):
    return ENGINE.to_output(workspace["composition"])


def selected_range(output, start, length):
    return tuple(
        item.occurrence_id
        for item in output.ordered_occurrences[start:start + length]
    )


st.title("Character Composition / Construction Workspace")
st.caption("Isolated CT-1 to CT-4 developer test surface — not the production game UI")
st.info(
    "Inventory is seeded from Scenario-v1 vocabulary, particle choices, and punctuation for Workspace testing only. "
    "This is not the World Pickup Entity / movement system. Submit assembles S5.0 only; "
    "it does not call C1 or S5.3 Language Evaluation."
)

scenario_ids = tuple(SCENARIOS)
selected_scenario_id = st.selectbox(
    "Scenario",
    scenario_ids,
    format_func=lambda value: SCENARIOS[value]["identity"]["title"],
)
if (
    "character_workspace" not in st.session_state
    or st.session_state.character_workspace["scenario_id"] != selected_scenario_id
):
    reset_workspace(SCENARIOS[selected_scenario_id])

ws = st.session_state.character_workspace
scenario = SCENARIOS[selected_scenario_id]

selected_mode = st.radio(
    "Composition workflow",
    options=[CompositionMode.WORD_FIRST, CompositionMode.SENTENCE_FIRST],
    format_func=lambda mode: "Word-first" if mode is CompositionMode.WORD_FIRST else "Sentence-first",
    horizontal=True,
    key=f"composition_mode_{selected_scenario_id}",
)
if selected_mode is not ws["composition"].mode:
    ws["composition"] = ENGINE.set_mode(ws["composition"], selected_mode)
    ws["draft"] = DRAFT_EDITOR.rebind_revision(ws["draft"], current_output(ws))
    st.session_state.character_workspace_result = None
    st.rerun()

output = current_output(ws)
st.caption(
    "Word-first: use Text Spans as player-authored groupings. "
    if selected_mode is CompositionMode.WORD_FIRST
    else "Sentence-first: arrange characters directly; Text Spans remain optional."
)

with st.expander("Scenario context and dialogue", expanded=True):
    st.write(scenario.get("context", {}).get("description", ""))
    for line in scenario.get("dialogue", []):
        if line.get("speaker") != "You":
            st.markdown(f"**{line.get('speaker', 'Speaker')}:** {line.get('text', '')}")

left, right = st.columns([1, 1.25], gap="large")

with left:
    st.subheader("1. Character Inventory")
    st.caption("Each button is one Character Instance. Repeated visible characters remain separate.")
    available = ws["inventory"].available_instances
    if not available:
        st.success("No available Character Instances remain.")
    else:
        cols = st.columns(5)
        for index, instance in enumerate(available):
            definition = ws["definitions"][instance.character_definition_id]
            source = ws["sources"][instance.source_record_id]
            with cols[index % 5]:
                if st.button(
                    f"{definition.surface}  {source.source_type.value}",
                    key=f"pick_{instance.character_instance_id}",
                    use_container_width=True,
                ):
                    try:
                        ws["composition"], ws["inventory"] = ENGINE.select_instance(
                            ws["composition"], ws["inventory"],
                            instance.character_instance_id, definition, source,
                            f"occ:{instance.character_instance_id}",
                        )
                        ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
                        st.session_state.character_workspace_result = None
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    st.subheader("2. Composition")
    output = current_output(ws)
    if not output.ordered_occurrences:
        st.caption("Select Character Instances from Inventory to begin.")
    else:
        st.code(output.raw_text, language=None)
        for item in output.ordered_occurrences:
            st.write(
                f"{item.sequence_index + 1}. {item.surface} — {item.category.value} — {item.occurrence_id}"
            )
        if st.button("Clear Composition and return all characters to Inventory", key="clear_composition"):
            ws["composition"], ws["inventory"] = ENGINE.clear(
                ws["composition"], ws["inventory"]
            )
            ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
            st.session_state.character_workspace_result = None
            st.rerun()

        occurrence_ids = list(output.ordered_occurrence_ids)
        remove_id = st.selectbox(
            "Occurrence to remove", occurrence_ids,
            format_func=lambda value: next(
                f"{item.surface} — {value}" for item in output.ordered_occurrences
                if item.occurrence_id == value
            ),
            key=f"remove_{selected_scenario_id}",
        )
        if st.button("Remove selected character", key="remove_character"):
            try:
                ws["composition"], ws["inventory"] = ENGINE.remove_occurrence(
                    ws["composition"], ws["inventory"], remove_id
                )
                ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
                st.session_state.character_workspace_result = None
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

        move_id = st.selectbox(
            "Occurrence to reorder", occurrence_ids,
            format_func=lambda value: next(
                f"{item.surface} — position {item.sequence_index + 1}"
                for item in output.ordered_occurrences if item.occurrence_id == value
            ),
            key=f"reorder_{selected_scenario_id}",
        )
        order = list(output.ordered_occurrence_ids)
        pos = order.index(move_id)
        c1, c2 = st.columns(2)
        if c1.button("Move up", disabled=pos == 0, key="move_up"):
            order[pos - 1], order[pos] = order[pos], order[pos - 1]
            ws["composition"] = ENGINE.reorder_occurrences(ws["composition"], tuple(order))
            ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
            st.session_state.character_workspace_result = None
            st.rerun()
        if c2.button("Move down", disabled=pos == len(order) - 1, key="move_down"):
            order[pos + 1], order[pos] = order[pos], order[pos + 1]
            ws["composition"] = ENGINE.reorder_occurrences(ws["composition"], tuple(order))
            ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
            st.session_state.character_workspace_result = None
            st.rerun()

with right:
    st.subheader("3. Text Spans")
    st.caption("Word-first uses spans as a primary grouping aid; Sentence-first may use them optionally.")
    output = current_output(ws)
    if output.ordered_occurrences:
        start = st.selectbox(
            "Span start", range(len(output.ordered_occurrences)),
            format_func=lambda i: f"{i + 1}: {output.ordered_occurrences[i].surface}",
            key=f"span_start_{selected_scenario_id}",
        )
        max_len = len(output.ordered_occurrences) - start
        length = st.number_input(
            "Span length", min_value=1, max_value=max_len,
            value=min(2, max_len), step=1,
            key=f"span_length_{selected_scenario_id}",
        )
        span_id = st.text_input(
            "New Text Span ID", value=f"span-{len(output.text_spans) + 1}",
            key=f"span_id_{selected_scenario_id}_{len(output.text_spans)}",
        )
        if st.button("Create Text Span", key="create_span"):
            try:
                ws["composition"] = ENGINE.create_span(
                    ws["composition"], span_id, selected_range(output, start, int(length))
                )
                ws["draft"] = DRAFT_EDITOR.create(current_output(ws))
                st.session_state.character_workspace_result = None
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
        for span in output.text_spans:
            text = "".join(
                item.surface for item in output.ordered_occurrences
                if item.occurrence_id in span.occurrence_ids
            )
            st.write(f"{span.text_span_id} → {text} ({', '.join(span.occurrence_ids)})")

    st.divider()
    st.subheader("4. Explicit Construction Mapping")
    output = current_output(ws)
    if output.ordered_occurrences:
        start = st.selectbox(
            "Character range start", range(len(output.ordered_occurrences)),
            format_func=lambda i: f"{i + 1}: {output.ordered_occurrences[i].surface}",
            key=f"group_start_{selected_scenario_id}",
        )
        max_len = len(output.ordered_occurrences) - start
        length = st.number_input(
            "Character range length", min_value=1, max_value=max_len,
            value=1, step=1, key=f"group_length_{selected_scenario_id}",
        )
        group_ids = selected_range(output, start, int(length))
        matching_spans = [
            span.text_span_id for span in output.text_spans if span.occurrence_ids == group_ids
        ]
        span_options = ["None", *matching_spans]
        span_choice = st.selectbox(
            "Optional matching Text Span", span_options,
            key=f"group_span_{selected_scenario_id}",
        )
        role = st.radio(
            "Construction role", ["Lexical", "Particle"], horizontal=True,
            key=f"role_{selected_scenario_id}",
        )
        if role == "Lexical":
            lexical_count = len(ws["draft"].lexical_occurrences)
            lexical_id = st.text_input(
                "Lexical Occurrence ID", value=f"lex-{lexical_count + 1}",
                key=f"lex_id_{selected_scenario_id}_{lexical_count}",
            )
            if st.button("Assign as Lexical Occurrence", key="add_lexical"):
                try:
                    ws["draft"] = DRAFT_EDITOR.add_lexical(
                        ws["draft"], output, lexical_id, group_ids,
                        None if span_choice == "None" else span_choice,
                    )
                    st.session_state.character_workspace_result = None
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        else:
            slots = ws["profile"].particle_slots
            hosts = ws["draft"].lexical_occurrences
            if not slots:
                st.warning("This Scenario has no particle slots.")
            elif not hosts:
                st.warning("Create a Lexical Occurrence first. Particle Host must be explicit.")
            else:
                slot_id = st.selectbox(
                    "Particle Slot", [item.slot_id for item in slots],
                    key=f"particle_slot_{selected_scenario_id}",
                )
                host_id = st.selectbox(
                    "Explicit Particle Host", [item.lexical_occurrence_id for item in hosts],
                    key=f"particle_host_{selected_scenario_id}",
                )
                particle_count = len(ws["draft"].particle_occurrences)
                particle_id = st.text_input(
                    "Particle Occurrence ID", value=f"particle-{particle_count + 1}",
                    key=f"particle_id_{selected_scenario_id}_{particle_count}",
                )
                if st.button("Assign as Particle Occurrence", key="add_particle"):
                    try:
                        ws["draft"] = DRAFT_EDITOR.add_particle(
                            ws["draft"], output, particle_id, group_ids,
                            slot_id, host_id,
                            None if span_choice == "None" else span_choice,
                        )
                        st.session_state.character_workspace_result = None
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

        st.write("Current explicit groups")
        for item in ws["draft"].lexical_occurrences:
            st.write(f"LEXICAL {item.lexical_occurrence_id}: {', '.join(item.character_occurrence_ids)}")
        for item in ws["draft"].particle_occurrences:
            st.write(
                f"PARTICLE {item.particle_occurrence_id} [{item.slot_id}] "
                f"host={item.host_lexical_occurrence_id}"
            )

        st.divider()
        st.subheader("5. Construction Order")
        mapped = [
            *(item.lexical_occurrence_id for item in ws["draft"].lexical_occurrences),
            *(item.particle_occurrence_id for item in ws["draft"].particle_occurrences),
            *output.punctuation_occurrence_ids,
        ]
        current = list(ws["draft"].construction_order)
        remaining = [item for item in mapped if item not in current]
        if remaining:
            next_id = st.selectbox(
                "Next construction item", remaining,
                key=f"append_{selected_scenario_id}",
            )
            if st.button("Append to Construction Order", key="append_order"):
                ws["draft"] = DRAFT_EDITOR.set_construction_order(
                    ws["draft"], output, tuple((*current, next_id))
                )
                st.session_state.character_workspace_result = None
                st.rerun()
        if current:
            st.write(" → ".join(current))
            order_id = st.selectbox(
                "Construction item to move", current,
                key=f"order_item_{selected_scenario_id}",
            )
            index = current.index(order_id)
            a, b, c = st.columns(3)
            if a.button("Order up", disabled=index == 0, key="order_up"):
                current[index - 1], current[index] = current[index], current[index - 1]
                ws["draft"] = DRAFT_EDITOR.set_construction_order(ws["draft"], output, tuple(current))
                st.rerun()
            if b.button("Order down", disabled=index == len(current) - 1, key="order_down"):
                current[index + 1], current[index] = current[index], current[index + 1]
                ws["draft"] = DRAFT_EDITOR.set_construction_order(ws["draft"], output, tuple(current))
                st.rerun()
            if c.button("Remove from order", key="order_remove"):
                current.remove(order_id)
                ws["draft"] = DRAFT_EDITOR.set_construction_order(ws["draft"], output, tuple(current))
                st.rerun()

st.divider()
st.subheader("6. Explicit Submit → S5.0 Snapshot Assembly")
st.caption("Structural assembly preview only. No language evaluation is invoked.")
if st.button("Capture and Build Submission Snapshot", type="primary", key="capture_submit"):
    try:
        capture = CAPTURE_ADAPTER.capture(
            current_output(ws), ws["draft"], ws["profile"],
            ws["definitions"], ws["sources"], ws["scope"],
        )
        st.session_state.character_workspace_result = PIPELINE.execute(capture)
    except Exception as exc:
        st.session_state.character_workspace_result = None
        st.error(str(exc))

result = st.session_state.get("character_workspace_result")
if result is not None:
    st.write(f"Capture digest: {result.capture_digest}")
    st.write(f"Character mapping: {result.construction.status.value}")
    if result.construction.status.value == "INCOMPLETE":
        st.warning(
            "Construction mapping is incomplete. No S5.0 snapshot was created. "
            f"Missing Character Occurrences: {result.construction.missing_character_occurrence_ids}"
        )
    elif result.snapshot.envelope is not None:
        envelope = result.snapshot.envelope
        st.success("S5.0 snapshot assembled. No language evaluation was run.")
        st.code(envelope.snapshot.surface_text, language=None)
        st.write(f"Snapshot digest: {envelope.snapshot.digest}")
        st.write(
            f"Construction: {envelope.snapshot.construction.state.value} / "
            f"{envelope.snapshot.construction.structural_outcome.value}"
        )
        st.write(f"Context scope: {envelope.snapshot.context_completeness.value}")
        st.write(f"Intent scope: {envelope.snapshot.intent_completeness.value}")
        st.write(f"Composition revision: {envelope.trace.composition_revision}")
        st.write(f"Composition Order: {envelope.trace.source_composition_order}")
        st.write(f"Construction Order: {envelope.trace.construction_order}")
        st.write("Four language dimensions: NOT EVALUATED in this Test Lab.")
