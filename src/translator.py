"""Prepare dictionary lookup results for the Streamlit interface."""

from src.dictionary import JitendexSQLiteAdapter, lookup_text


def prepare_dictionary_data(lookup_results):
    """Flatten matches while preserving the complete original dictionary entry."""
    dictionary_data = []
    for item in lookup_results:
        for entry in item.get("entries", []):
            flattened = dict(entry)
            flattened.update({
                # Keep the dictionary's own headword and the input candidate
                # separate. A homophone may resolve to a different spelling
                # than the token surface (e.g. 紙 / かみ for input 神).
                "dictionary_word": entry.get("word", ""),
                "query_candidate": item.get("query_candidate", ""),
                "match_type": item.get("match_type", ""),
                "surface": item.get("surface", ""),
                "base_form": item.get("base_form", ""),
                "surface_reading": item.get("surface_reading", ""),
                "matched_reading": item.get("reading", ""),
                "matched_part_of_speech": item.get("part_of_speech", ""),
                "is_conjugated": item.get("is_conjugated", False),
            })
            dictionary_data.append(flattened)
    return dictionary_data


def translate_and_explain(text):
    """Look up Japanese text in the local Jitendex database."""
    adapter = JitendexSQLiteAdapter()
    lookup_results = lookup_text(text, adapter=adapter)
    dictionary_data = prepare_dictionary_data(lookup_results)
    return {"dictionary_data": dictionary_data, "lookup_results": lookup_results, "dictionary": adapter.name}
