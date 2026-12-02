"""Adapter boundary and disposable in-memory research adapter."""
from typing import Protocol
from uuid import uuid4
from dataclasses import replace
from .models import *
from .reports import *
from .serialization import package_checksum
class Adapter(Protocol):
    manifest:AdapterManifest
    def read_entities(self): ...
    def validate_package(self,package): ...
class InMemoryAdapter:
    def __init__(self,manifest,entities=()):
        self.manifest=manifest; self._entities={e.canonical_id:e for e in entities}; self.receipts={}; self.connected=True; self._relations={}
    def read_entities(self):
        if not self.connected: raise RuntimeError("adapter is disconnected")
        return tuple(self._entities[k] for k in sorted(self._entities) if self._entities[k].entity_type in self.manifest.entity_types_read)
    def validate_package(self,package):
        issues=[]; losses=[]
        if package.manifest.partial: issues.append(ReportIssue("PARTIAL_PACKAGE_REJECTED","ERROR","Partial package cannot be imported as complete"))
        if not package.checksum_sha256 or package.checksum_sha256!=package_checksum(package): issues.append(ReportIssue("PACKAGE_INTEGRITY_FAILURE","ERROR","Package checksum missing or invalid"))
        if package.manifest.canonical_contract_version not in self.manifest.supported_contracts: issues.append(ReportIssue("UNSUPPORTED_CONTRACT","ERROR","Canonical contract unsupported"))
        incoming={e.canonical_id:e for e in package.entities}
        if set(incoming)!=set(package.manifest.included_entity_ids): issues.append(ReportIssue("MANIFEST_ENTITY_MISMATCH","ERROR","Manifest and package entity IDs differ"))
        for e in package.entities:
            if e.entity_type not in self.manifest.entity_types_write: issues.append(ReportIssue("UNSUPPORTED_ENTITY_TYPE","ERROR","Target cannot write entity type",e.canonical_id))
            old=self._entities.get(e.canonical_id)
            if old is not None and old!=e: issues.append(ReportIssue("CANONICAL_ID_COLLISION","ERROR","Canonical ID exists with different content",e.canonical_id))
            elif old is not None: issues.append(ReportIssue("CANONICAL_ID_ALREADY_PRESENT","WARNING","Identical entity already present",e.canonical_id))
            for d in e.dependencies:
                if d.kind=="REQUIRED" and d.canonical_id not in incoming and d.canonical_id not in self._entities: issues.append(ReportIssue("DANGLING_REQUIRED_REFERENCE","ERROR","Required dependency unresolved",e.canonical_id,d.canonical_id))
            for feature,label in (("identity","canonical identity and mappings"),("revisions","entity revision"),("provenance","provenance records")):
                present=feature in {"identity","revisions"} or bool(e.provenance or e.local_id_mappings)
                if present and feature not in self.manifest.preservation_features: losses.append(LossEntry(e.canonical_id,label,"unsupported",f"Target has not declared {feature} preservation"))
            for ns,_ in e.extensions.items():
                if "opaque_extensions" not in self.manifest.preservation_features: losses.append(LossEntry(e.canonical_id,f"extensions.{ns}","unsupported","Opaque extension preservation not declared"))
        for r in package.relations:
            if "relations" not in self.manifest.preservation_features: losses.append(LossEntry(r.relation_id,"relation","unsupported","Relation preservation not declared"))
            if r.source_id not in incoming and r.source_id not in self._entities: issues.append(ReportIssue("UNRESOLVED_RELATION_SOURCE","ERROR","Relation source unresolved",r.relation_id))
            if r.target_id not in incoming and r.target_id not in self._entities: issues.append(ReportIssue("UNRESOLVED_RELATION_TARGET","ERROR","Relation target unresolved",r.relation_id))
        return ValidationReport(not any(x.severity=="ERROR" for x in issues) and not losses,tuple(issues),len(package.entities),len(package.relations)),LossReport(tuple(losses))
    def append_as_new(self,package,idempotency_key):
        if not self.connected: raise RuntimeError("adapter disconnected")
        if not {"create","import_append_as_new"}.issubset(self.manifest.capabilities): raise PermissionError("APPEND_AS_NEW unsupported")
        if idempotency_key in self.receipts: return self.receipts[idempotency_key]
        validation,loss=self.validate_package(package)
        if not validation.valid: raise ValueError("package validation rejected: "+",".join(i.code for i in validation.issues)+f"; losses={len(loss.entries)}")
        idmap={e.canonical_id:f"{self.manifest.engine_id}:{uuid4()}" for e in package.entities}; created=[]
        for e in package.entities:
            new_id=idmap[e.canonical_id]; mapping=LocalIdMapping(new_id,self.manifest.engine_id,self.manifest.adapter_id,self.manifest.adapter_version,f"local:{uuid4()}",provenance_ref=e.canonical_id)
            provenance=dict(e.provenance); provenance.update(exchange_source_canonical_id=e.canonical_id,exchange_source_owner_namespace=e.owner_namespace)
            provenance["source_local_id_mappings"]=[{"canonical_id":m.canonical_id,"engine_id":m.engine_id,"adapter_id":m.adapter_id,"adapter_version":m.adapter_version,"local_id":m.local_id,"status":m.status,"provenance_ref":m.provenance_ref,"revision":m.revision} for m in e.local_id_mappings]
            historical=tuple(replace(m,status="HISTORICAL") for m in e.local_id_mappings)
            deps=tuple(Dependency(idmap.get(d.canonical_id,d.canonical_id),d.kind) for d in e.dependencies)
            self._entities[new_id]=replace(e,canonical_id=new_id,owner_namespace=self.manifest.engine_id,revision_id="imported:"+e.revision_id,local_id_mappings=(mapping,)+historical,provenance=provenance,dependencies=deps); created.append(new_id)
        for r in package.relations:
            nr=replace(r,relation_id=f"{self.manifest.engine_id}:{uuid4()}",source_id=idmap.get(r.source_id,r.source_id),target_id=idmap.get(r.target_id,r.target_id),revision_id="imported:"+r.revision_id); self._relations[nr.relation_id]=nr
        result={"status":"SUCCESS","created_entity_ids":tuple(created),"idempotency_key":idempotency_key}; self.receipts[idempotency_key]=result; return result
