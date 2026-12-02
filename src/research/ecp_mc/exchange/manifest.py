"""Adapter manifest validation and explicit capability negotiation."""
from dataclasses import dataclass
from .models import AdapterManifest,CONTRACT_VERSION
@dataclass(frozen=True,slots=True)
class NegotiationResult:
    compatible:bool; contract_version:str; granted_capabilities:tuple[str,...]; limitations:tuple[str,...]; rejected_reason:str|None=None
def negotiate(manifest:AdapterManifest,*,contract_version=CONTRACT_VERSION,required_capabilities=(),entity_type=None,direction="read"):
    if contract_version not in manifest.supported_contracts: return NegotiationResult(False,contract_version,(),manifest.known_limitations,"unsupported canonical contract version")
    if direction not in {"read","write"}: return NegotiationResult(False,contract_version,(),manifest.known_limitations,"invalid direction")
    types=manifest.entity_types_read if direction=="read" else manifest.entity_types_write
    if entity_type and entity_type not in types: return NegotiationResult(False,contract_version,(),manifest.known_limitations,f"entity type not supported for {direction}: {entity_type}")
    missing=tuple(sorted(set(required_capabilities)-set(manifest.capabilities)))
    if missing: return NegotiationResult(False,contract_version,(),manifest.known_limitations,"missing capabilities: "+", ".join(missing))
    return NegotiationResult(True,contract_version,tuple(sorted(set(required_capabilities))),manifest.known_limitations)
