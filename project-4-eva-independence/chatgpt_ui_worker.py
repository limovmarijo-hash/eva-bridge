"""Optional Playwright adapter and bounded continuous mission supervisor."""
from __future__ import annotations
import argparse, hashlib, time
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

    def response_for_marker(self, marker: str) -> str | None:
        """Recover an already completed response for a previously submitted request."""
        users = self.page.locator('[data-message-author-role="user"]')
        assistants = self.page.locator('[data-message-author-role="assistant"]')
        for index in range(users.count() - 1, -1, -1):
            if marker in users.nth(index).inner_text():
                if assistants.count() > index:
                    response = assistants.nth(index).inner_text().strip()
                    return response or None
                return None
        return None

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
        stable_text = ""
        stable_polls = 0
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
                if response and response == stable_text:
                    stable_polls += 1
                elif response:
                    stable_text, stable_polls = response, 0
                if stable_polls >= 2:
                    return response
            else:
                stable_text, stable_polls = "", 0
            self.page.wait_for_timeout(1000)
        raise TimeoutError("chatgpt_response_timeout")

    def close(self):
        try:
            self._playwright.stop()
        except Exception:
            pass

def _mission_prompt(mission: str, cycle: int) -> str:
    return (
        "Continue the following Project 4 mission autonomously: " + mission + "\n\n"
        "Review the conversation history, including completed work and evidence. "
        "Choose and execute one next bounded, useful task. Prefer verifiable code, "
        "tests, documentation, or research. Work only on isolated project branches; "
        "do not change main, Project 1 automation, local databases, model files, "
        "or user settings. Never pay for services or bypass approvals. Do not claim "
        "actions that were not performed. If blocked, require user input, or the "
        "mission is complete, end with the exact final line EVA_STOP. If another "
        "safe task can be performed, end with the exact final line EVA_CONTINUE. "
        "Cycle number: " + str(cycle) + "."
    )

def ensure_mission_request(queue: HandoffQueue, mission: str, max_cycles: int) -> None:
    """Start once, then recover the next cycle from durable completed records."""
    records = []
    for state in ("pending", "inflight", "completed", "failed"):
        for path in (queue.root / state).glob("*.json"):
            try:
                item = __import__("json").loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if item.get("mission") == mission:
                records.append((state, item))
    if not records:
        cycle = 0
    else:
        active = [item for state, item in records if state in {"pending", "inflight"}]
        if active:
            return
        completed = [item for state, item in records if state == "completed"]
        if not completed:
            return
        latest = max(completed, key=lambda item: int(item.get("cycle", 0)))
        response = latest.get("result", {}).get("response", "")
        if not isinstance(response, str) or not response.rstrip().endswith("EVA_CONTINUE"):
            return
        cycle = int(latest.get("cycle", 0)) + 1
    if cycle >= max_cycles:
        return
    request_id = hashlib.sha256((mission + "\\0" + str(cycle)).encode("utf-8")).hexdigest()[:32]
    try:
        queue.enqueue(
            "Project 4 continuous mission — cycle " + str(cycle + 1),
            _mission_prompt(mission, cycle + 1),
            task_id=request_id,
            mission=mission,
            cycle=cycle,
        )
    except FileExistsError:
        # A previous process may have created the deterministic request just
        # before it stopped. The durable queue already owns that cycle.
        pass

def run_once(queue: HandoffQueue, client: Any, timeout: int) -> bool:
    request = queue.claim_next()
    if request is None:
        return False
    request_id = request["request_id"]
    try:
        if client.contains_marker(request["marker"]):
            response = client.response_for_marker(request["marker"])
            if response is None:
                baseline = client.page.locator('[data-message-author-role="assistant"]').count()
                response = client.wait_for_response(baseline, timeout)
        else:
            baseline = client.submit(request["prompt"])
            response = client.wait_for_response(baseline, timeout)
        queue.complete(request_id, response)
    except TimeoutError:
        queue.fail(request_id, "chatgpt_response_timeout")
    except Exception as exc:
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
    parser.add_argument("--mission", help="Enable bounded automatic continuation after each response")
    parser.add_argument("--max-cycles", type=int, default=10)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.poll_seconds <= 300 or not 30 <= args.timeout_seconds <= 3600:
        parser.error("poll must be 1..300 seconds and timeout 30..3600 seconds")
    if not 1 <= args.max_cycles <= 100:
        parser.error("--max-cycles must be between 1 and 100")
    if args.mission is not None and not args.mission.strip():
        parser.error("--mission cannot be empty")
    queue = HandoffQueue(args.queue)
    queue.recover_inflight()
    client = None
    try:
        client = PlaywrightChatGPT(args.cdp)
        while True:
            if args.mission:
                ensure_mission_request(queue, args.mission.strip(), args.max_cycles)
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
