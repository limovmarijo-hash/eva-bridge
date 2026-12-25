import hashlib
import unittest

from roundtrip_evidence import assess_roundtrip_evidence


class RoundtripEvidenceTests(unittest.TestCase):
    EVENT_ID = "0123456789abcdef0123456789abcdef"
    CORRELATION_ID = "123e4567-e89b-12d3-a456-426614174000"

    def setUp(self):
        self.event = {
            "schema_version": 1,
            "event_id": self.EVENT_ID,
            "event_type": "eva.task.completed",
            "source": {"project": "Project 4", "component": "autonomous_loop"},
            "created_at": "2026-12-25T08:36:00Z",
            "expires_at": "2026-12-25T10:36:00Z",
            "task": {"status": "completed"},
        }
        self.response = (
            "EVA_GPT_RESPONSE_BEGIN:" + self.CORRELATION_ID + "\n"
            + "EVA_ROUNDTRIP_OK_" + self.EVENT_ID + "\n"
            + "Captured assistant response.\n"
            + "EVA_GPT_RESPONSE_END:" + self.CORRELATION_ID
        )
        self.receipt = {
            "schema_version": 1,
            "event_id": self.EVENT_ID,
            "correlation_id": self.CORRELATION_ID,
            "status": "response_received",
            "recorded_at": "2026-12-25T08:40:00Z",
            "response_received_at": "2026-12-25T08:39:59Z",
            "response_sha256": hashlib.sha256(self.response.encode("utf-8")).hexdigest(),
            "response_text": self.response,
        }

    def assess(self, event=None, receipt="DEFAULT", response=None, correlation=None):
        return assess_roundtrip_evidence(
            self.event if event is None else event,
            self.receipt if receipt == "DEFAULT" else receipt,
            self.response if response is None else response,
            self.CORRELATION_ID if correlation is None else correlation,
        )

    def test_valid_correlated_response_is_verified(self):
        self.assertEqual(self.assess(), (True, "verified"))

    def test_completed_event_without_receipt_is_not_proof(self):
        self.assertEqual(self.assess(receipt=None), (False, "receipt_missing"))

    def test_event_schema_version_is_strict(self):
        event = dict(self.event, schema_version=True)
        self.assertEqual(self.assess(event=event), (False, "invalid_event_schema"))

    def test_event_must_belong_to_project_four(self):
        event = dict(self.event, source={"project": "Project 2", "component": "autonomous_loop"})
        self.assertEqual(self.assess(event=event), (False, "wrong_event_source"))

    def test_missing_response_text_is_rejected(self):
        self.assertEqual(
            assess_roundtrip_evidence(self.event, self.receipt, None, self.CORRELATION_ID),
            (False, "response_missing"),
        )

    def test_noncanonical_expected_uuid_is_rejected(self):
        self.assertEqual(
            self.assess(correlation=self.CORRELATION_ID.upper()),
            (False, "invalid_expected_correlation_id"),
        )

    def test_submitted_attempt_is_not_response_received(self):
        receipt = dict(self.receipt, status="submitted_attempted")
        self.assertEqual(self.assess(receipt=receipt), (False, "response_not_received"))

    def test_wrong_event_id_is_rejected(self):
        receipt = dict(self.receipt, event_id="0" * 32)
        self.assertEqual(self.assess(receipt=receipt), (False, "event_id_mismatch"))

    def test_missing_event_marker_is_rejected(self):
        response = self.response.replace("EVA_ROUNDTRIP_OK_" + self.EVENT_ID, "marker removed")
        receipt = dict(self.receipt, response_text=response,
                       response_sha256=hashlib.sha256(response.encode()).hexdigest())
        self.assertEqual(self.assess(receipt=receipt, response=response),
                         (False, "correlation_marker_missing"))

    def test_missing_response_correlation_marker_is_rejected(self):
        response = self.response.replace("EVA_GPT_RESPONSE_END:", "END:")
        receipt = dict(self.receipt, response_text=response,
                       response_sha256=hashlib.sha256(response.encode()).hexdigest())
        self.assertEqual(self.assess(receipt=receipt, response=response),
                         (False, "correlation_marker_missing"))

    def test_tampered_response_is_rejected(self):
        self.assertEqual(self.assess(response=self.response + "tampered"),
                         (False, "receipt_response_mismatch"))

    def test_invalid_correlation_id_is_rejected(self):
        receipt = dict(self.receipt, correlation_id="not-a-uuid")
        self.assertEqual(self.assess(receipt=receipt), (False, "invalid_correlation_id"))

    def test_valid_but_unexpected_correlation_id_is_rejected(self):
        other = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        self.assertEqual(self.assess(correlation=other), (False, "correlation_id_mismatch"))

    def test_invalid_event_id_is_rejected(self):
        event = dict(self.event, event_id="../not-an-id")
        self.assertEqual(self.assess(event=event), (False, "invalid_event_id"))

    def test_event_must_be_completed(self):
        event = dict(self.event, task={"status": "running"})
        self.assertEqual(self.assess(event=event), (False, "task_not_completed"))

    def test_receipt_must_have_exact_schema(self):
        receipt = dict(self.receipt, unexpected="field")
        self.assertEqual(self.assess(receipt=receipt), (False, "invalid_receipt_fields"))

    def test_receipt_must_be_inside_event_expiry_window(self):
        receipt = dict(self.receipt, response_received_at="2026-12-25T10:36:01Z")
        self.assertEqual(self.assess(receipt=receipt), (False, "receipt_timestamp_out_of_order"))

    def test_naive_timestamp_is_rejected(self):
        receipt = dict(self.receipt, recorded_at="2026-12-25T08:40:00")
        self.assertEqual(self.assess(receipt=receipt), (False, "invalid_receipt_timestamp"))

    def test_response_size_is_bounded(self):
        response = "x" * 30_001
        receipt = dict(self.receipt, response_text=response,
                       response_sha256=hashlib.sha256(response.encode()).hexdigest())
        self.assertEqual(self.assess(receipt=receipt, response=response),
                         (False, "response_too_large"))


    def test_digest_mismatch_is_rejected(self):
        receipt = dict(self.receipt, response_sha256="0" * 64)
        self.assertEqual(self.assess(receipt=receipt), (False, "response_digest_mismatch"))

    def test_malformed_digest_is_rejected(self):
        receipt = dict(self.receipt, response_sha256="not-a-digest")
        self.assertEqual(self.assess(receipt=receipt), (False, "invalid_response_digest"))

    def test_boolean_schema_version_is_rejected(self):
        receipt = dict(self.receipt, schema_version=True)
        self.assertEqual(self.assess(receipt=receipt), (False, "invalid_receipt_schema"))

    def test_invalid_event_window_is_rejected(self):
        event = dict(self.event, expires_at="2026-12-25T08:35:59Z")
        self.assertEqual(self.assess(event=event), (False, "invalid_event_window"))

    def test_invalid_expected_correlation_id_is_rejected(self):
        self.assertEqual(self.assess(correlation="not-a-uuid"),
                         (False, "invalid_expected_correlation_id"))

if __name__ == "__main__":
    unittest.main()
