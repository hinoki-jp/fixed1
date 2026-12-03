"""E3B integration layer joining pinned benchmark adapters to E1/E2."""
from .benchmark_adapters import (
    BenchmarkFileSpec, BenchmarkImportResult, BenchmarkSample, DocumentationRef,
    LicenseLayer, JCOLA_FILE_SPECS, JBLIMP_FILE_SPEC, JGLUE_FILE_SPECS,
    import_jblimp_validated_file, import_jblimp_validated_jsonl,
    import_jcola_file, import_jcola_jsonl, import_jglue_file, import_jglue_jsonl,
)
from .mrmp_context_bridge import CONTEXT_WINDOW_POLICY, MRMPContextReadiness, iter_mrmp_context_readiness
from .naturalness_profiles import (
    BCCWJQueryEvidence, BCCWJQueryObservation, NATURALNESS_REFERENCE_PROFILES,
    NaturalnessReferenceProfile, adapt_bccwj_query_observation,
    build_naturalness_readiness, get_naturalness_profile,
)

__all__ = [
    "BenchmarkFileSpec", "BenchmarkImportResult", "BenchmarkSample", "DocumentationRef",
    "LicenseLayer", "JCOLA_FILE_SPECS", "JBLIMP_FILE_SPEC", "JGLUE_FILE_SPECS",
    "import_jcola_jsonl", "import_jcola_file", "import_jblimp_validated_jsonl",
    "import_jblimp_validated_file", "import_jglue_jsonl", "import_jglue_file",
    "CONTEXT_WINDOW_POLICY", "MRMPContextReadiness", "iter_mrmp_context_readiness",
    "BCCWJQueryEvidence", "BCCWJQueryObservation", "NATURALNESS_REFERENCE_PROFILES",
    "NaturalnessReferenceProfile", "adapt_bccwj_query_observation",
    "build_naturalness_readiness", "get_naturalness_profile",
]

from .naturalness_evidence import (
    E4_CONTRACT_VERSION, DispersionEvidence, FrequencyEvidence,
    NaturalnessEvidenceReport, NormingEvidence, RegisterFitEvidence,
    assess_register_fit, build_naturalness_evidence_report,
    frequency_from_bccwj_query,
)
__all__ += [
    "E4_CONTRACT_VERSION", "DispersionEvidence", "FrequencyEvidence",
    "NaturalnessEvidenceReport", "NormingEvidence", "RegisterFitEvidence",
    "assess_register_fit", "build_naturalness_evidence_report",
    "frequency_from_bccwj_query",
]

from .mrmp_dialogue_dispersion import (
    MRMPDialogueDispersionResult, build_mrmp_dialogue_dispersion,
)
__all__ += ["MRMPDialogueDispersionResult", "build_mrmp_dialogue_dispersion"]

from .mrmp_target_matching import (
    MATCHER_METHOD, MRMPMatcherProcess, MRMPMatchTrace,
    MRMPStratumMatchResult, MRMPTargetExpression,
    build_mrmp_dispersion_from_match_result, load_pinned_mrmp_dialogues,
    match_mrmp_stratum, run_mrmp_corpus_matching, verify_mrmp_match_trace,
)
__all__ += [
    "MATCHER_METHOD", "MRMPMatcherProcess", "MRMPMatchTrace",
    "MRMPStratumMatchResult", "MRMPTargetExpression",
    "build_mrmp_dispersion_from_match_result", "load_pinned_mrmp_dialogues",
    "match_mrmp_stratum", "run_mrmp_corpus_matching", "verify_mrmp_match_trace",
]
