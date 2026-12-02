"""Explicit validation, loss and migration reports."""
from dataclasses import dataclass
@dataclass(frozen=True,slots=True)
class ReportIssue:
    code:str; severity:str; message:str; entity_id:str|None=None; field_path:str|None=None
@dataclass(frozen=True,slots=True)
class ValidationReport:
    valid:bool; issues:tuple[ReportIssue,...]=(); checked_entity_count:int=0; checked_relation_count:int=0
@dataclass(frozen=True,slots=True)
class LossEntry:
    entity_id:str; field_or_relation:str; loss_type:str; reason:str; severity:str="WARNING"
@dataclass(frozen=True,slots=True)
class LossReport:
    entries:tuple[LossEntry,...]=()
    @property
    def loss_free(self): return not self.entries
@dataclass(frozen=True,slots=True)
class MigrationReport:
    source_package_id:str; target_contract_version:str; migration_policy_version:str
    status:str; changes:tuple[str,...]=(); losses:tuple[LossEntry,...]=(); source_immutable:bool=True
    def __post_init__(self):
        if not all((self.source_package_id,self.target_contract_version,self.migration_policy_version)): raise ValueError("migration version and source fields required")
        if self.status not in {"PLANNED","REJECTED","NOOP"}: raise ValueError("invalid migration status")
        if not self.source_immutable: raise ValueError("migration must preserve immutable source package")
def plan_migration(package,target_contract_version,*,migration_policy_version,supported_targets=(),changes=(),losses=()):
    supported=target_contract_version in supported_targets
    return MigrationReport(package.manifest.package_id,target_contract_version,migration_policy_version,
        "NOOP" if target_contract_version==package.manifest.canonical_contract_version else ("PLANNED" if supported else "REJECTED"),
        tuple(changes),tuple(losses),True)
