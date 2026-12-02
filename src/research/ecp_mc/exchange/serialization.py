"""Deterministic canonical JSON and SHA-256 package integrity."""
import hashlib,json
from dataclasses import asdict
from .models import *
def canonical_json(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def package_payload(package): return {"manifest":asdict(package.manifest),"entities":[asdict(x) for x in package.entities],"relations":[asdict(x) for x in package.relations]}
def package_checksum(package): return hashlib.sha256(canonical_json(package_payload(package)).encode("utf-8")).hexdigest()
def serialize_package(package):
    payload=package_payload(package); payload["checksum_sha256"]=hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    return canonical_json(payload)
def deserialize_package(text):
    raw=json.loads(text); supplied=raw.pop("checksum_sha256",None); actual=hashlib.sha256(canonical_json(raw).encode("utf-8")).hexdigest()
    if not supplied or supplied!=actual: raise ValueError("package checksum mismatch")
    mraw=raw["manifest"]; m=PackageManifest(**{**mraw,"export_scope":tuple(mraw["export_scope"]),"included_entity_ids":tuple(mraw["included_entity_ids"]),"dependency_closure":tuple(mraw["dependency_closure"]),"external_references":tuple(mraw.get("external_references",()))})
    entities=[]
    for item in raw["entities"]:
        item=dict(item); item["local_id_mappings"]=tuple(LocalIdMapping(**x) for x in item.get("local_id_mappings",())); item["dependencies"]=tuple(Dependency(**x) for x in item.get("dependencies",()))
        if item.get("scoped_instance") is not None: item["scoped_instance"]=ScopedInstance(**item["scoped_instance"])
        entities.append(EntityRecord(**item))
    return ExchangePackage(m,tuple(entities),tuple(RelationRecord(**x) for x in raw.get("relations",())),supplied)
