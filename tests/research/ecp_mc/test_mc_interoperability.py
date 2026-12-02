import unittest
from research.ecp_mc.exchange import *
from research.ecp_mc.exchange.models import *
from research.ecp_mc.exchange.serialization import package_checksum

def manifest(adapter="ad",engine="dst",caps=("read","export","create","import_validate_only","import_append_as_new"),read=("Note","Token"),write=("Note","Token"),features=("identity","provenance","revisions","relations","opaque_extensions"),version="1"):
    return AdapterManifest(engine,"1",adapter,version,(CONTRACT_VERSION,),tuple(caps),tuple(read),tuple(write),tuple(features))

def make_package(entities,relations=(),selected=None,partial=False):
    return build_package(tuple(entities),producer_engine_id="src",producer_engine_version="1",producer_adapter_id="source-ad",producer_adapter_version="1",selected_ids=selected,relations=relations,allow_partial=partial)[0]

class CanonicalModelTests(unittest.TestCase):
    def test_scoped_instance_never_becomes_canonical_id(self):
        with self.assertRaises(ValueError):
            EntityRecord("same","Token","bp","r1",{},scoped_instance=ScopedInstance("same","SESSION","s"))
    def test_duplicate_graphemes_remain_distinct_instances(self):
        a=EntityRecord("c1","Token","bp","r1",{"grapheme":"あ"},scoped_instance=ScopedInstance("i1","SESSION","s"))
        b=EntityRecord("c2","Token","bp","r1",{"grapheme":"あ"},scoped_instance=ScopedInstance("i2","SESSION","s"))
        self.assertNotEqual(a.canonical_id,b.canonical_id)
    def test_mapping_status_and_revision_validated(self):
        with self.assertRaises(ValueError): LocalIdMapping("c","e","a","1","l",status="INVALID")

class ManifestNegotiationTests(unittest.TestCase):
    def test_only_requested_capabilities_granted(self):
        n=negotiate(manifest(),required_capabilities=("export",))
        self.assertTrue(n.compatible); self.assertEqual(n.granted_capabilities,("export",))
    def test_unsupported_write_rejected_before_mutation(self):
        n=negotiate(manifest(caps=("read",)),required_capabilities=("create",),direction="write")
        self.assertFalse(n.compatible)
    def test_unsupported_entity_type_rejected(self):
        self.assertFalse(negotiate(manifest(),entity_type="Dialogue").compatible)
    def test_unsupported_contract_rejected(self):
        self.assertFalse(negotiate(manifest(),contract_version="future-major").compatible)

class PackageAndSerializationTests(unittest.TestCase):
    def test_required_dependency_closure(self):
        b=EntityRecord("b","Note","src","r1",{})
        a=EntityRecord("a","Note","src","r1",{},dependencies=(Dependency("b"),))
        p,r=build_package((a,b),producer_engine_id="src",producer_engine_version="1",producer_adapter_id="a",producer_adapter_version="1",selected_ids=("a",))
        self.assertTrue(r.valid); self.assertEqual(set(p.manifest.included_entity_ids),{"a","b"})
    def test_missing_required_dependency_blocks_complete_export(self):
        a=EntityRecord("a","Note","src","r1",{},dependencies=(Dependency("missing"),))
        p,r=build_package((a,),producer_engine_id="src",producer_engine_version="1",producer_adapter_id="a",producer_adapter_version="1",selected_ids=("a",))
        self.assertFalse(r.valid); self.assertFalse(p.entities); self.assertIn("missing",p.manifest.external_references)
    def test_partial_export_is_explicit(self):
        a=EntityRecord("a","Note","src","r1",{},dependencies=(Dependency("missing"),))
        p,r=build_package((a,),producer_engine_id="src",producer_engine_version="1",producer_adapter_id="a",producer_adapter_version="1",allow_partial=True)
        self.assertTrue(p.manifest.partial); self.assertFalse(r.valid)
    def test_roundtrip_checksum_and_status(self):
        p=make_package((EntityRecord("c","Note","src","r1",{"text":"あ"},review_status="NEEDS_REVIEW"),))
        s=serialize_package(p); self.assertEqual(s,serialize_package(p))
        self.assertEqual(deserialize_package(s).entities[0].review_status,"NEEDS_REVIEW")
    def test_tampering_detected(self):
        p=make_package((EntityRecord("c","Note","src","r1",{"text":"あ"}),))
        with self.assertRaises(ValueError): deserialize_package(serialize_package(p).replace("あ","い"))

