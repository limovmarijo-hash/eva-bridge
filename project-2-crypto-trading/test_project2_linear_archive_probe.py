import unittest
from unittest.mock import patch

from project2_linear_archive_probe import MAX_PREFIX_BYTES, archive_urls, probe_url


class FakeResponse:
    def __init__(self, status=206, payload=b"PK\\x03\\x04payload", headers=None):
        self.status = status
        self.payload = payload
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        self.read_size = size
        return self.payload[:size]


class ArchiveProbeTests(unittest.TestCase):
    def test_exact_preregistered_linear_training_matrix(self):
        urls = list(archive_urls())
        self.assertEqual(len(urls), 8)
        self.assertTrue(all("/orderbook/linear/" in url for url in urls))
        self.assertTrue(all("2026-12-30" not in url and "2026-12-31" not in url for url in urls))

    def test_accepts_bounded_zip_prefix_response(self):
        response = FakeResponse(headers={"Content-Range": "bytes 0-15/1000"})
        result = probe_url("https://example.invalid/archive.zip", opener=lambda *a, **k: response)
        self.assertTrue(result["ok"])
        self.assertEqual(result["bytes_read"], 17)
        self.assertEqual(response.read_size, MAX_PREFIX_BYTES)

    def test_rejects_non_zip_payload_even_with_success_status(self):
        response = FakeResponse(payload=b"<html>not zip</html>")
        result = probe_url("https://example.invalid/archive.zip", opener=lambda *a, **k: response)
        self.assertFalse(result["ok"])

    def test_network_failure_is_reported_without_claiming_success(self):
        def fail(*args, **kwargs):
            raise OSError("offline")
        result = probe_url("https://example.invalid/archive.zip", opener=fail)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "OSError")


if __name__ == "__main__":
    unittest.main()
