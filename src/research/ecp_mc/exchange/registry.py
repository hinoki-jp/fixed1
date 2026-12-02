"""In-memory connection registry with staged replacement and recovery."""
from dataclasses import dataclass,replace
from uuid import uuid4
from .manifest import negotiate
@dataclass(frozen=True,slots=True)
class Connection:
    connection_id:str; engine_id:str; adapter_id:str; adapter_version:str; contract_version:str; granted_capabilities:tuple[str,...]; status:str="CONNECTED"
class AdapterRegistry:
    def __init__(self): self._adapters={}; self._connections={}; self._active={}
    def register(self,adapter): self._adapters[adapter.manifest.adapter_id]=adapter
    def connect(self,adapter_id,*,required_capabilities=(),entity_type=None,direction="read"):
        a=self._adapters[adapter_id]; active=self._active.get(a.manifest.engine_id)
        if active and self._connections[active].status=="CONNECTED": raise RuntimeError("adapter already active; use staged replace")
        n=negotiate(a.manifest,required_capabilities=tuple(required_capabilities),entity_type=entity_type,direction=direction)
        if not n.compatible: raise PermissionError(n.rejected_reason)
        c=Connection(str(uuid4()),a.manifest.engine_id,a.manifest.adapter_id,a.manifest.adapter_version,n.contract_version,n.granted_capabilities)
        self._connections[c.connection_id]=c; self._active[c.engine_id]=c.connection_id; a.connected=True; return c
    def disconnect(self,connection_id,*,in_flight_outcomes=()):
        c=self._connections[connection_id]; self._connections[connection_id]=replace(c,status="DISCONNECTED"); self._adapters[c.adapter_id].connected=False
        return {"connection_id":connection_id,"status":"DISCONNECTED","in_flight_outcomes":tuple(in_flight_outcomes)}
    def reconnect(self,adapter_id,**kwargs): return self.connect(adapter_id,**kwargs)
    def replace(self,engine_id,new_adapter_id,*,fail_stage=None):
        old_id=self._active.get(engine_id)
        if not old_id: raise KeyError("no active adapter")
        old=self._connections[old_id]; old_adapter=self._adapters[old.adapter_id]; new=self._adapters[new_adapter_id]
        for stage in ("PREPARE","VALIDATE","STAGE","ACTIVATE","VERIFY","COMMIT","FINALIZE"):
            if fail_stage==stage:
                new.connected=False
                return {"status":"RECOVERY_REQUIRED","failed_stage":stage,"active_connection_id":old_id,"old_adapter_retained":True}
        n=negotiate(new.manifest,contract_version=old.contract_version)
        if not n.compatible: return {"status":"REJECTED","reason":n.rejected_reason,"active_connection_id":old_id}
        c=Connection(str(uuid4()),new.manifest.engine_id,new.manifest.adapter_id,new.manifest.adapter_version,n.contract_version,n.granted_capabilities)
        self._connections[old_id]=replace(old,status="HISTORICAL"); self._connections[c.connection_id]=c; self._active[engine_id]=c.connection_id
        new.connected=True; old_adapter.connected=False
        return {"status":"SUCCESS","connection":c,"historical_connection_id":old_id}
    def active_connection(self,engine_id): return self._connections[self._active[engine_id]]
