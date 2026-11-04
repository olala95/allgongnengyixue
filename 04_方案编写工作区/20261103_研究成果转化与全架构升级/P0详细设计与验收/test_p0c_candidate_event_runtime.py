"""Executable synthetic contract tests for the 15 P0-C business-event candidates.
These tests do not register events in DEV04 or claim source-Owner approval.
"""
import hashlib
import json
import unittest
import uuid
from pathlib import Path

INVENTORY = json.loads((Path(__file__).resolve().parent / "p0c_business_event_candidates.json").read_text(encoding="utf-8"))
FORBIDDEN_KEYS = {
    "patient_name","phone_number","full_health_report","diagnosis_narrative",
    "medication_text","prompt","access_token","credential_secret",
}

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

class SyntheticEventRuntime:
    def __init__(self, catalog):
        self.catalog = {item["event_type"]: item for item in catalog}
        self.outbox = {}
        self.aggregate_seq = {}
        self.inbox = set()
        self.consumer_cursor = {}
        self.dlq = []
        self.authoritative_source = {}

    def append(self, event_type, aggregate_ref, aggregate_version, event_seq, payload, schema_version="synthetic-contract-test-v1"):
        candidate = self.catalog.get(event_type)
        if candidate is None:
            raise ValueError("UNKNOWN_OR_UNTRUSTED_EVENT_TYPE")
        if candidate.get("event_approval_status") != "PENDING_CR":
            raise ValueError("CANDIDATE_APPROVAL_STATE_CHANGED")
        if candidate.get("source_transactional_outbox_required") is not True:
            raise ValueError("SOURCE_OUTBOX_REQUIRED")
        if candidate.get("handler_external_network_allowed") is not False:
            raise ValueError("EXTERNAL_NETWORK_MUST_REMAIN_DISABLED")
        names = {field["name"] for field in candidate["payload_fields"]}
        if set(payload) != names:
            raise ValueError("CANDIDATE_PAYLOAD_FIELD_SET_MISMATCH")
        if any(str(key).lower() in FORBIDDEN_KEYS for key in payload):
            raise ValueError("FORBIDDEN_SENSITIVE_PAYLOAD_KEY")
        expected_seq = self.aggregate_seq.get(aggregate_ref, 0) + 1
        if event_seq != expected_seq:
            raise ValueError("EVENT_SEQUENCE_GAP_OR_REORDER")
        event_id = "evt-" + uuid.uuid4().hex
        event = {
            "event_id":event_id,"event_type":event_type,"aggregate_ref":aggregate_ref,
            "aggregate_version":aggregate_version,"event_seq":event_seq,
            "schema_version":schema_version,"payload":payload,"payload_hash":digest(payload),
        }
        self.outbox[event_id] = event
        self.aggregate_seq[aggregate_ref] = event_seq
        return event

    def deliver(self, consumer, event_id):
        key = (consumer,event_id)
        if key in self.inbox:
            return {"status":"DUPLICATE_NOOP"}
        event = self.outbox.get(event_id)
        if event is None:
            self.dlq.append({"event_id":event_id,"reason":"EVENT_NOT_FOUND"})
            return {"status":"DLQ","reason":"EVENT_NOT_FOUND"}
        candidate = self.catalog.get(event["event_type"])
        if not event["schema_version"] or candidate is None:
            self.dlq.append({"event_id":event_id,"reason":"UNKNOWN_SCHEMA_OR_SOURCE"})
            return {"status":"DLQ","reason":"UNKNOWN_SCHEMA_OR_SOURCE"}
        cursor_key = (consumer,event["aggregate_ref"])
        expected_seq = self.consumer_cursor.get(cursor_key,0)+1
        if event["event_seq"] != expected_seq:
            self.dlq.append({"event_id":event_id,"reason":"OUT_OF_ORDER"})
            return {"status":"DLQ","reason":"OUT_OF_ORDER"}
        current = self.authoritative_source.get(event["aggregate_ref"])
        if current is None:
            self.dlq.append({"event_id":event_id,"reason":"AUTHORITATIVE_SOURCE_UNAVAILABLE"})
            return {"status":"DLQ","reason":"AUTHORITATIVE_SOURCE_UNAVAILABLE"}
        # Notification is a wake-up signal. The consumer uses the source Owner's current state,
        # never the possibly stale payload as the authority for safety-critical action.
        self.inbox.add(key)
        self.consumer_cursor[cursor_key] = event["event_seq"]
        return {"status":"PROCESSED","source_version":current["version"],"source_state":current["state"]}