class AdapterValidationTests(unittest.TestCase):
    def test_validate_only_does_not_mutate(self):
        a=InMemoryAdapter(manifest()); p=make_package((EntityRecord("src:c","Note","src","r1",{}),))
        v,l=a.validate_package(p); self.assertTrue(v.valid); self.assertTrue(l.loss_free); self.assertEqual(len(a.read_entities()),0)
    def test_collision_reported(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{"v":1}),))
        a=InMemoryAdapter(manifest(),(EntityRecord("src:c","Note","elsewhere","r2",{"v":2}),))
        v,_=a.validate_package(p); self.assertIn("CANONICAL_ID_COLLISION",[i.code for i in v.issues])
    def test_write_after_canonical_collision_aborts_without_mutation(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{"v":"incoming"}),))
        existing=EntityRecord("src:c","Note","dst","r9",{"v":"destination"})
        a=InMemoryAdapter(manifest(),(existing,))
        with self.assertRaises(ValueError): a.append_as_new(p,"collision-key")
        self.assertEqual(a.read_entities(),(existing,))

    def test_unsupported_extension_loss_reported(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{},extensions={"future":{"x":1}}),))
        m=manifest(features=("identity","provenance","revisions","relations"))
        _,loss=InMemoryAdapter(m).validate_package(p); self.assertFalse(loss.loss_free)
    def test_missing_provenance_preservation_reported(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{},provenance={"origin":"fixture"}),))
        m=manifest(features=("identity","revisions","relations","opaque_extensions"))
        _,loss=InMemoryAdapter(m).validate_package(p); self.assertTrue(any(x.field_or_relation=="provenance records" for x in loss.entries))
    def test_append_as_new_retains_source_and_review_state(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{},review_status="NEEDS_REVIEW",provenance={"origin":"source"}),))
        a=InMemoryAdapter(manifest()); result=a.append_as_new(p,"key"); e=a.read_entities()[0]
        self.assertEqual(result["status"],"SUCCESS"); self.assertEqual(e.review_status,"NEEDS_REVIEW")
        self.assertEqual(e.provenance["exchange_source_canonical_id"],"src:c")
    def test_idempotent_retry_does_not_duplicate(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{}),)); a=InMemoryAdapter(manifest())
        a.append_as_new(p,"same-key"); first=len(a.read_entities()); a.append_as_new(p,"same-key")
        self.assertEqual(len(a.read_entities()),first)
    def test_append_requires_declared_capabilities(self):
        p=make_package((EntityRecord("src:c","Note","src","r1",{}),)); a=InMemoryAdapter(manifest(caps=("read",)))
        with self.assertRaises(PermissionError): a.append_as_new(p,"key")

class RegistryLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.r=AdapterRegistry(); self.old=InMemoryAdapter(manifest("old"),(EntityRecord("retained","Note","src","r1",{}),)); self.new=InMemoryAdapter(manifest("new",version="2"))
        self.r.register(self.old); self.r.register(self.new); self.conn=self.r.connect("old")
    def test_disconnect_preserves_adapter_and_reconnect_renegotiates(self):
        result=self.r.disconnect(self.conn.connection_id,in_flight_outcomes=("UNKNOWN_OUTCOME",))
        self.assertEqual(result["in_flight_outcomes"],("UNKNOWN_OUTCOME",))
        c2=self.r.reconnect("old"); self.assertNotEqual(c2.connection_id,self.conn.connection_id); self.assertEqual(self.old.read_entities()[0].canonical_id,"retained")
    def test_second_live_adapter_cannot_silently_replace(self):
        with self.assertRaises(RuntimeError): self.r.connect("new")
    def test_replace_success_retains_historical_connection(self):
        out=self.r.replace("dst","new"); self.assertEqual(out["historical_connection_id"],self.conn.connection_id)
        self.assertEqual(self.r.active_connection("dst").adapter_id,"new")
    def test_replace_failure_retains_old_adapter(self):
        out=self.r.replace("dst","new",fail_stage="VERIFY")
        self.assertEqual(out["status"],"RECOVERY_REQUIRED"); self.assertEqual(self.r.active_connection("dst").connection_id,self.conn.connection_id)
        self.assertTrue(self.old.connected)
    def test_each_replacement_stage_fault_recovers_old_adapter(self):
        for stage in ("PREPARE","VALIDATE","STAGE","ACTIVATE","VERIFY","COMMIT","FINALIZE"):
            r=AdapterRegistry(); old=InMemoryAdapter(manifest("o")); new=InMemoryAdapter(manifest("n","dst",version="2"))
            r.register(old); r.register(new); c=r.connect("o"); out=r.replace("dst","n",fail_stage=stage)
            self.assertEqual(out["status"],"RECOVERY_REQUIRED"); self.assertEqual(r.active_connection("dst").connection_id,c.connection_id)

class OperationSafetyTests(unittest.TestCase):
    def setUp(self):
        self.r=AdapterRegistry(); self.a=InMemoryAdapter(manifest()); self.r.register(self.a)
        self.c=self.r.connect("ad",required_capabilities=("import_validate_only",),direction="write"); self.ops=ExchangeOperations(self.r)
        self.p=make_package((EntityRecord("src:c","Note","src","r1",{}),))
    def test_default_is_validate_only(self):
        rec=self.ops.import_package(self.c.connection_id,self.p); self.assertEqual(rec.status,"SUCCESS"); self.assertEqual(len(self.a.read_entities()),0)
    def test_merge_replace_and_delete_rejected(self):
        for mode in ("MERGE","REPLACE_SCOPED","DELETE"):
            self.assertEqual(self.ops.import_package(self.c.connection_id,self.p,mode=mode).status,"REJECTED")
    def test_append_requires_idempotency_and_reconciles(self):
        self.assertEqual(self.ops.import_package(self.c.connection_id,self.p,mode="APPEND_AS_NEW").status,"REJECTED")
        rec=self.ops.import_package(self.c.connection_id,self.p,mode="APPEND_AS_NEW",idempotency_key="k")
        self.assertEqual(rec.status,"SUCCESS"); self.assertEqual(self.ops.reconcile("ad","k")["status"],"SUCCESS")
    def test_unknown_outcome_is_explicit_and_reconciled_before_retry(self):
        rec=self.ops.record_unknown_outcome("op","missing"); self.assertEqual(rec.status,"UNKNOWN_OUTCOME")
        self.assertEqual(self.ops.reconcile("ad","missing")["status"],"NOT_FOUND_RECONCILED")

