"""Canonical, engine-neutral records for ECP-MC-3D."""
from dataclasses import dataclass, field
from typing import Any
CONTRACT_VERSION="ecp-mc-canonical-v1"
PACKAGE_FORMAT_VERSION="ecp-mc-exchange-package-v1"
@dataclass(frozen=True, slots=True)
class LocalIdMapping:
    canonical_id:str; engine_id:str; adapter_id:str; adapter_version:str; local_id:str
    status:str="ACTIVE"; provenance_ref:str|None=None; revision:int=1
    def __post_init__(self):
        if not all((self.canonical_id,self.engine_id,self.adapter_id,self.adapter_version,self.local_id)): raise ValueError("mapping identity fields required")
        if self.status not in {"ACTIVE","HISTORICAL","UNRESOLVED","CONFLICT"} or self.revision<1: raise ValueError("invalid mapping status/revision")
@dataclass(frozen=True, slots=True)
class ScopedInstance:
    instance_id:str; scope_type:str; scope_id:str; source_blueprint_id:str|None=None; source_item_id:str|None=None
    def __post_init__(self):
        if not all((self.instance_id,self.scope_type,self.scope_id)): raise ValueError("scoped instance identity/scope required")
@dataclass(frozen=True, slots=True)
class Dependency:
    canonical_id:str; kind:str="REQUIRED"
    def __post_init__(self):
        if not self.canonical_id or self.kind not in {"REQUIRED","OPTIONAL","EXTERNAL"}: raise ValueError("invalid dependency")
@dataclass(frozen=True, slots=True)
class EntityRecord:
    canonical_id:str; entity_type:str; owner_namespace:str; revision_id:str; payload:dict[str,Any]
    local_id_mappings:tuple[LocalIdMapping,...]=(); scoped_instance:ScopedInstance|None=None
    dependencies:tuple[Dependency,...]=(); provenance:dict[str,Any]=field(default_factory=dict)
    review_status:str="UNVERIFIED"; extensions:dict[str,Any]=field(default_factory=dict)
    def __post_init__(self):
        if not all((self.canonical_id,self.entity_type,self.owner_namespace,self.revision_id)): raise ValueError("canonical identity/type/owner/revision required")
        if not all(isinstance(x,dict) for x in (self.payload,self.provenance,self.extensions)): raise ValueError("payload/provenance/extensions must be objects")
        if not isinstance(self.local_id_mappings,tuple) or not isinstance(self.dependencies,tuple): raise ValueError("mappings/dependencies must be tuples")
        if any(m.status=="ACTIVE" and m.canonical_id!=self.canonical_id for m in self.local_id_mappings): raise ValueError("active mapping canonical ID mismatch")
        if self.scoped_instance and self.scoped_instance.instance_id==self.canonical_id: raise ValueError("scoped instance ID cannot become canonical ID")
@dataclass(frozen=True, slots=True)
class RelationRecord:
    relation_id:str; relation_type:str; source_id:str; target_id:str; provenance:dict[str,Any]=field(default_factory=dict); revision_id:str="r1"
    def __post_init__(self):
        if not all((self.relation_id,self.relation_type,self.source_id,self.target_id,self.revision_id)): raise ValueError("relation identity/type/endpoints/revision required")
@dataclass(frozen=True, slots=True)
class PackageManifest:
    package_id:str; package_format_version:str; canonical_contract_version:str; created_at:str
    producer_engine_id:str; producer_engine_version:str; producer_adapter_id:str; producer_adapter_version:str
    export_scope:tuple[str,...]; included_entity_ids:tuple[str,...]; dependency_closure:tuple[str,...]
    external_references:tuple[str,...]=(); provenance_policy:str="PRESERVE"; partial:bool=False
    def __post_init__(self):
        if not all((self.package_id,self.package_format_version,self.canonical_contract_version,self.created_at,self.producer_engine_id,self.producer_engine_version,self.producer_adapter_id,self.producer_adapter_version)): raise ValueError("manifest fields required")
        if len(self.included_entity_ids)!=len(set(self.included_entity_ids)): raise ValueError("manifest IDs must be unique")
        if len(self.export_scope)!=len(set(self.export_scope)): raise ValueError("export scope IDs must be unique")
@dataclass(frozen=True, slots=True)
class ExchangePackage:
    manifest:PackageManifest; entities:tuple[EntityRecord,...]; relations:tuple[RelationRecord,...]=(); checksum_sha256:str=""
@dataclass(frozen=True, slots=True)
class AdapterManifest:
    engine_id:str; engine_version:str; adapter_id:str; adapter_version:str
    supported_contracts:tuple[str,...]; capabilities:tuple[str,...]; entity_types_read:tuple[str,...]
    entity_types_write:tuple[str,...]; preservation_features:tuple[str,...]; known_limitations:tuple[str,...]=(); migration_support:tuple[str,...]=()
    def __post_init__(self):
        if not all((self.engine_id,self.engine_version,self.adapter_id,self.adapter_version)): raise ValueError("adapter/engine identity and version required")
        for n in ("supported_contracts","capabilities","entity_types_read","entity_types_write","preservation_features"):
            if len(getattr(self,n))!=len(set(getattr(self,n))): raise ValueError(n+" must be unique")
@dataclass(frozen=True, slots=True)
class OperationReceipt:
    operation_id:str; operation_type:str; status:str; source_engine_id:str|None=None; target_engine_id:str|None=None
    contract_version:str|None=None; created_entity_ids:tuple[str,...]=(); warnings:tuple[str,...]=(); idempotency_key:str|None=None; timestamp:str=""
    def __post_init__(self):
        if not self.operation_id or self.status not in {"SUCCESS","PARTIAL","REJECTED","FAILED","UNKNOWN_OUTCOME"}: raise ValueError("invalid receipt")
