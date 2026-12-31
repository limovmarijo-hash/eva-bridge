        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


    def test_reset_snapshot_remains_evidence_between_overlapping_gap_contexts(self):
        # The reset is chronological evidence in both overlapping windows,
        # but must not be counted as a third non-reset gap.
        messages = [
            book_message("snapshot", 1000, 1000, 100, 10,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1100, 1100, 103, 13,
                         [["100", "1"]], [["101", "1"]]),
            book_message("snapshot", 1200, 1200, 1, 17,
                         [["99", "1"]], [["100", "1"]]),
            book_message("snapshot", 1300, 1300, 4, 20,
                         [["99", "1"]], [["100", "1"]]),
        ]
        for update_id in range(5, 10):
            messages.append(book_message(
                "delta", 1300 + (update_id - 4) * 100,
                1300 + (update_id - 4) * 100,
                update_id, update_id + 10, [], [],
            ))

        report = match_trade_book_streams(
            io.StringIO("timestamp,symbol,side,size,price,trdMatchID\\n"),
            [json.dumps(item) for item in messages],
            depth=1,
        )
        book = report["book"]
        contexts = book["snapshot_update_id_gap_contexts"]

        self.assertEqual(book["snapshot_update_id_gap_events"], 2)
        self.assertEqual(book["snapshot_update_ids_skipped"], 4)
        self.assertEqual(book["reset_snapshots"], 1)
        self.assertEqual(len(contexts), 2)
        self.assertEqual(contexts[0]["snapshot_event"]["update_id"], 103)
        self.assertEqual(contexts[1]["snapshot_event"]["update_id"], 4)
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[0]["following_events"]],
            [("snapshot", 1), ("snapshot", 4), ("delta", 5),
             ("delta", 6), ("delta", 7)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["previous_events"]],
            [("snapshot", 100), ("snapshot", 103), ("snapshot", 1)],
        )
        self.assertEqual(
            [(event["type"], event["update_id"]) for event in contexts[1]["following_events"]],
            [("delta", 5), ("delta", 6), ("delta", 7),
             ("delta", 8), ("delta", 9)],
        )
        self.assertEqual(report["overall_status"], "REVIEW_REQUIRED")


if __name__ == "__main__":
    unittest.main()
