import base64
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bridge_capabilities import (
    CapabilityError, _safe_target, install_file, execute_powershell,
    desktop_action, run_capability,
)


class CapabilityPathTests(unittest.TestCase):
    def test_accepts_project_relative_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(_safe_target(root, "src/new.py"), root / "src" / "new.py")

    def test_rejects_traversal_and_absolute_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for value in ("../outside.txt", "src/../../outside.txt", "C:/Windows/win.ini", "/tmp/file", "src:evil.py", "src/CON.txt", "src/trailing."):
                with self.subTest(value=value), self.assertRaises(CapabilityError):
                    _safe_target(root, value)

    def test_rejects_protected_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for value in (".git/config", "memory/state.json", "keys/private.pem", "data/db.sqlite3"):
                with self.subTest(value=value), self.assertRaises(CapabilityError):
                    _safe_target(root, value)

    def test_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outside = root.parent / (root.name + "-outside")
            outside.mkdir()
            try:
                try:
                    (root / "link").symlink_to(outside, target_is_directory=True)
                except (OSError, NotImplementedError) as exc:
                    self.skipTest(f"Symlinks are unavailable for this Windows user: {exc}")
                with self.assertRaises(CapabilityError):
                    _safe_target(root, "link/file.txt")
            finally:
                import shutil
                shutil.rmtree(outside, ignore_errors=True)


