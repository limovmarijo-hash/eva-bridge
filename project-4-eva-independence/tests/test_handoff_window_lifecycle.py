"""Regression checks for the handoff launcher's managed-window lifecycle.

The Windows CI job separately parses the PowerShell source with both pwsh and
Windows PowerShell 5.1. These checks protect the safety boundary in portable CI.
"""
from pathlib import Path
import unittest


LAUNCHER = Path(__file__).resolve().parents[2] / "Start-Eva-HandoffActivation.ps1"


class HandoffWindowLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = LAUNCHER.read_text(encoding="utf-8")

    def test_window_state_is_saved_only_after_correlated_response_is_written(self):
        response_write = self.source.index(
            "Move-Item -LiteralPath $TemporaryResponse -Destination $ResponseFile"
        )
        state_write = self.source.index(
            "Move-Item -LiteralPath $TemporaryState -Destination $StatePath -Force"
        )
        self.assertLess(response_write, state_write)
        self.assertIn("EVA_GPT_HANDOFF_RESPONSE_RECEIVED", self.source[state_write:])

    def test_cleanup_targets_only_the_previously_recorded_window(self):
        required_guards = (
            "GPT-Handoff-OwnedWindow.json",
            "[EvaHandoffWin32]::IsWindow($OldHandle)",
            "[EvaHandoffWin32]::IsWindowVisible($OldHandle)",
            "$ActualProcessId -eq [uint32]$PreviousWindow.process_id",
            "$OldClass.ToString() -eq 'Chrome_WidgetWin_1'",
            "$OldTitle.ToString() -match 'ChatGPT'",
            "$OldPageText.Contains($OldBeginMarker)",
            "$OldPageText.Contains($OldEndMarker)",
            "$HasCompletedPreviousResponse",
            "[EvaHandoffWin32]::PostMessage($OldHandle, [uint32]0x0010",
        )
        for guard in required_guards:
            with self.subTest(guard=guard):
                self.assertIn(guard, self.source)

    def test_cleanup_is_graceful_and_never_kills_chrome_processes(self):
        self.assertNotIn(".Kill(", self.source)
        self.assertNotIn("Stop-Process", self.source)
        self.assertNotIn("Get-Process chrome |", self.source)
        self.assertIn("EVA_PREVIOUS_MANAGED_WINDOW_CLOSE_REQUESTED", self.source)

    def test_pending_or_unverified_responses_do_not_trigger_window_cleanup(self):
        pending = self.source.index("EVA_GPT_HANDOFF_RESPONSE_PENDING")
        state_write = self.source.index(
            "Move-Item -LiteralPath $TemporaryState -Destination $StatePath -Force"
        )
        self.assertLess(pending, state_write)

    def test_window_cleanup_is_opt_in_and_best_effort(self):
        marker = self.source.index("# Managed-window cleanup is opt-in")
        try_at = self.source.index("try {", marker)
        gate_at = self.source.index("if ($env:EVA_ENABLE_MANAGED_WINDOW_CLOSE -eq '1')", marker)
        catch_at = self.source.index("} catch {", gate_at)
        success_at = self.source.index("Write-Output 'EVA_GPT_HANDOFF_RESPONSE_RECEIVED'")
        self.assertLess(marker, try_at)
        self.assertLess(try_at, gate_at)
        self.assertLess(gate_at, catch_at)
        self.assertLess(catch_at, success_at)
        self.assertIn("preserving successful handoff", self.source[catch_at:success_at])


if __name__ == "__main__":
    unittest.main()
