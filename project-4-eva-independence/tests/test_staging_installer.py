import hashlib
import re
import unittest
from pathlib import Path


class StagingInstallerIntegrityTests(unittest.TestCase):
    def test_pinned_source_blob_hashes_match_agent_files(self):
        project_root = Path(__file__).resolve().parents[1]
        installer = (project_root / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        for filename in ("eva_local_bridge.py", "bridge_capabilities.py"):
            with self.subTest(filename=filename):
                match = re.search(
                    rf'Name = "{re.escape(filename)}"; BlobSha = "([a-f0-9]{{40}})"',
                    installer,
                )
                self.assertIsNotNone(match)
                data = (project_root / filename).read_bytes()
                blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
                actual = hashlib.sha1(blob).hexdigest()
                self.assertEqual(actual, match.group(1))


    def test_partial_installation_is_cleaned_up_for_safe_retry(self):
        installer = (Path(__file__).resolve().parents[1] / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        self.assertIn("$CreatedBase = $false", installer)
        self.assertIn("$TaskRegistered = $false", installer)
        self.assertIn("$CreatedBase = $true", installer)
        self.assertIn("if ($TaskRegistered)", installer)
        self.assertIn("Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false", installer)
        self.assertIn("Remove-Item -LiteralPath $Base -Recurse -Force", installer)
        self.assertLess(installer.index("if (Get-ScheduledTask -TaskName $TaskName"), installer.index("New-Item -ItemType Directory -Path $Base"))


    def test_staging_consumer_installer_isolated_and_hash_pinned(self):
        repo_root = Path(__file__).resolve().parents[2]
        installer = (repo_root / "Install-EVA-GPT-Handoff-Staging.ps1").read_text(encoding="utf-8")
        self.assertIn('result_branch = "results-v2"', installer)
        self.assertIn('credential fill', installer)
        self.assertIn('$RepoInfo.private -ne $true', installer)
        self.assertIn('EVA - GPT Handoff Consumer (Staging)', installer)
        self.assertNotIn('gh.exe', installer)
        self.assertNotIn('LocalBridge\\bridge-config.json', installer)
        for filename in ("gpt_activation_consumer.py", "eva_local_bridge.py", "bridge_capabilities.py"):
            with self.subTest(filename=filename):
                match = re.search(
                    rf'Name = "{re.escape(filename)}"; BlobSha = "([a-f0-9]{{40}})"',
                    installer,
                )
                self.assertIsNotNone(match)
                data = (repo_root / "project-4-eva-independence" / filename).read_bytes()
                blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
                self.assertEqual(hashlib.sha1(blob).hexdigest(), match.group(1))


    def test_staging_consumer_pins_marker_guard_launcher(self):
        repo_root = Path(__file__).resolve().parents[2]
        installer = (repo_root / "Install-EVA-GPT-Handoff-Staging.ps1").read_text(encoding="utf-8")
        match = re.search(
            r'Name = "Start-Eva-HandoffActivation.ps1"; BlobSha = "([a-f0-9]{40})"',
            installer,
        )
        self.assertIsNotNone(match)
        data = (repo_root / "Start-Eva-HandoffActivation.ps1").read_bytes()
        blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        self.assertEqual(hashlib.sha1(blob).hexdigest(), match.group(1))
        launcher = data.decode("utf-8")
        self.assertIn("Get-CorrelatedResponseText", launcher)
        self.assertIn("$ResponseBeginAt", launcher)

    def test_staging_hotfix_updater_is_isolated_and_hash_pinned(self):
        repo_root = Path(__file__).resolve().parents[2]
        updater = (repo_root / "Update-EVA-GPT-Handoff-Staging.ps1").read_text(encoding="utf-8")
        self.assertIn("EVA\\\\GPT-Handoff-Staging", updater)
        self.assertIn("EVA - GPT Handoff Consumer (Staging)", updater)
        self.assertIn("result_branch -ne 'results-v2'", updater)
        self.assertIn("Stop-ScheduledTask -TaskName $TaskName", updater)
        self.assertIn("EVA_GPT_HANDOFF_STAGING_HOTFIX_INSTALLED", updater)
        self.assertNotIn("EVA Local Bridge", updater)
        self.assertNotIn("EVA - ChatGPT automatic activation", updater)
        self.assertNotIn("Register-ScheduledTask", updater)
        for filename, relative in (
            ("gpt_activation_consumer.py", "project-4-eva-independence/gpt_activation_consumer.py"),
            ("Start-Eva-HandoffActivation.ps1", "Start-Eva-HandoffActivation.ps1"),
        ):
            with self.subTest(filename=filename):
                match = re.search(
                    rf"Name = '{re.escape(filename)}'.*?BlobSha = '([a-f0-9]{{40}})'",
                    updater,
                    re.S,
                )
                self.assertIsNotNone(match)
                data = (repo_root / relative).read_bytes()
                blob = b"blob " + str(len(data)).encode("ascii") + b"\\0" + data
                self.assertEqual(hashlib.sha1(blob).hexdigest(), match.group(1))

    def test_bridge_staging_installer_uses_git_credentials_without_gh_cli(self):
        installer = (Path(__file__).resolve().parents[1] / "Install-EVA-Local-Bridge-Staging.ps1").read_text(encoding="utf-8")
        self.assertIn('credential fill', installer)
        self.assertIn('$RepoInfo.private -ne $true', installer)
        self.assertIn('limovmarijo-hash/eva-local-bridge', installer)
        self.assertNotIn('gh.exe', installer)
        self.assertNotIn('$GhCommand', installer)


if __name__ == "__main__":
    unittest.main()
