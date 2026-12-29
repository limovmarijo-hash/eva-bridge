"""Windows prototype: publish a complete response receipt by handle and reopen it."""
import ctypes
import hashlib
import json
import os
import sys
import tempfile
import unittest
from ctypes import wintypes


class DirectHandleReceiptRoundTripTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows handle-rename prototype")
    def test_collision_failure_recovery_handle_close_and_receipt_round_trip(self):
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL
        set_file_information = kernel32.SetFileInformationByHandle
        set_file_information.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
        ]
        set_file_information.restype = wintypes.BOOL

        delete_access = 0x00010000
        share_all = 0x00000001 | 0x00000002 | 0x00000004
        open_existing = 3
        file_attribute_normal = 0x00000080
        invalid_handle = ctypes.c_void_p(-1).value

        event_id = "a" * 32
        response_text = "Project 4 receipt round-trip: hrvatski tekst čćžšđ"
        receipt = {
            "event_id": event_id,
            "thread_id": "b" * 32,
            "response_text": response_text,
            "response_sha256": hashlib.sha256(response_text.encode("utf-8")).hexdigest(),
            "recorded_at": "2026-12-29T15:00:00Z",
            "response_received_at": "2026-12-29T15:01:00Z",
            "status": "confirmed",
        }
        payload = (json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")

        for info_class in (3, 22):
            with self.subTest(file_information_class=info_class):
                with tempfile.TemporaryDirectory() as directory:
                    temporary_path = os.path.join(directory, "private.tmp")
                    published_path = os.path.join(directory, "response.json")
                    collision_bytes = b'{"writer":"pre-existing"}'
                    with open(temporary_path, "wb") as stream:
                        stream.write(payload)
                        stream.flush()
                        os.fsync(stream.fileno())
                    with open(published_path, "wb") as stream:
                        stream.write(collision_bytes)

                    def open_source():
                        value = create_file(
                            temporary_path, delete_access, share_all, None,
                            open_existing, file_attribute_normal, None,
                        )
                        self.assertNotEqual(value, invalid_handle,
                                            f"CreateFileW failed: {ctypes.get_last_error()}")
                        return value

                    def rename_info():
                        encoded_name = published_path.encode("utf-16-le")
                        if info_class == 3:
                            class FileRenameInfo(ctypes.Structure):
                                _fields_ = [
                                    ("ReplaceIfExists", wintypes.BOOLEAN),
                                    ("RootDirectory", wintypes.HANDLE),
                                    ("FileNameLength", wintypes.DWORD),
                                    ("FileName", wintypes.WCHAR * (len(published_path) + 1)),
                                ]
                            return FileRenameInfo(False, None, len(encoded_name), published_path)

                        class FileRenameInfoEx(ctypes.Structure):
                            _fields_ = [
                                ("Flags", wintypes.DWORD),
                                ("RootDirectory", wintypes.HANDLE),
                                ("FileNameLength", wintypes.DWORD),
                                ("FileName", wintypes.WCHAR * (len(published_path) + 1)),
                            ]
                        return FileRenameInfoEx(0, None, len(encoded_name), published_path)

                    handle = open_source()
                    try:
                        collision = rename_info()
                        succeeded = set_file_information(
                            handle, info_class, ctypes.byref(collision), ctypes.sizeof(collision)
                        )
                        self.assertFalse(succeeded, "no-replace rename must reject occupied target")
                    finally:
                        self.assertTrue(close_handle(handle), "source handle must close after collision")

                    with open(published_path, "rb") as stream:
                        self.assertEqual(stream.read(), collision_bytes)
                    with open(temporary_path, "rb") as stream:
                        self.assertEqual(stream.read(), payload)

                    # Recover from the expected collision, then retry with a fresh handle.
                    os.unlink(published_path)
                    handle = open_source()
                    try:
                        publish = rename_info()
                        succeeded = set_file_information(
                            handle, info_class, ctypes.byref(publish), ctypes.sizeof(publish)
                        )
                        self.assertTrue(
                            succeeded,
                            "retry after collision failed: "
                            f"class={info_class}, error={ctypes.get_last_error()}",
                        )
                    finally:
                        self.assertTrue(close_handle(handle), "published source handle must close")

                    self.assertFalse(os.path.exists(temporary_path))
                    with open(published_path, "r", encoding="utf-8") as stream:
                        recovered = json.load(stream)
                    self.assertEqual(recovered, receipt)
                    self.assertEqual(
                        hashlib.sha256(recovered["response_text"].encode("utf-8")).hexdigest(),
                        recovered["response_sha256"],
                    )


if __name__ == "__main__":
    unittest.main()
