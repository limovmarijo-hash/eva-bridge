"""Free public-web adapters with DNS pinning and no redirect following.

Only HTTPS on port 443 is permitted. DNS answers are checked and the socket
connects to the checked IP directly; TLS still verifies the original hostname.
"""
from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, urlencode, urlsplit, urlunsplit


class SafeHTTPSClient:
    def __init__(self, *, timeout: float = 12.0, max_bytes: int = 1_000_000):
        if timeout <= 0 or max_bytes <= 0:
            raise ValueError("timeout and max_bytes must be positive")
        self.timeout = timeout
        self.max_bytes = max_bytes
        self._tls = ssl.create_default_context()

    def get(self, url: str, *, max_bytes: int | None = None) -> tuple[str, bytes]:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.port not in (None, 443):
            raise ValueError("Only HTTPS URLs on port 443 are permitted")
        if parsed.username or parsed.password:
            raise ValueError("Embedded URL credentials are forbidden")
        host = parsed.hostname.rstrip(".").lower()
        if host == "localhost" or host.endswith((".localhost", ".local")):
            raise ValueError("Non-public host is forbidden")
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        public = []
        for item in addresses:
            ip = ipaddress.ip_address(item[4][0])
            if not ip.is_global:
                raise ValueError("DNS resolved to a non-public IP address")
            if str(ip) not in public:
                public.append(str(ip))
        if not public:
            raise OSError("No public IP address found")
        limit = min(max_bytes or self.max_bytes, self.max_bytes)
        path = quote(parsed.path or "/", safe="/%:@!        path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))'()*+,;=-._~") + (("?" + quote(parsed.query, safe="=&;%:@!
        last_error = None
        for address in public:
            raw = None
            try:
                raw = socket.create_connection((address, 443), timeout=self.timeout)
                tls_socket = self._tls.wrap_socket(raw, server_hostname=host)
                request = (
                    f"GET {path} HTTP/1.1\r\n"
                    f"Host: {host}\r\n"
                    "User-Agent: EVA-Research/1.0 (public-source retrieval)\r\n"
                    "Accept: text/html,text/plain;q=0.9\r\n"
                    "Accept-Encoding: identity\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("ascii")
                tls_socket.sendall(request)
                response = http.client.HTTPResponse(tls_socket)
                response.begin()
                if response.status in {301, 302, 303, 307, 308}:
                    raise ValueError("Redirects are disabled; destination must be revalidated explicitly")
                if response.status != 200:
                    raise OSError(f"HTTPS request returned status {response.status}")
                content_type = response.getheader("Content-Type", "").lower()
                if not (content_type.startswith("text/html") or content_type.startswith("text/plain")):
                    raise ValueError("Only HTML and plain-text sources are accepted")
                body = response.read(limit + 1)
                if len(body) > limit:
                    raise ValueError("Response exceeds configured size limit")
                charset = "utf-8"
                for part in content_type.split(";")[1:]:
                    part = part.strip()
                    if part.startswith("charset="):
                        charset = part.split("=", 1)[1].strip('" ')
                return content_type, body.decode(charset, errors="replace")
            except Exception as exc:
                last_error = exc
                if isinstance(exc, (ValueError, ssl.SSLError)):
                    raise
            finally:
                if raw is not None:
                    try:
                        raw.close()
                    except OSError:
                        pass
        raise OSError("All validated public addresses failed") from last_error


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript", "svg"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


class _DuckDuckGoParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results = []
        self._current = None
        self._target = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        if tag == "a" and "result__a" in classes:
            self._current = {"url": attrs.get("href", ""), "title": ""}
            self._target = "title"
        elif tag in {"a", "div"} and "result__snippet" in classes and self.results:
            self._target = "snippet"

    def handle_data(self, data):
        if self._current is not None and self._target == "title":
            self._current["title"] += data
        elif self.results and self._target == "snippet":
            self.results[-1]["snippet"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._current is not None:
            self._current["title"] = self._current["title"].strip()
            self.results.append({**self._current, "snippet": ""})
            self._current = None
            self._target = None
        elif tag == "div" and self._target == "snippet":
            self._target = None


class DuckDuckGoHTMLSearchProvider:
    """Search public web via DuckDuckGo HTML; uses the pinned HTTPS transport."""

    def __init__(self, transport: SafeHTTPSClient | None = None):
        self.transport = transport or SafeHTTPSClient(max_bytes=1_000_000)

    def search(self, query: str, limit: int):
        url = "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
        _, html = self.transport.get(url, max_bytes=1_000_000)
        parser = _DuckDuckGoParser()
        parser.feed(html)
        results = []
        for item in parser.results:
            parts = urlsplit(item["url"])
            if parts.hostname and parts.hostname.endswith("duckduckgo.com"):
                target = parse_qs(parts.query).get("uddg", [""])[0]
                if target:
                    item["url"] = target
            if item["url"]:
                from research import SearchHit
                results.append(SearchHit(item["url"], item["title"], item["snippet"]))
            if len(results) >= limit:
                break
        return results


class SafePublicSourceFetcher:
    def __init__(self, transport: SafeHTTPSClient | None = None):
        self.transport = transport or SafeHTTPSClient(max_bytes=1_000_000)

    def fetch(self, url: str, max_chars: int) -> str:
        _, body = self.transport.get(url, max_bytes=min(max_chars * 8, 1_000_000))
        if body.lstrip().startswith("<"):
            parser = _TextExtractor()
            parser.feed(body)
            text = "\n".join(parser.parts)
        else:
            text = body
        return text[:max_chars]
()*+,/?-._~")) if parsed.query else "")
        last_error = None
        for address in public:
            raw = None
            try:
                raw = socket.create_connection((address, 443), timeout=self.timeout)
                tls_socket = self._tls.wrap_socket(raw, server_hostname=host)
                request = (
                    f"GET {path} HTTP/1.1\r\n"
                    f"Host: {host}\r\n"
                    "User-Agent: EVA-Research/1.0 (public-source retrieval)\r\n"
                    "Accept: text/html,text/plain;q=0.9\r\n"
                    "Accept-Encoding: identity\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("ascii")
                tls_socket.sendall(request)
                response = http.client.HTTPResponse(tls_socket)
                response.begin()
                if response.status in {301, 302, 303, 307, 308}:
                    raise ValueError("Redirects are disabled; destination must be revalidated explicitly")
                if response.status != 200:
                    raise OSError(f"HTTPS request returned status {response.status}")
                content_type = response.getheader("Content-Type", "").lower()
                if not (content_type.startswith("text/html") or content_type.startswith("text/plain")):
                    raise ValueError("Only HTML and plain-text sources are accepted")
                body = response.read(limit + 1)
                if len(body) > limit:
                    raise ValueError("Response exceeds configured size limit")
                charset = "utf-8"
                for part in content_type.split(";")[1:]:
                    part = part.strip()
                    if part.startswith("charset="):
                        charset = part.split("=", 1)[1].strip('" ')
                return content_type, body.decode(charset, errors="replace")
            except Exception as exc:
                last_error = exc
                if isinstance(exc, (ValueError, ssl.SSLError)):
                    raise
            finally:
                if raw is not None:
                    try:
                        raw.close()
                    except OSError:
                        pass
        raise OSError("All validated public addresses failed") from last_error


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript", "svg"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


class _DuckDuckGoParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results = []
        self._current = None
        self._target = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        if tag == "a" and "result__a" in classes:
            self._current = {"url": attrs.get("href", ""), "title": ""}
            self._target = "title"
        elif tag in {"a", "div"} and "result__snippet" in classes and self.results:
            self._target = "snippet"

    def handle_data(self, data):
        if self._current is not None and self._target == "title":
            self._current["title"] += data
        elif self.results and self._target == "snippet":
            self.results[-1]["snippet"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._current is not None:
            self._current["title"] = self._current["title"].strip()
            self.results.append({**self._current, "snippet": ""})
            self._current = None
            self._target = None
        elif tag == "div" and self._target == "snippet":
            self._target = None


class DuckDuckGoHTMLSearchProvider:
    """Search public web via DuckDuckGo HTML; uses the pinned HTTPS transport."""

    def __init__(self, transport: SafeHTTPSClient | None = None):
        self.transport = transport or SafeHTTPSClient(max_bytes=1_000_000)

    def search(self, query: str, limit: int):
        url = "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
        _, html = self.transport.get(url, max_bytes=1_000_000)
        parser = _DuckDuckGoParser()
        parser.feed(html)
        results = []
        for item in parser.results:
            parts = urlsplit(item["url"])
            if parts.hostname and parts.hostname.endswith("duckduckgo.com"):
                target = parse_qs(parts.query).get("uddg", [""])[0]
                if target:
                    item["url"] = target
            if item["url"]:
                from research import SearchHit
                results.append(SearchHit(item["url"], item["title"], item["snippet"]))
            if len(results) >= limit:
                break
        return results


class SafePublicSourceFetcher:
    def __init__(self, transport: SafeHTTPSClient | None = None):
        self.transport = transport or SafeHTTPSClient(max_bytes=1_000_000)

    def fetch(self, url: str, max_chars: int) -> str:
        _, body = self.transport.get(url, max_bytes=min(max_chars * 8, 1_000_000))
        if body.lstrip().startswith("<"):
            parser = _TextExtractor()
            parser.feed(body)
            text = "\n".join(parser.parts)
        else:
            text = body
        return text[:max_chars]
