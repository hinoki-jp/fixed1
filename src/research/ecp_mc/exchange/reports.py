"""Explicit validation and data-loss reports."""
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
