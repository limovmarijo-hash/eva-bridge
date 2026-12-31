import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safe_web import DuckDuckGoHTMLSearchProvider, SafePublicSourceFetcher


class FakeTransport:
    def __init__(self, body):
        self.body = body
        self.calls = []
    def get(self, url, *, max_bytes=None):
        self.calls.append((url, max_bytes))
        return "text/html; charset=utf-8", self.body


class SafeWebTests(unittest.TestCase):
    def test_duckduckgo_parser_extracts_result_url_title_and_snippet(self):
        html = """
        <div class="result">
          <a class="result__a" href="https://example.org/article">Example title</a>
          <div class="result__snippet">Useful snippet</div>
        </div>
        """
        transport = FakeTransport(html)
        provider = DuckDuckGoHTMLSearchProvider(transport)
        results = provider.search("query words", 3)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].url, "https://example.org/article")
        self.assertEqual(results[0].title, "Example title")
        self.assertIn("q=query+words", transport.calls[0][0])

    def test_transport_rejects_non_public_dns_before_connecting(self):
        from unittest.mock import patch
        from safe_web import SafeHTTPSClient
        client = SafeHTTPSClient()
        answer = [(2, 1, 6, "", ("127.0.0.1", 443))]
        with patch("safe_web.socket.getaddrinfo", return_value=answer), \
             patch("safe_web.socket.create_connection") as connect:
            with self.assertRaisesRegex(ValueError, "non-public IP"):
                client.get("https://example.org/")
            connect.assert_not_called()

    def test_transport_rejects_plain_http_before_dns(self):
        from unittest.mock import patch
        from safe_web import SafeHTTPSClient
        with patch("safe_web.socket.getaddrinfo") as resolve:
            with self.assertRaisesRegex(ValueError, "Only HTTPS"):
                SafeHTTPSClient().get("http://example.org/")
            resolve.assert_not_called()

    def test_fetcher_removes_scripts_and_styles(self):
        transport = FakeTransport(
            "<html><head><style>hidden css</style><script>hidden js</script></head>"
            "<body><h1>Visible heading</h1><p>Visible evidence</p></body></html>"
        )
        text = SafePublicSourceFetcher(transport).fetch("https://example.org/a", 500)
        self.assertIn("Visible heading", text)
        self.assertIn("Visible evidence", text)
        self.assertNotIn("hidden css", text)
        self.assertNotIn("hidden js", text)

    def test_fetcher_enforces_output_character_limit(self):
        transport = FakeTransport("plain text that is too long")
        text = SafePublicSourceFetcher(transport).fetch("https://example.org/a", 5)
        self.assertEqual(len(text), 5)


if __name__ == "__main__":
    unittest.main()