class InteroperabilityInvariantTests(unittest.TestCase):
    def test_scoped_ids_multiplicity_and_provenance_roundtrip(self):
        es=(EntityRecord("token:1","Token","bp","r1",{"grapheme":"あ"},scoped_instance=ScopedInstance("inst-1","SESSION_FIXTURE","s1","bp","item-1"),review_status="AI_REVIEWED_RESEARCH_ONLY",provenance={"source":"blueprint"}),
            EntityRecord("token:2","Token","bp","r1",{"grapheme":"あ"},scoped_instance=ScopedInstance("inst-2","SESSION_FIXTURE","s1","bp","item-2"),review_status="AI_REVIEWED_RESEARCH_ONLY",provenance={"source":"blueprint"}))
        p=make_package(es); out=deserialize_package(serialize_package(p))
        self.assertEqual(len(out.entities),2); self.assertNotEqual(out.entities[0].scoped_instance.instance_id,out.entities[1].scoped_instance.instance_id)
        self.assertTrue(all(e.review_status=="AI_REVIEWED_RESEARCH_ONLY" for e in out.entities))
    def test_import_between_two_adapters_preserves_scoped_identity_and_relations(self):
        es=(EntityRecord("a","Note","src","r1",{"text":"one"},provenance={"source":"fixture"}),
            EntityRecord("b","Note","src","r1",{"text":"two"},provenance={"source":"fixture"}))
        relation=(RelationRecord("rel","RELATED","a","b"),)
        source=InMemoryAdapter(manifest("source-ad","source")); source._entities={e.canonical_id:e for e in es}
        target=InMemoryAdapter(manifest("target-ad","target"))
        registry=AdapterRegistry(); registry.register(source); registry.register(target)
        sc=registry.connect("source-ad",required_capabilities=("export",),direction="read")
        tc=registry.connect("target-ad",required_capabilities=("import_validate_only",),direction="write")
        ops=ExchangeOperations(registry)
        package,receipt=ops.export(sc.connection_id,relations=relation)
        self.assertEqual(receipt.status,"SUCCESS")
        validation=ops.import_package(tc.connection_id,serialize_package(package))
        self.assertEqual(validation.status,"SUCCESS")
        imported=ops.import_package(tc.connection_id,package,mode="APPEND_AS_NEW",idempotency_key="roundtrip")
        self.assertEqual(imported.status,"SUCCESS"); self.assertEqual(len(target.read_entities()),2); self.assertEqual(len(target._relations),1)

    def test_append_as_new_keeps_old_mapping_as_historical(self):
        mapping=LocalIdMapping("src:c","source-engine","source-adapter","1","local-source")
        source=EntityRecord("src:c","Note","src","r1",{},local_id_mappings=(mapping,))
        target=InMemoryAdapter(manifest())
        target.append_as_new(make_package((source,)),"mapping-preserve")
        imported=target.read_entities()[0]
        self.assertEqual(imported.local_id_mappings[0].status,"ACTIVE")
        self.assertEqual(imported.local_id_mappings[1].status,"HISTORICAL")
        self.assertEqual(imported.local_id_mappings[1].canonical_id,"src:c")

    def test_partial_package_is_rejected_for_import(self):
        partial=make_package((EntityRecord("partial","Note","src","r1",{},dependencies=(Dependency("missing"),)),),partial=True)
        target=InMemoryAdapter(manifest())
        validation,loss=target.validate_package(partial)
        self.assertFalse(validation.valid)
        self.assertIn("PARTIAL_PACKAGE_REJECTED",[i.code for i in validation.issues])

    def test_migration_plan_is_versioned_and_keeps_source_immutable(self):
        package=make_package((EntityRecord("c","Note","src","r1",{}),))
        report=plan_migration(package,"ecp-mc-canonical-v2",migration_policy_version="migration-policy-v1",
                              supported_targets=("ecp-mc-canonical-v2",),changes=("map legacy field",))
        before=serialize_package(package)\n        self.assertEqual(report.status,"PLANNED"); self.assertTrue(report.source_immutable)\n        self.assertEqual(serialize_package(package),before)
        rejected=plan_migration(package,"unknown-major",migration_policy_version="migration-policy-v1")
        self.assertEqual(rejected.status,"REJECTED")

    def test_relations_are_preserved_or_loss_reported(self):
        es=(EntityRecord("a","Note","src","r1",{}),EntityRecord("b","Note","src","r1",{}))
        rel=(RelationRecord("r","SUPPORTS","a","b"),); p=make_package(es,rel)
        a=InMemoryAdapter(manifest(features=("identity","provenance","revisions","opaque_extensions")))
        _,loss=a.validate_package(p); self.assertTrue(any(x.field_or_relation=="relation" for x in loss.entries))

if __name__=="__main__": unittest.main()
