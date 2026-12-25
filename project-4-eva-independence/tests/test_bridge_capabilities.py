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
                (root / "link").symlink_to(outside, target_is_directory=True)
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


    def test_active_window_title_export_requires_local_approval(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 123

            def GetWindowTextW(self, hwnd, buffer, size):
                buffer.value = "Private-contract.docx — Word"
                return len(buffer.value)

        fake_user32 = FakeUser32()
        with patch("bridge_capabilities.os.name", "nt"):
            with patch("ctypes.windll", SimpleNamespace(user32=fake_user32), create=True):
                with patch("bridge_capabilities.request_local_approval", return_value=False) as approval:
                    with self.assertRaisesRegex(CapabilityError, "local_approval_denied_or_unavailable"):
                        desktop_action({"action": "inspect_active_window"})
                    approval.assert_called_once()
                    self.assertIn("Private-contract.docx", approval.call_args.args[1])

    def test_active_window_title_is_returned_only_after_approval(self):
        import ctypes
        from types import SimpleNamespace

        class FakeUser32:
            def GetForegroundWindow(self):
                return 123

            def GetWindowTextW(self, hwnd, buffer, size):
                buffer.value = "ChatGPT"
                return len(buffer.value)

        with patch("bridge_capabilities.os.name", "nt"):
            with patch("ctypes.windll", SimpleNamespace(user32=FakeUser32()), create=True):
                with patch("bridge_capabilities.request_local_approval", return_value=True) as approval:
                    result = desktop_action({"action": "inspect_active_window"})
                    self.assertEqual(result["active_window"], "ChatGPT")
                    approval.assert_called_once()



if __name__ == "__main__":
    unittest.main()