class CapabilityFileTests(unittest.TestCase):
    def test_file_install_requires_local_approval(self):
        data = b"print('hello')\n"
        params = {
            "relative_path": "src/hello.py",
            "content_base64": base64.b64encode(data).decode(),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        with tempfile.TemporaryDirectory() as temp:
            with patch("bridge_capabilities.request_local_approval", return_value=False):
                with self.assertRaisesRegex(CapabilityError, "local_approval_denied"):
                    install_file(params, Path(temp))
            self.assertFalse((Path(temp) / "src" / "hello.py").exists())

    def test_file_install_writes_verified_content_after_approval(self):
        data = b"print('hello')\n"
        params = {
            "relative_path": "src/hello.py",
            "content_base64": base64.b64encode(data).decode(),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        with tempfile.TemporaryDirectory() as temp:
            with patch("bridge_capabilities.request_local_approval", return_value=True):
                result = install_file(params, Path(temp))
            self.assertEqual((Path(temp) / "src" / "hello.py").read_bytes(), data)
            self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())

    def test_file_install_backs_up_previous_file(self):
        data = b"new"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "old.txt").write_bytes(b"old")
            params = {
                "relative_path": "old.txt",
                "content_base64": base64.b64encode(data).decode(),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            with patch("bridge_capabilities.request_local_approval", return_value=True):
                result = install_file(params, root)
            self.assertTrue(result["backup_created"])
            backup = root / ".eva-bridge-backups" / result["backup_name"]
            self.assertEqual(backup.read_bytes(), b"old")


class CapabilityApprovalTests(unittest.TestCase):
    def test_powershell_denies_when_local_approval_missing(self):
        script = b"Write-Output 'hello'"
        params = {
            "script_base64": base64.b64encode(script).decode(),
            "sha256": hashlib.sha256(script).hexdigest(),
            "timeout_seconds": 10,
        }
        with patch("bridge_capabilities.request_local_approval", return_value=False):
            with self.assertRaisesRegex(CapabilityError, "local_approval_denied"):
                execute_powershell(params)



    def test_powershell_auto_approval_is_explicit_opt_in(self):
        script = b"Write-Output 'hello'"
        params = {
            "script_base64": base64.b64encode(script).decode(),
            "sha256": hashlib.sha256(script).hexdigest(),
            "timeout_seconds": 10,
        }
        with patch("bridge_capabilities.request_local_approval") as approval, \
             patch("bridge_capabilities.shutil.which", return_value=None):
            with self.assertRaisesRegex(CapabilityError, "powershell_not_found"):
                execute_powershell(params, auto_approve=True)
            approval.assert_not_called()

    def test_powershell_still_requires_approval_by_default(self):
        script = b"Write-Output 'hello'"
        params = {
            "script_base64": base64.b64encode(script).decode(),
            "sha256": hashlib.sha256(script).hexdigest(),
            "timeout_seconds": 10,
        }
        with patch("bridge_capabilities.request_local_approval", return_value=False) as approval:
            with self.assertRaisesRegex(CapabilityError, "local_approval_denied"):
                execute_powershell(params)
            approval.assert_called_once()

    def test_powershell_rejects_secret_bearing_script_before_prompt(self):
        script = b"Write-Output 'password=example-secret'"
        params = {
            "script_base64": base64.b64encode(script).decode(),
            "sha256": hashlib.sha256(script).hexdigest(),
            "timeout_seconds": 10,
        }
        with patch("bridge_capabilities.request_local_approval") as approval:
            with self.assertRaisesRegex(CapabilityError, "sensitive_script_content"):
                execute_powershell(params)
            approval.assert_not_called()

    def test_file_install_rejects_secret_bearing_content(self):
        data = b"api_key=example-secret\n"
        params = {
            "relative_path": "src/config.py",
            "content_base64": base64.b64encode(data).decode(),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        with tempfile.TemporaryDirectory() as temp:
            with patch("bridge_capabilities.request_local_approval") as approval:
                with self.assertRaisesRegex(CapabilityError, "sensitive_file_content"):
                    install_file(params, Path(temp))
                approval.assert_not_called()
            self.assertFalse((Path(temp) / "src" / "config.py").exists())

    def test_desktop_action_rejects_unknown_action(self):
        with self.assertRaisesRegex(CapabilityError, "desktop_action_not_allowed"):
            desktop_action({"action": "run_arbitrary_code"})

    def test_dispatch_rejects_unknown_operation(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(CapabilityError, "operation_not_allowed"):
                run_capability("shell", {}, Path(temp))


class UnicodeInputTests(unittest.TestCase):
    def test_unicode_text_is_sent_as_checked_utf16_pairs(self):
        import ctypes

        class FakeSendInput:
            def __init__(self):
                self.calls = []

            def __call__(self, count, array, size):
                self.calls.append((count, size))
                return count

        class FakeUser32:
            pass

        fake = FakeSendInput()
        user32 = FakeUser32()
        user32.SendInput = fake
        from bridge_capabilities import _send_unicode_text
        units = _send_unicode_text(user32, "Ač🙂", ctypes)
        self.assertEqual(units, 4)
        self.assertEqual([call[0] for call in fake.calls], [2, 2, 2, 2])
        expected_windows_input_size = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
        self.assertEqual([call[1] for call in fake.calls], [expected_windows_input_size] * 4)

    def test_enter_is_sent_as_separate_timed_scancode_events(self):
        import ctypes
        from bridge_capabilities import _send_virtual_key

        class FakeSendInput:
            def __init__(self):
                self.calls = []
            def __call__(self, count, array, size):
                self.calls.append((
                    count, size, array[0].union.ki.dwFlags,
                    array[0].union.ki.wScan, array[0].union.ki.wVk,
                ))
                return count

        class FakeUser32:
            pass

        fake = FakeSendInput()
        user32 = FakeUser32()
        user32.SendInput = fake
        with patch("bridge_capabilities.time.sleep") as sleep:
            sent = _send_virtual_key(user32, "ENTER", {"ENTER": 0x0D}, ctypes)
        self.assertEqual(sent, 2)
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(fake.calls[0][0], 1)
        self.assertEqual(fake.calls[1][0], 1)
        self.assertEqual(fake.calls[0][2:], (0x0008, 0x1C, 0))
        self.assertEqual(fake.calls[1][2:], (0x000A, 0x1C, 0))
        self.assertEqual(fake.calls[0][1], fake.calls[1][1])
        sleep.assert_called_once_with(0.06)

    def test_combined_text_action_queues_enter_only_after_text(self):
        from unittest.mock import patch
        from bridge_capabilities import _send_text_then_enter

        calls = []
        def send_text(user32, value, ctypes_module):
            calls.append(("text", value))
            return len(value)
        def send_key(user32, key, keys, ctypes_module):
            calls.append(("key", key))
            return 2

        class Foreground:
            def GetForegroundWindow(self):
                return 42

        with patch("bridge_capabilities._send_unicode_text", side_effect=send_text), \
             patch("bridge_capabilities._send_virtual_key", side_effect=send_key), \
             patch("bridge_capabilities.time.sleep", side_effect=lambda delay: calls.append(("wait", delay))):
            result = _send_text_then_enter(Foreground(), "Test poruka", {"ENTER": 13}, object(), 42)

        self.assertEqual(calls, [("text", "Test poruka"), ("wait", 0.30), ("key", "ENTER")])
        self.assertEqual(result, (11, 2))

    def test_combined_text_action_aborts_enter_if_foreground_changes(self):
        from unittest.mock import patch
        from bridge_capabilities import _send_text_then_enter

        calls = []
        class Foreground:
            def __init__(self):
                self.reads = 0
            def GetForegroundWindow(self):
                self.reads += 1
                return 42 if self.reads == 1 else 99

        def send_text(user32, value, ctypes_module):
            calls.append(("text", value))
            return len(value)

        with patch("bridge_capabilities._send_unicode_text", side_effect=send_text), \
             patch("bridge_capabilities._send_virtual_key") as send_key, \
             patch("bridge_capabilities.time.sleep"):
            with self.assertRaisesRegex(CapabilityError, "desktop_target_focus_lost_before_enter"):
                _send_text_then_enter(Foreground(), "Test poruka", {"ENTER": 13}, object(), 42)

        self.assertEqual(calls, [("text", "Test poruka")])
        send_key.assert_not_called()

    def test_virtual_key_rejects_partial_sendinput(self):
        import ctypes
        from bridge_capabilities import _send_virtual_key

        class FakeSendInput:
            def __init__(self):
                self.calls = 0

            def __call__(self, count, array, size):
                self.calls += 1
                return 0

        class FakeUser32:
            pass

        user32 = FakeUser32()
        user32.SendInput = FakeSendInput()
        with self.assertRaisesRegex(CapabilityError, "desktop_key_input_incomplete:ENTER:down:0/1"):
            _send_virtual_key(user32, "ENTER", {"ENTER": 0x0D}, ctypes)

    def test_unicode_input_reports_first_failed_code_unit(self):
        import ctypes

        class FakeSendInput:
            def __init__(self):
                self.calls = 0

            def __call__(self, count, array, size):
                self.calls += 1
                return 0

        class FakeUser32:
            pass

        user32 = FakeUser32()
        user32.SendInput = FakeSendInput()
        from bridge_capabilities import _send_unicode_text
        with self.assertRaisesRegex(CapabilityError, "desktop_text_incomplete_at_unit_0"):
            _send_unicode_text(user32, "A", ctypes)


class ActiveChatGPTComposerTests(unittest.TestCase):
    def test_focus_uses_only_the_supplied_foreground_window(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        payload = {
            "window_handle": 1444488,
            "url_host": "chatgpt.com",
            "composer_focused": True,
            "composer_name": "Message ChatGPT",
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
                result = _focus_active_chatgpt_composer(1444488)

        self.assertTrue(result["composer_focused"])
        self.assertEqual(result["window_handle"], 1444488)
        script = run.call_args.args[0][-1]
        self.assertIn("1444488", script)
        self.assertIn("GetForegroundWindow", script)
        self.assertIn("chatgpt.com", script)
        self.assertIn("composer.SetFocus()", script)
        self.assertNotIn("SetForegroundWindow", script)
        self.assertEqual(run.call_args.kwargs["timeout"], 20)



    def test_existing_thread_focus_requires_unique_omnibox_and_conversation_route(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        thread_id = "0123456789abcdef0123456789abcdef"
        payload = {
            "window_handle": 1444488,
            "url_host": "chatgpt.com",
            "thread_id": thread_id,
            "composer_focused": True,
            "composer_name": "Message ChatGPT",
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
                result = _focus_active_chatgpt_composer(
                    1444488, require_existing_thread=True,
                    expected_thread_id=thread_id,
                )

        self.assertEqual(result["thread_id"], thread_id)
        script = run.call_args.args[0][-1]
        self.assertIn("$requireExistingThread = $true", script)
        self.assertIn("$expectedThreadId = '0123456789abcdef0123456789abcdef'", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_ID_MISMATCH", script)
        self.assertIn("AutomationIdProperty", script)
        self.assertIn("'omnibox'", script)
        self.assertIn("ControlType]::Edit", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_OMNIBOX_NOT_UNIQUE", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_ROUTE_NOT_VERIFIED", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_WINDOW_IDENTITY_INVALID", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_CHANGED_DURING_FOCUS", script)
        self.assertIn("Chrome_WidgetWin_1", script)
        self.assertIn(r"^/c/([A-Za-z0-9_-]{16,80})/?$", script)
        self.assertLess(script.index("$composer.SetFocus()"), script.index("$finalOmniboxes ="))
        self.assertLess(script.index("$finalOmniboxes ="), script.rindex("[pscustomobject]@{"))
        self.assertNotIn("SetForegroundWindow", script)

    def test_existing_thread_focus_rejects_a_different_expected_thread_id(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        payload = {
            "window_handle": 1444488,
            "url_host": "chatgpt.com",
            "thread_id": "ffffffffffffffffffffffffffffffff",
            "composer_focused": True,
            "composer_name": "Message ChatGPT",
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(CapabilityError, "active_chatgpt_thread_id_mismatch"):
                    _focus_active_chatgpt_composer(
                        1444488, require_existing_thread=True,
                        expected_thread_id="0123456789abcdef0123456789abcdef",
                    )

    def test_existing_thread_focus_rejects_missing_or_malformed_thread_id(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        payload = {
            "window_handle": 1444488,
            "url_host": "chatgpt.com",
            "thread_id": None,
            "composer_focused": True,
            "composer_name": "Message ChatGPT",
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(CapabilityError, "active_chatgpt_thread_id_invalid"):
                    _focus_active_chatgpt_composer(
                        1444488, require_existing_thread=True,
                        expected_thread_id="0123456789abcdef0123456789abcdef",
                    )

    def test_launched_chatgpt_focus_uses_a_real_powershell_boolean(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        payload = {
            "window_handle": 1444488,
            "url_host": "chatgpt.com",
            "composer_focused": True,
            "composer_name": "Message ChatGPT",
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
                _focus_active_chatgpt_composer(1444488, launched_chatgpt_url=True)

        script = run.call_args.args[0][-1]
        self.assertIn("$launchedChatGPTUrl = $true", script)
        self.assertNotIn("$launchedChatGPTUrl = true ", script)
        self.assertNotIn("-eq \"true\"", script)


    def test_focus_fails_closed_when_active_window_is_not_chatgpt(self):
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        completed = SimpleNamespace(returncode=1, stdout="", stderr="ACTIVE_WINDOW_NOT_CHATGPT; host=example.com")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(CapabilityError, "active_chatgpt_composer_focus_failed"):
                    _focus_active_chatgpt_composer(1444488)

    def test_focus_rejects_malformed_uia_result(self):
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer

        completed = SimpleNamespace(returncode=0, stdout="not-json", stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(CapabilityError, "active_chatgpt_uia_invalid_result"):
                    _focus_active_chatgpt_composer(1444488)
    def test_text_is_not_sent_when_active_composer_cannot_be_verified(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 1444488
            def IsWindow(self, hwnd):
                return hwnd == 1444488
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "ChatGPT - Google Chrome"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._focus_active_chatgpt_composer", side_effect=CapabilityError("not verified")):
                    with patch("bridge_capabilities._send_text_then_enter") as send_text:
                        with self.assertRaisesRegex(CapabilityError, "not verified"):
                            desktop_action({"action": "type_text_and_enter", "text": "EVA focus test"}, auto_approve=True)
        send_text.assert_not_called()




class ExistingThreadContinuationActionTests(unittest.TestCase):
    def test_legacy_type_text_action_keeps_its_existing_result_shape(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 1444488
            def IsWindow(self, hwnd):
                return hwnd == 1444488
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "ChatGPT - Google Chrome"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._focus_active_chatgpt_composer", return_value={
                    "composer_focused": True,
                    "composer_name": "Message ChatGPT",
                    "url_host": "chatgpt.com",
                }):
                    with patch("bridge_capabilities._send_text_then_enter", return_value=(18, 2)):
                        result = desktop_action({
                            "action": "type_text_and_enter",
                            "text": "Legacy behavior check.",
                        }, auto_approve=True)

        self.assertTrue(result["enter_sent_after_text"])
        self.assertNotIn("thread_id", result)
        self.assertNotIn("same_thread", result)


    def test_continue_action_rejects_invalid_expected_thread_id_before_approval(self):
        import ctypes
        from types import SimpleNamespace

        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=object()), create=True):
                with self.assertRaisesRegex(CapabilityError, "expected_chatgpt_thread_id_invalid"):
                    desktop_action({
                        "action": "continue_existing_chatgpt_thread_and_send",
                        "text": "Nastavi postojeći razgovor.",
                        "expected_thread_id": "not-a-thread-id",
                    }, auto_approve=True)

    def test_continue_action_reuses_active_thread_without_open_or_cleanup(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 1444488
            def IsWindow(self, hwnd):
                return hwnd == 1444488
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "ChatGPT - Google Chrome"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        thread_id = "0123456789abcdef0123456789abcdef"
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._focus_active_chatgpt_composer", return_value={
                    "composer_focused": True,
                    "composer_name": "Message ChatGPT",
                    "url_host": "chatgpt.com",
                    "thread_id": thread_id,
                }) as focus:
                    with patch("bridge_capabilities._send_text_then_enter", return_value=(18, 2)) as send:
                        with patch("bridge_capabilities._open_new_chatgpt_window") as open_window:
                            result = desktop_action({
                                "action": "continue_existing_chatgpt_thread_and_send",
                                "text": "Nastavi postojeći razgovor.",
                                "expected_thread_id": thread_id,
                            }, auto_approve=True)

        focus.assert_called_once_with(
            1444488, require_existing_thread=True, expected_thread_id=thread_id
        )
        send.assert_called_once()
        self.assertEqual(send.call_args.args[1], "Nastavi postojeći razgovor.")
        self.assertEqual(send.call_args.args[-1], 1444488)
        open_window.assert_not_called()
        import inspect
        self.assertNotIn("_close_previous_chatgpt_window", inspect.getsource(desktop_action))
        self.assertTrue(result["same_thread"])
        self.assertEqual(result["thread_id"], thread_id)
        self.assertTrue(result["enter_sent_after_text"])
        self.assertNotIn("window_cleanup_success", result)

    def test_continue_action_does_not_send_when_thread_cannot_be_verified(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 1444488
            def IsWindow(self, hwnd):
                return hwnd == 1444488
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "ChatGPT - Google Chrome"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._focus_active_chatgpt_composer", side_effect=CapabilityError("thread route not verified")):
                    with patch("bridge_capabilities._send_text_then_enter") as send:
                        with self.assertRaisesRegex(CapabilityError, "thread route not verified"):
                            desktop_action({
                                "action": "continue_existing_chatgpt_thread_and_send",
                                "text": "Nastavi postojeći razgovor.",
                                "expected_thread_id": "0123456789abcdef0123456789abcdef",
                            }, auto_approve=True)
        send.assert_not_called()


class NewChatGPTWindowActionTests(unittest.TestCase):
    def test_new_window_paste_reuses_clipboard_delay_and_enter_sequence(self):
        import base64
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _paste_text_then_enter

        value = "EVA test: novi prozor, tekst i Enter."
        payload = {
            "target_hwnd": 1444488,
            "pasted": True,
            "enter_sent_after_paste": True,
        }
        completed = SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
                result = _paste_text_then_enter(value, 1444488)

        script = run.call_args.args[0][-1]
        self.assertIn("$shell.SendKeys('^v')", script)
        self.assertIn("Start-Sleep -Milliseconds 700", script)
        self.assertIn("$shell.SendKeys('{ENTER}')", script)
        self.assertIn(base64.b64encode(value.encode("utf-8")).decode("ascii"), script)
        self.assertLess(script.index("$shell.SendKeys('^v')"), script.index("Start-Sleep -Milliseconds 700"))
        self.assertLess(script.index("Start-Sleep -Milliseconds 700"), script.index("$shell.SendKeys('{ENTER}')"))
        self.assertEqual(result, (len(value.encode("utf-16-le")) // 2, 2))


    def test_new_window_action_uses_existing_verified_text_and_enter_sequence(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 1444488
            def IsWindow(self, hwnd):
                return hwnd == 1444488
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "ChatGPT - Google Chrome"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._open_new_chatgpt_window", return_value=1444488) as open_window:
                    with patch("bridge_capabilities._focus_active_chatgpt_composer", return_value={
                        "composer_focused": True, "composer_name": "Message ChatGPT", "url_host": "chatgpt.com"
                    }) as focus:
                        with patch("bridge_capabilities._paste_text_then_enter", return_value=(18, 2)) as send:
                            result = desktop_action({
                                "action": "open_new_chatgpt_window_and_send",
                                "text": "EVA test: novi prozor, tekst i Enter."
                            }, auto_approve=True)

        open_window.assert_called_once_with()
        focus.assert_called_once_with(1444488, launched_chatgpt_url=True)
        send.assert_called_once()
        self.assertEqual(send.call_args.args[0], "EVA test: novi prozor, tekst i Enter.")
        self.assertEqual(send.call_args.args[-1], 1444488)
        self.assertTrue(result["enter_sent_after_text"])
        self.assertTrue(result["composer_focused"])
        self.assertEqual(result["target_hwnd"], 1444488)

    def test_new_window_action_does_not_send_if_new_window_is_not_foreground(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 777
            def IsWindow(self, hwnd):
                return True
            def GetWindowTextW(self, hwnd, buffer, length):
                buffer.value = "Other window"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities._open_new_chatgpt_window", return_value=1444488):
                    with patch("bridge_capabilities._focus_active_chatgpt_composer") as focus:
                        with patch("bridge_capabilities._paste_text_then_enter") as send:
                            with self.assertRaisesRegex(CapabilityError, "new_chatgpt_window_not_foreground"):
                                desktop_action({
                                    "action": "open_new_chatgpt_window_and_send",
                                    "text": "EVA foreground safety test"
                                }, auto_approve=True)
        focus.assert_not_called()
        send.assert_not_called()



    def test_open_new_window_launches_fixed_chatgpt_url_in_new_window_mode(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _open_new_chatgpt_window

        completed = SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"hwnd": 1444488, "pid": 5000, "title": "ChatGPT - Google Chrome", "foreground": True}),
            stderr=""
        )
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
                hwnd = _open_new_chatgpt_window()

        self.assertEqual(hwnd, 1444488)
        script = run.call_args.args[0][-1]
        self.assertIn("--new-window", script)
        self.assertIn("https://chatgpt.com/", script)
        self.assertIn("Get-ChromeWindows", script)
        self.assertIn("ChatGPT", script)
        self.assertIn("NEW_CHATGPT_WINDOW_TITLE_NOT_DETECTED_WITHIN_45_SECONDS", script)
        self.assertIn("Start-Sleep -Seconds 5", script)
        self.assertIn("SetForegroundWindow", script)
        self.assertEqual(run.call_args.kwargs["timeout"], 65)


    def test_open_new_window_rejects_non_chatgpt_title_even_with_valid_hwnd(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _open_new_chatgpt_window

        completed = SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"hwnd": 1444488, "pid": 5000, "title": "New Tab - Google Chrome", "foreground": True}),
            stderr=""
        )
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"):
            with patch("bridge_capabilities.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(CapabilityError, "new_chatgpt_window_invalid_result"):
                    _open_new_chatgpt_window()


class ExistingThreadUIAFocusTests(unittest.TestCase):
    THREAD_ID = "0123456789abcdef0123456789abcdef"

    def _focus(self, payload, expected_thread_id=None, returncode=0, stderr=""):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer
        completed = SimpleNamespace(
            returncode=returncode, stdout=json.dumps(payload), stderr=stderr
        )
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"), \\
             patch("bridge_capabilities.subprocess.run", return_value=completed) as run:
            result = _focus_active_chatgpt_composer(
                1444488, require_existing_thread=True,
                expected_thread_id=expected_thread_id or self.THREAD_ID,
            )
        return result, run

    def test_existing_thread_route_and_expected_id_are_checked_in_uia_script(self):
        payload = {
            "window_handle": 1444488, "composer_focused": True,
            "thread_id": self.THREAD_ID, "url_host": "chatgpt.com",
            "composer_name": "Message", "composer_automation_id": "prompt-textarea",
        }
        result, run = self._focus(payload)
        script = run.call_args.args[0][-1]
        self.assertEqual(result["thread_id"], self.THREAD_ID)
        self.assertIn("$requireExistingThread = $true", script)
        self.assertIn(self.THREAD_ID, script)
        self.assertIn("^/c/([A-Za-z0-9_-]{16,80})/?$", script)
        self.assertIn("ACTIVE_CHATGPT_THREAD_CHANGED_DURING_FOCUS", script)

    def test_mismatched_observed_thread_is_rejected(self):
        payload = {
            "window_handle": 1444488, "composer_focused": True,
            "thread_id": "f" * 32, "url_host": "chatgpt.com",
        }
        with self.assertRaisesRegex(CapabilityError, "active_chatgpt_thread_id_mismatch"):
            self._focus(payload)

    def test_changed_window_handle_is_rejected(self):
        payload = {
            "window_handle": 1444499, "composer_focused": True,
            "thread_id": self.THREAD_ID, "url_host": "chatgpt.com",
        }
        with self.assertRaisesRegex(CapabilityError, "active_chatgpt_uia_target_mismatch"):
            self._focus(payload)

    def test_invalid_expected_thread_id_is_rejected_before_powershell(self):
        from bridge_capabilities import _focus_active_chatgpt_composer
        with patch("bridge_capabilities.shutil.which") as which:
            with self.assertRaisesRegex(CapabilityError, "expected_chatgpt_thread_id_invalid"):
                _focus_active_chatgpt_composer(
                    1444488, require_existing_thread=True, expected_thread_id="bad id"
                )
        which.assert_not_called()

    def test_unverified_conversation_route_fails_closed(self):
        import json
        from types import SimpleNamespace
        from bridge_capabilities import _focus_active_chatgpt_composer
        completed = SimpleNamespace(
            returncode=1, stdout="", stderr="ACTIVE_CHATGPT_THREAD_ROUTE_NOT_VERIFIED"
        )
        with patch("bridge_capabilities.shutil.which", return_value="powershell.exe"), \\
             patch("bridge_capabilities.subprocess.run", return_value=completed):
            with self.assertRaisesRegex(CapabilityError, "ACTIVE_CHATGPT_THREAD_ROUTE_NOT_VERIFIED"):
                _focus_active_chatgpt_composer(
                    1444488, require_existing_thread=True,
                    expected_thread_id=self.THREAD_ID,
                )

if __name__ == "__main__":
    unittest.main()
