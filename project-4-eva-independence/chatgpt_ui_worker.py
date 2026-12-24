"""Optional Playwright adapter for a manually authenticated ChatGPT browser session."""
from __future__ import annotations
import argparse, time
from pathlib import Path
from typing import Any
from chatgpt_handoff import HandoffQueue

class PlaywrightChatGPT:
    def __init__(self, endpoint: str = "http://127.0.0.1:9222"):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError("playwright_not_installed") from exc
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.connect_over_cdp(endpoint)
        pages = [p for c in self._browser.contexts for p in c.pages
                 if "chatgpt.com" in p.url and "/auth/" not in p.url]
        if not pages:
            self.close()
            raise RuntimeError("chatgpt_tab_not_found_or_not_signed_in")
        self.page = pages[0]
        self.page.set_default_timeout(15000)

    def _composer(self):
        for selector in ("#prompt-textarea", '[contenteditable="true"][data-placeholder]',
                         'div[contenteditable="true"]'):
            locator = self.page.locator(selector).last
            try:
                if locator.is_visible():
                    return locator
            except Exception:
                pass
        raise RuntimeError("composer_not_found")

    def contains_marker(self, marker: str) -> bool:
        try:
            return self.page.get_by_text(marker, exact=False).count() > 0
        except Exception:
            return False

    def submit(self, prompt: str) -> int:
        messages = self.page.locator('[data-message-author-role="assistant"]')
        baseline = messages.count()
        composer = self._composer()
        composer.fill(prompt)
        composer.press("Enter")
        return baseline

    def wait_for_response(self, baseline: int, timeout_seconds: int) -> str:
        deadline = time.monotonic() + timeout_seconds
        messages = self.page.locator('[data-message-author-role="assistant"]')
        while time.monotonic() < deadline:
            count = messages.count()
            stop_visible = False
            for selector in ('button[aria-label*="Stop"]', 'button[data-testid="stop-button"]'):
                try:
                    if self.page.locator(selector).last.is_visible():
                        stop_visible = True
                        break
                except Exception:
                    pass
            if count > baseline and not stop_visible:
                response = messages.last.inner_text().strip()
                if response:
                    return response
            self.page.wait_for_timeout(1000)
        raise TimeoutError("chatgpt_response_timeout")

    def close(self):
        try:
            self._playwright.stop()
        except Exception:
            pass

def run_once(queue: HandoffQueue, client: Any, timeout: int) -> bool:
    request = queue.claim_next()
    if request is None:
        return False
    request_id = request["request_id"]
    try:
        if client.contains_marker(request["marker"]):
            baseline = client.page.locator('[data-message-author-role="assistant"]').count()
        else:
            baseline = client.submit(request["prompt"])
        response = client.wait_for_response(baseline, timeout)
        queue.complete(request_id, response)
    except TimeoutError:
        queue.fail(request_id, "chatgpt_response_timeout")
    except Exception as exc:
        # Store only a stable error identifier; never persist browser internals.
        code = str(exc).lower().replace("-", "_").replace(" ", "_")
        code = "".join(ch for ch in code if ch.isalnum() or ch == "_")[:80] or type(exc).__name__.lower()
        queue.fail(request_id, code)
    return True

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Process EVA's local ChatGPT handoff queue.")
    parser.add_argument("--queue", type=Path, default=Path.home() / ".eva" / "chatgpt-handoff")
    parser.add_argument("--cdp", default="http://127.0.0.1:9222")
    parser.add_argument("--poll-seconds", type=int, default=5)
    parser.add_argument("--timeout-seconds", type=int, default=900)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.poll_seconds <= 300 or not 30 <= args.timeout_seconds <= 3600:
        parser.error("poll must be 1..300 seconds and timeout 30..3600 seconds")
    queue = HandoffQueue(args.queue)
    queue.recover_inflight()
    client = None
    try:
        client = PlaywrightChatGPT(args.cdp)
        while True:
            did_work = run_once(queue, client, args.timeout_seconds)
            if args.once:
                return 0
            if not did_work:
                time.sleep(args.poll_seconds)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(type(exc).__name__ + ": " + str(exc))
        return 2
    finally:
        if client is not None:
            client.close()

if __name__ == "__main__":
    raise SystemExit(main())
