"""Build canonical exchange packages with dependency closure."""
from datetime import datetime,timezone
from uuid import uuid4
from .models import *
from .reports import ReportIssue,ValidationReport
from .serialization import package_checksum
def build_package(entities,*,producer_engine_id,producer_engine_version,producer_adapter_id,producer_adapter_version,selected_ids=None,relations=(),allow_partial=False):
    by_id={e.canonical_id:e for e in entities}; selected=tuple(selected_ids or by_id.keys())
    missing=[x for x in selected if x not in by_id]
    if missing:
        m=PackageManifest(str(uuid4()),PACKAGE_FORMAT_VERSION,CONTRACT_VERSION,datetime.now(timezone.utc).isoformat(),producer_engine_id,producer_engine_version,producer_adapter_id,producer_adapter_version,selected,(),())
        return ExchangePackage(m,()),ValidationReport(False,tuple(ReportIssue("UNKNOWN_SELECTED_ENTITY","ERROR","Selected entity unavailable",x) for x in missing))
    included=set(selected); external=set(); issues=[]; queue=list(selected)
    while queue:
        e=by_id[queue.pop()]
        for d in e.dependencies:
            if d.kind=="EXTERNAL": external.add(d.canonical_id)
            elif d.canonical_id not in by_id:
                if d.kind=="REQUIRED": external.add(d.canonical_id); issues.append(ReportIssue("MISSING_REQUIRED_DEPENDENCY","ERROR","Required dependency absent",e.canonical_id,d.canonical_id))
                else: external.add(d.canonical_id)
            elif d.canonical_id not in included: included.add(d.canonical_id); queue.append(d.canonical_id)
    partial=bool(issues)
    if partial and not allow_partial:
        m=PackageManifest(str(uuid4()),PACKAGE_FORMAT_VERSION,CONTRACT_VERSION,datetime.now(timezone.utc).isoformat(),producer_engine_id,producer_engine_version,producer_adapter_id,producer_adapter_version,selected,(),(),tuple(sorted(external)),partial=True)
        return ExchangePackage(m,()),ValidationReport(False,tuple(issues))
    ents=tuple(by_id[x] for x in sorted(included)); rels=tuple(r for r in relations if r.source_id in included and r.target_id in included)
    m=PackageManifest(str(uuid4()),PACKAGE_FORMAT_VERSION,CONTRACT_VERSION,datetime.now(timezone.utc).isoformat(),producer_engine_id,producer_engine_version,producer_adapter_id,producer_adapter_version,selected,tuple(sorted(included)),tuple(sorted(included-set(selected))),tuple(sorted(external)),partial=partial)
    p=ExchangePackage(m,ents,rels); return ExchangePackage(m,ents,rels,package_checksum(p)),ValidationReport(not partial,tuple(issues),len(ents),len(rels))