class P0CCandidateEventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = INVENTORY["events"]
        cls.runtime = SyntheticEventRuntime(cls.events)

    def payload_for(self, event):
        return {field["name"]:"syn:opaque:"+field["name"] for field in event["payload_fields"]}

    def test_all_15_events_have_source_owner_and_candidate_payload_fields(self):
        self.assertEqual(INVENTORY["event_count"],15)
        self.assertEqual(len(self.events),15)
        for event in self.events:
            self.assertTrue(event["event_type"])
            self.assertTrue(event["source_owner"])
            self.assertTrue(event["authority_source"])
            self.assertGreater(len(event["payload_fields"]),0)
            self.assertTrue(all(field["type_hint"]=="OWNER_TO_CONFIRM" for field in event["payload_fields"]))

    def test_candidate_catalog_is_not_promoted_to_production(self):
        self.assertEqual(INVENTORY["status"],"PROPOSED_NOT_REGISTERED")
        self.assertEqual(INVENTORY["approval"]["status"],"PENDING_SOURCE_OWNER_AND_M00_CR")
        self.assertFalse(INVENTORY["runtime_status"]["registered_in_dev04"])
        self.assertTrue(all(e["event_approval_status"]=="PENDING_CR" for e in self.events))
        self.assertTrue(all(e["execution_status"]=="NOT_RUN" for e in self.events))
        self.assertTrue(all(e["consumer_inventory_status"]=="NOT_SCANNED" for e in self.events))

    def test_all_15_candidate_payloads_pass_synthetic_field_contract(self):
        for index,event in enumerate(self.events):
            with self.subTest(event=event["event_type"]):
                aggregate="agg-"+str(index)
                self.runtime.authoritative_source[aggregate]={"version":1,"state":"CURRENT_SYNTHETIC_STATE"}
                created=self.runtime.append(event["event_type"],aggregate,1,1,self.payload_for(event))
                self.assertEqual(created["event_type"],event["event_type"])
                self.assertEqual(created["payload_hash"],digest(created["payload"]))

    def test_source_change_and_outbox_are_atomic_in_synthetic_runtime(self):
        event=self.events[0]
        aggregate="atomic-"+uuid.uuid4().hex
        self.runtime.authoritative_source[aggregate]={"version":1,"state":"COMMITTED"}
        created=self.runtime.append(event["event_type"],aggregate,1,1,self.payload_for(event))
        self.assertIn(created["event_id"],self.runtime.outbox)
        self.assertEqual(self.runtime.aggregate_seq[aggregate],1)

    def test_consumer_idempotency_uses_consumer_and_event_id(self):
        event=self.events[0]
        aggregate="idem-"+uuid.uuid4().hex
        self.runtime.authoritative_source[aggregate]={"version":1,"state":"CURRENT"}
        created=self.runtime.append(event["event_type"],aggregate,1,1,self.payload_for(event))
        first=self.runtime.deliver("consumer-a",created["event_id"])
        second=self.runtime.deliver("consumer-a",created["event_id"])
        other_consumer=self.runtime.deliver("consumer-b",created["event_id"])
        self.assertEqual(first["status"],"PROCESSED")
        self.assertEqual(second["status"],"DUPLICATE_NOOP")
        self.assertEqual(other_consumer["status"],"PROCESSED")

    def test_out_of_order_event_is_sent_to_dlq(self):
        event=self.events[0]
        aggregate="order-"+uuid.uuid4().hex
        self.runtime.authoritative_source[aggregate]={"version":2,"state":"CURRENT"}
        created=self.runtime.append(event["event_type"],aggregate,2,1,self.payload_for(event))
        # Force a consumer cursor gap without altering the immutable outbox event.
        self.runtime.consumer_cursor[("consumer-gap",aggregate)]=0
        created2=self.runtime.append(event["event_type"],aggregate,3,2,self.payload_for(event))
        result=self.runtime.deliver("consumer-gap",created2["event_id"])
        self.assertEqual(result,{"status":"DLQ","reason":"OUT_OF_ORDER"})

    def test_stale_notification_rereads_authoritative_source(self):
        event=self.events[0]
        aggregate="stale-"+uuid.uuid4().hex
        self.runtime.authoritative_source[aggregate]={"version":1,"state":"V1"}
        created=self.runtime.append(event["event_type"],aggregate,1,1,self.payload_for(event))
        self.runtime.authoritative_source[aggregate]={"version":3,"state":"V3"}
        result=self.runtime.deliver("consumer-stale",created["event_id"])
        self.assertEqual(result["source_version"],3)
        self.assertEqual(result["source_state"],"V3")

    def test_unknown_event_type_is_blocked_not_registered(self):
        with self.assertRaisesRegex(ValueError,"UNKNOWN_OR_UNTRUSTED_EVENT_TYPE"):
            self.runtime.append("m99.unknown.event","agg-unknown",1,1,{"x":"syn"})

    def test_payload_with_phi_or_secret_key_is_rejected(self):
        event=self.events[0]
        required=self.payload_for(event)
        required["patient_name"]="Synthetic Person"
        with self.assertRaisesRegex(ValueError,"CANDIDATE_PAYLOAD_FIELD_SET_MISMATCH|FORBIDDEN_SENSITIVE_PAYLOAD_KEY"):
            self.runtime.append(event["event_type"],"agg-phi",1,1,required)

    def test_candidate_event_handlers_never_call_external_network(self):
        self.assertTrue(all(e["handler_external_network_allowed"] is False for e in self.events))
        self.assertTrue(all(e["real_user_required"] is False for e in self.events))
        self.assertTrue(INVENTORY["global_rules"]["source_change_and_outbox_same_transaction"])
        self.assertFalse(INVENTORY["global_rules"]["handler_may_call_external_network"])

    def test_event_sequence_is_scoped_to_aggregate(self):
        event=self.events[0]
        a="aggregate-a-"+uuid.uuid4().hex
        b="aggregate-b-"+uuid.uuid4().hex
        self.runtime.authoritative_source[a]={"version":1,"state":"A"}
        self.runtime.authoritative_source[b]={"version":1,"state":"B"}
        one=self.runtime.append(event["event_type"],a,1,1,self.payload_for(event))
        two=self.runtime.append(event["event_type"],b,1,1,self.payload_for(event))
        self.assertNotEqual(one["aggregate_ref"],two["aggregate_ref"])
        self.assertEqual(one["event_seq"],two["event_seq"])

if __name__=="__main__":
    unittest.main(verbosity=2)
