import hashlib
import unittest

from roundtrip_evidence import assess_roundtrip_evidence


class RoundtripEvidenceTests(unittest.TestCase):
    EVENT_ID = "e423674aa2b597aae9de8b1a08379dfd"
    CORRELATION_ID = "42314fca-6ab7-49f0-bdda-98da9a13ef3c"

    def setUp(self):
        self.event = {
            "event_id": self.EVENT_ID,
            "event_type": "eva.task.completed",
            "task": {"status": "completed"},
        }
        self.response = "EVA_ROUNDTRIP_OK_" + self.EVENT_ID + "\nCaptured assistant response."
        self.receipt = {
            "event_id": self.EVENT_ID,
            "correlation_id": self.CORRELATION_ID,
            "status": "response_received",
            "response_sha256": hashlib.sha256(self.response.encode("utf-8")).hexdigest(),
        }

    def test_valid_correlated_response_is_verified(self):
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, self.CORRELATION_ID),
                         (True, "verified"))

    def test_completed_event_without_receipt_is_not_proof(self):
        self.assertEqual(assess_roundtrip_evidence(self.event, None, self.response, self.CORRELATION_ID),
                         (False, "receipt_missing"))

    def test_submitted_attempt_is_not_response_received(self):
        self.receipt["status"] = "submitted_attempted"
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, self.CORRELATION_ID),
                         (False, "response_not_received"))

    def test_wrong_event_id_is_rejected(self):
        self.receipt["event_id"] = "0" * 32
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, self.CORRELATION_ID),
                         (False, "event_id_mismatch"))

    def test_missing_correlation_marker_is_rejected(self):
        text = "A response without the expected marker."
        self.receipt["response_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, text, self.CORRELATION_ID),
                         (False, "correlation_marker_missing"))

    def test_tampered_response_is_rejected_by_digest(self):
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt,
                         self.response + "tampered", self.CORRELATION_ID),
                         (False, "response_digest_mismatch"))

    def test_invalid_correlation_id_is_rejected(self):
        self.receipt["correlation_id"] = "not-a-uuid"
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, self.CORRELATION_ID),
                         (False, "invalid_correlation_id"))


    def test_valid_but_unexpected_correlation_id_is_rejected(self):
        other = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, other),
                         (False, "correlation_id_mismatch"))

    def test_invalid_event_id_is_rejected(self):
        self.event["event_id"] = "../not-an-id"
        self.assertEqual(assess_roundtrip_evidence(self.event, self.receipt, self.response, self.CORRELATION_ID),
                         (False, "invalid_event_id"))


if __name__ == "__main__":
    unittest.main()
