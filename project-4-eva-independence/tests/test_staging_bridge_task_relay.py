            self.assertEqual(self.git.reads, [request_path])


    def test_non_object_and_nonfinite_stored_requests_block_result_branch_read(self):
        request_path = ("requests-v2", f"tasks/{self.task_id}.json")
        # Each payload is valid JSON syntax or a JSON numeric edge case, but
        # none is a valid stored task object under the relay's strict decoder.
        for raw in ("[]", "null", '{"x": NaN}', '{"x": 1e999}'):
            with self.subTest(raw=raw):
                self.git.reads.clear()
                self.git.files[request_path] = raw
                with self.assertRaisesRegex(RelayProtocolError, "stored_task_invalid"):
                    self.relay.get_status(self.task_id)
                self.assertEqual(self.git.reads, [request_path])


if __name__ == "__main__":
    unittest.main()
