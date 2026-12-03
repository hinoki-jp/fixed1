"""Public package export tests for the MRMP Evidence Adapter."""

import unittest

from research.ecp_mc.linguistic_research import (
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
    build_mrmp_evidence_references,
)


class MRMPAdapterPublicAPItests(unittest.TestCase):
    def test_adapter_contract_is_exported_from_linguistic_research_package(self):
        self.assertTrue(callable(build_mrmp_evidence_references))
        self.assertTrue(all((
            MRMPDialogueRecord,
            MRMPInterlocutorRecord,
            MRMPLicenseEvidence,
            MRMPSourceBundle,
        )))


if __name__ == "__main__":
    unittest.main()
