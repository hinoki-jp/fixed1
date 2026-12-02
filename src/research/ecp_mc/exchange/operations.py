"""Safe operations: validate-only by default and explicit append-as-new."""
from datetime import datetime,timezone
from uuid import uuid4
from .models import OperationReceipt
from .manifest import negotiate
from .package import build_package
from .serialization import deserialize_package
class ExchangeOperations:
    def __init__(self,registry): self.registry=registry; self._operation_receipts={}
    def export(self,connection_id,*,selected_ids=None,relations=()):
        c=self.registry._connections[connection_id]; a=self.registry._adapters[c.adapter_id]
        n=negotiate(a.manifest,required_capabilities=("export",),direction="read")
        if not n.compatible: return None,self._receipt("EXPORT","REJECTED",c.engine_id,warnings=(n.rejected_reason,))
        p,report=build_package(a.read_entities(),producer_engine_id=c.engine_id,producer_engine_version=a.manifest.engine_version,producer_adapter_id=c.adapter_id,producer_adapter_version=a.manifest.adapter_version,selected_ids=tuple(selected_ids) if selected_ids else None,relations=tuple(relations))
        status="SUCCESS" if report.valid else ("PARTIAL" if p.manifest.partial else "REJECTED")
        return p,self._receipt("EXPORT",status,c.engine_id,warnings=tuple(i.code for i in report.issues))
    def import_package(self,connection_id,package_or_json,*,mode="VALIDATE_ONLY",idempotency_key=None):
        c=self.registry._connections[connection_id]; a=self.registry._adapters[c.adapter_id]; p=deserialize_package(package_or_json) if isinstance(package_or_json,str) else package_or_json
        if mode=="VALIDATE_ONLY":
            n=negotiate(a.manifest,required_capabilities=("import_validate_only",),direction="write")
            if not n.compatible: return self._receipt(mode,"REJECTED",c.engine_id,warnings=(n.rejected_reason,))
            v,l=a.validate_package(p); warnings=tuple(i.code for i in v.issues)+tuple("LOSS:"+x.field_or_relation for x in l.entries)
            return self._receipt(mode,"SUCCESS" if v.valid and l.loss_free else "REJECTED",c.engine_id,warnings=warnings)
        if mode!="APPEND_AS_NEW": return self._receipt("IMPORT_"+str(mode),"REJECTED",c.engine_id,warnings=("unsupported mode; MERGE/REPLACE_SCOPED/delete are disabled",))
        if not idempotency_key: return self._receipt(mode,"REJECTED",c.engine_id,warnings=("idempotency key required",))
        n=negotiate(a.manifest,required_capabilities=("create","import_append_as_new"),direction="write")
        if not n.compatible: return self._receipt(mode,"REJECTED",c.engine_id,warnings=(n.rejected_reason,))
        try:
            result=a.append_as_new(p,idempotency_key); return self._receipt(mode,result["status"],c.engine_id,created=result["created_entity_ids"],key=idempotency_key)
        except Exception as exc: return self._receipt(mode,"REJECTED",c.engine_id,warnings=(str(exc),),key=idempotency_key)
    def record_unknown_outcome(self,operation_id,idempotency_key):
        r=OperationReceipt(operation_id,"WRITE","UNKNOWN_OUTCOME",idempotency_key=idempotency_key,timestamp=datetime.now(timezone.utc).isoformat()); self._operation_receipts[operation_id]=r; return r
    def reconcile(self,adapter_id,idempotency_key):
        a=self.registry._adapters[adapter_id]
        return a.receipts[idempotency_key] if idempotency_key in a.receipts else {"status":"NOT_FOUND_RECONCILED","idempotency_key":idempotency_key}
    def _receipt(self,op,status,engine,*,warnings=(),created=(),key=None):
        r=OperationReceipt(str(uuid4()),op,status,target_engine_id=engine,created_entity_ids=tuple(created),warnings=tuple(warnings),idempotency_key=key,timestamp=datetime.now(timezone.utc).isoformat()); self._operation_receipts[r.operation_id]=r; return r
