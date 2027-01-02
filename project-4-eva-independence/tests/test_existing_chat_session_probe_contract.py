"""Static safety contract for the read-only existing-session UIA probe.

These checks guard source-level boundaries; runtime URI behavior is covered by
Test-EvaChatRouteClassifier.ps1 under Windows PowerShell 5.1 and PowerShell 7.
"""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "Inspect-EvaExistingChatSession.ps1"
HELPER = ROOT / "Eva-ChatRouteClassifier.ps1"

def _evaluate_inventory_truncation_expression(
    expression: str,
    discovered_variable: str,
    retained_variable: str,
    *,
    enumeration_truncated: bool,
    discovered: int,
    retained: int,
) -> bool:
    """Evaluate the exact supported PowerShell inventory predicate safely.

    The source expression is first constrained to the one reviewed grammar;
    the truth table is then evaluated without eval or executing PowerShell.
    """
    pattern = (
        r"\$enumerationTruncated -or \$"
        + re.escape(discovered_variable)
        + r" -gt \$"
        + re.escape(retained_variable)
        + r"\.Count"
    )
    if re.fullmatch(pattern, expression) is None:
        raise AssertionError(f"Unexpected inventory truncation expression: {expression!r}")
    return bool(enumeration_truncated) or discovered > retained

def _extract_assignment_expression(source: str, assignment: str) -> str:
    """Extract one balanced PowerShell assignment, honoring strings and comments."""
    assignment_start = source.index(assignment)
    opening = source.index("(", assignment_start)
    depth = 0
    quote = None
    block_comment_depth = 0
    index = opening
    while index < len(source):
        char = source[index]
        if quote:
            if quote == '"' and char == "`":
                # PowerShell uses the backtick to escape characters in double quotes.
                index += 2
                continue
            if quote == "'" and char == "'" and index + 1 < len(source) and source[index + 1] == "'":
                # PowerShell single-quoted strings escape a quote by doubling it.
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if block_comment_depth:
            if source.startswith("<#", index):
                block_comment_depth += 1
                index += 2
                continue
            if source.startswith("#>", index):
                block_comment_depth -= 1
                index += 2
                continue
            index += 1
            continue
        # PowerShell here-strings begin with @\" or @' followed by a newline.
        # Their bodies may contain quotes, parentheses and comment markers;
        # only a matching quote-at sign at the start of a line terminates them.
        if source.startswith('@"', index) or source.startswith("@'", index):
            marker = source[index + 1]
            opening_newline = source.find("\n", index + 2)
            if opening_newline < 0:
                raise AssertionError(f"Unclosed here-string for {assignment}")
            if source[index + 2:opening_newline].strip():
                raise AssertionError(f"Invalid here-string opener for {assignment}")
            terminator = "\n" + marker + "@"
            closing = source.find(terminator, opening_newline + 1)
            if closing < 0:
                raise AssertionError(f"Unclosed here-string for {assignment}")
            index = closing + len(terminator)
            continue
        if source.startswith("<#", index):
            block_comment_depth = 1
            index += 2
            continue
        if char == "#":
            newline = source.find("\n", index)
            index = len(source) if newline < 0 else newline + 1
            continue
        if char == "`":
            index += 2
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
        index += 1
    raise AssertionError(f"Unclosed expression for {assignment}")


class ExistingChatSessionProbeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")
        cls.helper = HELPER.read_text(encoding="utf-8")

    def test_inventory_has_a_global_node_budget_and_bounded_output(self):
        self.assertIn("$enumerationNodeLimit = 2000", self.source)
        self.assertIn("$enumerationNodesDiscovered = 0", self.source)
        self.assertIn("$enumerationNodesVisited -lt $enumerationNodeLimit", self.source)
        self.assertIn("enumeration_nodes_discovered = $enumerationNodesDiscovered", self.source)
        self.assertIn("$editControls.Count -lt 40", self.source)
        self.assertIn("$documents.Count -lt 20", self.source)
        self.assertIn("enumeration_truncated = $enumerationTruncated", self.source)

    def test_discovery_budget_counts_visited_and_pending_nodes_together(self):
        self.assertIn("    $pending.Push($root)\n    $enumerationNodesDiscovered = 1", self.source)
        self.assertIn("if ($enumerationNodesDiscovered -ge $enumerationNodeLimit)", self.source)
        self.assertIn("            $pending.Push($child)\n            $enumerationNodesDiscovered++", self.source)
        self.assertNotIn("$pending.Count -ge $enumerationNodeLimit", self.source)
        self.assertIn("if ($pending.Count -gt 0)", self.source)

    def test_inventory_uses_bounded_tree_walker_not_findall(self):
        self.assertIn("TreeWalker]::ControlViewWalker", self.source)
        self.assertIn("$walker.GetFirstChild($element)", self.source)
        self.assertIn("$walker.GetNextSibling($child)", self.source)
        self.assertNotIn(".FindAll(", self.source)

    def test_truncated_enumeration_fails_closed_for_thread_candidate(self):
        self.assertIn("if ($enumerationTruncated)", self.source)
        self.assertIn('$routeClass = "uia_enumeration_truncated"', self.source)
        self.assertIn("} elseif ($omniboxes.Count -eq 1)", self.source)

    def test_tree_walker_provider_errors_fail_closed(self):
        self.assertGreaterEqual(self.source.count("$enumerationTruncated = $true"), 4)

    def test_sibling_navigation_provider_errors_fail_closed(self):
        expected_catch_path = (
            "            try {\n"
            "                $child = $walker.GetNextSibling($child)\n"
            "            } catch {\n"
            "                # An incomplete sibling chain is not a complete inventory.\n"
            "                # Fail closed so no conversation candidate can be emitted.\n"
            "                $enumerationTruncated = $true\n"
            "                $child = $null\n"
            "            }"
        )
        self.assertIn(expected_catch_path, self.source)

    def test_document_and_edit_control_inventory_include_owning_process_id(self):
        # UIA may expose Chrome renderer-owned controls beneath the browser
        # window. Preserve each element's PID instead of assuming every child
        # belongs to the top-level Chrome process.
        for control_type in ("Edit", "Document"):
            with self.subTest(control_type=control_type):
                block_start = self.source.index(f'control_type = "{control_type}"')
                block_end = self.source.index("}", block_start)
                block = self.source[block_start:block_end]
                self.assertIn("process_id = [int]$current.ProcessId", block)

    def test_foreground_process_instance_start_time_is_serialized_once(self):
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        self.assertEqual(
            output.count("foreground_process_start_time_utc = $processStartTimeUtc"),
            1,
        )
        self.assertIn("$processStartTimeUtc = $process.StartTime.ToUniversalTime().ToString(\"o\")", self.source)


    def test_new_process_provenance_is_observational_not_identity_or_send_authority(self):
        # Child-control PIDs and the foreground start time improve diagnostics;
        # they must not promote a URL candidate into verified identity or send permission.
        for control_type in ("Edit", "Document"):
            with self.subTest(control_type=control_type):
                block_start = self.source.index(f'control_type = "{control_type}"')
                block_end = self.source.index("}", block_start)
                block = self.source[block_start:block_end]
                self.assertEqual(
                    block.count("process_id = [int]$current.ProcessId"), 1
                )
                self.assertNotIn("$ownerPid", block)
                self.assertNotIn("thread_identity_verified", block)
                self.assertNotIn("send_authorized", block)

        self.assertIn(
            "elseif ([int]$current.ProcessId -eq [int]$ownerPid)",
            self.source,
        )
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        for field, literal in (
            ("thread_id_candidate_is_trusted", "$false"),
            ("thread_identity_verified", "$false"),
            ("send_authorized", "$false"),
            ("read_only", "$true"),
        ):
            with self.subTest(field=field):
                self.assertEqual(
                    len(re.findall(
                        rf"(?m)^[ \t]*{field}[ \t]*=[ \t]*{re.escape(literal)}[ \t\r]*$",
                        output,
                    )),
                    1,
                )
        self.assertEqual(
            output.count("foreground_process_start_time_utc = $processStartTimeUtc"),
            1,
        )


    def test_foreground_identity_uses_top_level_process_instance_not_child_control_pid(self):
        # UIA child PIDs are diagnostic inventory only. The final window identity
        # decision must remain bound to the HWND owner and captured process instance.
        expression = _extract_assignment_expression(
            self.source, "$foregroundIdentityStable = ("
        )
        self.assertIn("$finalProcess.ProcessName -ieq $process.ProcessName", expression)
        self.assertIn("$finalStartTimeUtc -ceq $processStartTimeUtc", expression)
        self.assertIn("$finalOwnerPid -eq $ownerPid", self.source)
        for child_inventory_token in (
            "$current.ProcessId", "$editControls", "$documents",
            "process_id = [int]$current.ProcessId",
        ):
            self.assertNotIn(child_inventory_token, expression)
        self.assertEqual(
            len(re.findall(
                r"(?m)^\s*process_id = \[int\]\$current\.ProcessId\s*$",
                self.source,
            )),
            2,
        )


    def test_control_ancestry_is_never_promoted_to_foreground_identity(self):
        # Structural parent metadata can help a later human inspection, but it
        # cannot establish the ChatGPT conversation or authorize a send.
        expression = _extract_assignment_expression(
            self.source, "$foregroundIdentityStable = ("
        )
        for ancestry_token in (
            "$ancestry", "parent_path", "parent_path_complete",
            "$currentParent", "$Walker",
        ):
            with self.subTest(token=ancestry_token):
                self.assertNotIn(ancestry_token, expression)

        self.assertIn("$finalProcess.ProcessName -ieq $process.ProcessName", expression)
        self.assertIn("$finalStartTimeUtc -ceq $processStartTimeUtc", expression)
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        for field in (
            "thread_id_candidate_is_trusted = $false",
            "thread_identity_verified = $false",
            "send_authorized = $false",
            "message_sent = $false",
            "read_only = $true",
        ):
            with self.subTest(field=field):
                self.assertEqual(output.count(field), 1)


    def test_control_inventory_records_bounded_parent_structure_without_content(self):
        # A short ancestor path helps identify the composer structurally while
        # keeping the probe read-only and excluding page/composer text.
        self.assertIn("function Get-EvaExistingChatControlAncestry", self.source)
        self.assertIn("[System.Windows.Automation.TreeWalker]$Walker", self.source)
        self.assertIn("[ValidateRange(1, 8)]", self.source)
        self.assertIn("[int]$MaximumDepth = 6", self.source)
        self.assertIn("$depth -lt $MaximumDepth", self.source)
        self.assertIn("$Walker.GetParent($Element)", self.source)
        self.assertIn("$Walker.GetParent($parent)", self.source)
        self.assertIn("control_type = [string]$currentParent.ControlType.ProgrammaticName", self.source)
        self.assertIn("parent_path = @($ancestry.path)", self.source)
        self.assertIn("parent_path_complete = [bool]$ancestry.complete", self.source)
        self.assertEqual(self.source.count("$ancestry = Get-EvaExistingChatControlAncestry"), 2)
        for token in (
            "$currentParent.Name", "$currentParent.Value",
            "$parent.Current.Name", "$parent.Current.Value",
            "TextPattern", "AutomationElement]::NameProperty",
            "AutomationElement]::ValueProperty", "SendKeys", ".SetFocus()",
        ):
            self.assertNotIn(token, self.source)

    def test_parent_ancestry_marks_provider_errors_and_depth_truncation_incomplete(self):
        start = self.source.index("function Get-EvaExistingChatControlAncestry")
        end = self.source.index("\n}\n", start) + len("\n}\n")
        helper = self.source[start:end]

        # A partial or truncated path must never be reported as complete.
        self.assertIn("$complete = $true", helper)
        self.assertEqual(helper.count("$complete = $false"), 3)
        self.assertIn("$Walker.GetParent($Element)", helper)
        self.assertIn("$Walker.GetParent($parent)", helper)
        self.assertIn("while ($complete -and $null -ne $parent -and $depth -lt $MaximumDepth)", helper)
        self.assertIn("if ($null -ne $parent -and $depth -ge $MaximumDepth)", helper)
        self.assertIn("complete = [bool]$complete", helper)

        for marker in (
            "$editControls += [pscustomobject]@{",
            "$documents += [pscustomobject]@{",
        ):
            block_start = self.source.index(marker)
            block_end = self.source.index("\n                }", block_start)
            block = self.source[block_start:block_end]
            self.assertEqual(block.count("parent_path = @($ancestry.path)"), 1)
            self.assertEqual(block.count("parent_path_complete = [bool]$ancestry.complete"), 1)

    def test_ancestor_path_serializes_only_allowlisted_structural_fields(self):
        # Parent ancestry is diagnostic-only. Keep its serialized shape limited
        # to stable structure metadata, never UIA Name/Value or page content.
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]
        record_start = helper.index("$path += [pscustomobject]@{")
        record_end = helper.index("\n            }", record_start)
        record = helper[record_start:record_end]
        fields = re.findall(r"^\s*([a-z_]+)\s*=", record, re.MULTILINE)
        self.assertEqual(fields, [
            "control_type", "process_id", "automation_id",
            "class_name", "framework_id", "native_window_handle", "runtime_id",
        ])
        for forbidden in (
            ".Name", ".Value", "TextPattern", "ValuePattern",
            "SendKeys", "SetFocus",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, record)
        self.assertIn("parent_path = @($ancestry.path)", self.source)
        self.assertIn("parent_path_complete = [bool]$ancestry.complete", self.source)


    def test_ancestry_helper_reads_only_structural_parent_properties(self):
        # The ancestry walk must never inspect UIA names, values, text patterns,
        # or invoke interaction methods; it is structural provenance only.
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]
        properties = re.findall(r"\$currentParent\.([A-Za-z]+)", helper)
        self.assertEqual(properties, [
            "ControlType", "ProcessId", "AutomationId",
            "ClassName", "FrameworkId", "NativeWindowHandle",
        ])
        for forbidden in (
            ".Name", ".Value", "TextPattern", "ValuePattern",
            "GetCurrentPattern", "GetCurrentPropertyValue",
            "SendKeys", "SetFocus",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, helper)
        self.assertIn("$Walker.GetParent($Element)", helper)
        self.assertIn("$Walker.GetParent($parent)", helper)

    def test_edit_records_nearest_document_ancestor_runtime_id_without_trusting_it(self):
        runtime_start = self.source.index("function Get-EvaExistingChatRuntimeId")
        runtime_end = self.source.index("\n}\n", runtime_start) + len("\n}\n")
        runtime_helper = self.source[runtime_start:runtime_end]
        self.assertIn("$Element.GetRuntimeId()", runtime_helper)
        self.assertIn("catch {", runtime_helper)
        self.assertIn("return @()", runtime_helper)
        self.assertIn("# RuntimeId is optional provider metadata, never identity proof.", runtime_helper)

        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]
        self.assertIn("Get-EvaExistingChatRuntimeId -Element $parent", helper)
        self.assertIn("runtime_id = @($parentRuntimeId)", helper)

        edit_start = self.source.index("$editControls += [pscustomobject]@{")
        edit_end = self.source.index("\n                }", edit_start)
        edit = self.source[edit_start:edit_end]
        self.assertIn('$_.control_type -eq "ControlType.Document"', self.source)
        self.assertIn("document_ancestor_runtime_id = @($documentAncestorRuntimeId)", edit)
        self.assertIn("document_ancestor_bound = [bool]$documentAncestorBound", edit)
        self.assertIn("$ancestry.complete", self.source)
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        self.assertIn("thread_id_candidate_is_trusted = $false", output)
        self.assertIn("thread_identity_verified = $false", output)
        self.assertIn("send_authorized = $false", output)

    def test_edit_document_ancestor_must_match_exactly_one_inventoried_document(self):
        # The nearest ancestor RuntimeId must resolve to one enumerated Document
        # from the same UIA process. A capped or globally incomplete inventory
        # cannot prove uniqueness.
        self.assertIn(
            "$documentInventoryTruncated = ($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)",
            self.source,
        )
        self.assertIn("foreach ($edit in $editControls)", self.source)
        self.assertIn("$ancestorRuntimeKey = $ancestorRuntimeId -join \",\"", self.source)
        self.assertIn("$_.process_id -eq [int]$edit.process_id", self.source)
        self.assertIn("(@($_.runtime_id) -join \",\") -ceq $ancestorRuntimeKey", self.source)
        self.assertIn("document_inventory_match_count", self.source)
        self.assertIn("document_inventory_bound", self.source)
        self.assertIn("$documentMatches.Count -eq 1", self.source)
        self.assertIn("-not $documentInventoryTruncated", self.source)
        self.assertIn("document_inventory_truncated = $documentInventoryTruncated", self.source)

        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        for field in (
            "thread_id_candidate_is_trusted = $false",
            "thread_identity_verified = $false",
            "send_authorized = $false",
            "message_sent = $false",
            "read_only = $true",
        ):
            self.assertIn(field, output)

    def test_global_uia_enumeration_truncation_blocks_document_inventory_binding(self):
        # A partial traversal cannot establish uniqueness, even below the
        # separate 20-Document cap. The completeness decision must precede
        # matching and the same fail-closed guard must gate the positive result.
        inventory_guard = "$documentInventoryTruncated = ($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)"
        inventory_check = self.source.index(inventory_guard)
        self.assertLess(self.source.index("if ($pending.Count -gt 0)"), inventory_check)
        self.assertLess(inventory_check, self.source.index("foreach ($edit in $editControls)"))
        # The probe attaches this diagnostic field with Add-Member rather
        # than assigning a PowerShell variable. Inspect the actual property
        # declaration and its value expression, not a nonexistent assignment.
        binding_start = self.source.index("-NotePropertyName document_inventory_bound")
        binding_end = self.source.index(" -Force", binding_start)
        binding = self.source[binding_start:binding_end]
        self.assertIn("-not $documentInventoryTruncated", binding)
        self.assertIn("$documentMatches.Count -eq 1", binding)
        self.assertIn("if ($enumerationTruncated)", self.source)

    def test_control_inventory_exposes_only_bounded_provenance_fields(self):
        for field in (
            "control_type", "automation_id", "class_name", "framework_id",
            "native_window_handle", "runtime_id", "enabled",
            "has_keyboard_focus", "keyboard_focusable", "offscreen",
        ):
            self.assertIn(field, self.source)
        self.assertIn("GetRuntimeId()", self.source)
        self.assertGreaterEqual(self.source.count("$runtimeId = @()"), 2)

    def test_runtime_id_failure_is_nonfatal_and_not_promoted_to_identity(self):
        self.assertGreaterEqual(len(re.findall(r"try\s*\{\s*\$runtimeId\s*=", self.source)), 2)
        self.assertGreaterEqual(len(re.findall(r"catch\s*\{\s*\$runtimeId\s*=\s*@\(\)", self.source)), 2)
        self.assertIn("thread_id_candidate = $threadId", self.source)
        self.assertIn("read_only = $true", self.source)

    def test_probe_does_not_read_page_or_composer_content(self):
        forbidden = (
            "TextPattern", "AutomationElement]::NameProperty",
            "AutomationElement]::ValueProperty", ".Current.Name",
            "SendKeys", "InvokePattern", ".SetFocus()",
        )
        for token in forbidden:
            self.assertNotIn(token, self.source)

    def test_only_omnibox_value_pattern_is_read(self):
        self.assertEqual(self.source.count("ValuePattern]::Pattern"), 1)
        self.assertEqual(self.source.count("ValuePattern]$omniboxes"), 1)
        self.assertIn("$valuePattern.Current.Value", self.source)
        self.assertIn("raw_url_emitted = $false", self.source)
        self.assertIn("message_sent = $false", self.source)
        self.assertIn("focused_control_changed = $false", self.source)
        self.assertIn('Get-EvaChatRouteClassification -Uri $activeUri', self.source)

    def test_foreground_identity_assignment_is_extractable_from_crlf_script(self):
        assignment = "$foregroundIdentityStable = ("
        lf_expression = _extract_assignment_expression(self.source, assignment)
        crlf_source = self.source.replace("\r\n", "\n").replace("\n", "\r\n")
        crlf_expression = _extract_assignment_expression(crlf_source, assignment)

        self.assertEqual(crlf_expression.replace("\r\n", "\n"), lf_expression)
        self.assertIn("$finalProcess.ProcessName -ieq $process.ProcessName", crlf_expression)
        self.assertIn("$finalStartTimeUtc -ceq $processStartTimeUtc", crlf_expression)

    def test_final_foreground_identity_is_conjunctive_under_lf_and_crlf(self):
        assignment = "$foregroundIdentityStable = ("
        lf_expression = _extract_assignment_expression(self.source, assignment)
        crlf_source = self.source.replace("\r\n", "\n").replace("\n", "\r\n")
        crlf_expression = _extract_assignment_expression(crlf_source, assignment)

        self.assertEqual(crlf_expression.replace("\r\n", "\n"), lf_expression)
        for expression in (lf_expression, crlf_expression):
            with self.subTest(line_endings="CRLF" if "\r\n" in expression else "LF"):
                self.assertRegex(
                    expression,
                    r"\$finalProcess\.ProcessName\s+-ieq\s+\$process\.ProcessName"
                    r"\s+-and\s+\$finalStartTimeUtc\s+-ceq\s+\$processStartTimeUtc",
                )
                self.assertNotRegex(expression, r"\s-or\s")

    def test_foreground_identity_fail_closed_output_contract_is_line_ending_invariant(self):
        fail_closed = (
            'if (-not $foregroundIdentityStable) {\n'
            '    # Never associate a route candidate with a window that changed during inspection.\n'
            '    $routeClass = "foreground_window_changed_during_probe"\n'
            '    $conversationHost = $null\n'
            '    $threadId = $null\n'
            '}'
        )
        for line_ending in ("LF", "CRLF"):
            with self.subTest(line_ending=line_ending):
                source = self.source
                if line_ending == "CRLF":
                    source = source.replace("\r\n", "\n").replace("\n", "\r\n")
                normalized = source.replace("\r\n", "\n")
                self.assertIn(fail_closed, normalized)

                fail_closed_end = normalized.index(fail_closed) + len(fail_closed)
                output_start = normalized.index("[pscustomobject]@{\n    schema_version = 3")
                self.assertLess(fail_closed_end, output_start)
                output_contract = normalized[output_start:]
                self.assertIn("foreground_window_identity_stable = $foregroundIdentityStable", output_contract)
                self.assertIn("thread_identity_verified = $false", output_contract)
                self.assertIn("send_authorized = $false", output_contract)
                self.assertIn("read_only = $true", output_contract)

    def test_foreground_window_and_process_are_revalidated_before_candidate_output(self):
        self.assertGreaterEqual(self.source.count("GetForegroundWindow()"), 2)
        self.assertGreaterEqual(self.source.count("GetWindowThreadProcessId("), 2)
        self.assertIn('$process.StartTime.ToUniversalTime().ToString("o")', self.source)
        self.assertIn('$finalProcess.StartTime.ToUniversalTime().ToString("o")', self.source)
        self.assertIn("$finalProcess.ProcessName -ieq $process.ProcessName", self.source)
        self.assertIn("$finalStartTimeUtc -ceq $processStartTimeUtc", self.source)
        self.assertIn('$routeClass = "foreground_window_changed_during_probe"', self.source)
        self.assertIn("$threadId = $null", self.source)
        self.assertIn("foreground_window_still_active = $foregroundIdentityStable", self.source)
        self.assertLess(
            self.source.index("$foregroundIdentityStable = $false"),
            self.source.index("[pscustomobject]@{\n    schema_version = 3"),
        )

    def test_foreground_mismatch_clears_every_route_candidate_before_output(self):
        fail_closed = (
            'if (-not $foregroundIdentityStable) {\n'
            '    # Never associate a route candidate with a window that changed during inspection.\n'
            '    $routeClass = "foreground_window_changed_during_probe"\n'
            '    $conversationHost = $null\n'
            '    $threadId = $null\n'
            '}'
        )
        self.assertIn(fail_closed, self.source)
        self.assertLess(
            self.source.index(fail_closed),
            self.source.index('[pscustomobject]@{\n    schema_version = 3'),
        )
        self.assertIn("conversation_host = $conversationHost", self.source)
        self.assertIn("thread_id_candidate = $threadId", self.source)

    def test_thread_identifier_is_candidate_only_not_an_authorization(self):
        self.assertIn("schema_version = 3", self.source)
        self.assertIn("thread_id_candidate = $threadId", self.source)
        self.assertIn("thread_id_candidate_is_trusted = $false", self.source)
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)
        self.assertIn("existing_conversation_candidate", self.helper)
        for token in (
            "expected_thread_id", "trusted_thread_id", "thread_id_verified",
            "authorization_token",
        ):
            self.assertNotIn(token, self.source)
            self.assertNotIn(token, self.helper)

    def test_candidate_requires_canonical_https_origin(self):
        guard = (
            '    } elseif (-not $Uri.IsDefaultPort -or\n'
            '        -not [string]::IsNullOrEmpty($Uri.UserInfo)) {\n'
            '        $routeClass = "noncanonical_https_origin"\n'
        )
        self.assertIn(guard, self.helper)
        self.assertLess(
            self.helper.index(guard),
            self.helper.index('$conversationHost = $Uri.Host.ToLowerInvariant()'),
        )

    def test_conversation_candidate_requires_untampered_canonical_original_path(self):
        # System.Uri can normalize escaped unreserved characters and dot segments.
        # Pin the raw-path comparison so normalization cannot create a candidate.
        self.assertIn("$Uri.OriginalString", self.helper)
        self.assertIn('$originalPath.Contains("%")', self.helper)
        self.assertIn("[System.StringComparison]::Ordinal", self.helper)
        self.assertIn('$routeClass = "noncanonical_chatgpt_path"', self.helper)

        raw_path_check = self.helper.index("if (-not $originalPathMatch.Success")
        candidate_check = self.helper.index(
            '$Uri.AbsolutePath -match "^/c/([A-Za-z0-9-]{8,128})/?$"'
        )
        guard = self.helper[raw_path_check:candidate_check]
        self.assertIn('$originalPath.Contains("%")', guard)
        self.assertIn("-not [string]::Equals(", guard)
        self.assertIn("$originalPath,", guard)
        self.assertIn("$Uri.AbsolutePath,", guard)
        self.assertIn("[System.StringComparison]::Ordinal", guard)
        self.assertLess(
            self.helper.index("$originalPathMatch = [regex]::Match("),
            raw_path_check,
        )
        self.assertLess(raw_path_check, candidate_check)
        self.assertIn('} elseif ($Uri.AbsolutePath -match', self.helper[candidate_check - 20:candidate_check + 30])


    def test_only_exact_chatgpt_hosts_and_conversation_routes_are_candidates(self):
        self.assertIn('$conversationHost -in @("chatgpt.com", "chat.openai.com")', self.helper)
        self.assertIn('$Uri.AbsolutePath -match "^/c/([A-Za-z0-9-]{8,128})/?$"', self.helper)
        self.assertIn('RouteClass = $routeClass', self.helper)
        self.assertIn('ThreadIdCandidate = $threadIdCandidate', self.helper)


    def test_omnibox_candidate_must_belong_to_the_captured_foreground_process(self):
        # UIA provider trees can expose elements owned by a different process.
        self.assertIn("$omniboxOwnerMismatch = $false", self.source)
        self.assertIn("if ([int]$current.ProcessId -eq [int]$ownerPid)", self.source)
        self.assertIn("$omniboxes += $element", self.source)
        self.assertIn('$routeClass = "omnibox_owner_mismatch"', self.source)
        self.assertLess(
            self.source.index('$routeClass = "omnibox_owner_mismatch"'),
            self.source.index("$valuePattern.Current.Value"),
        )
        self.assertIn("send_authorized = $false", self.source)

    def test_foreground_identity_is_revalidated_before_omnibox_value_read(self):
        # A stale UIA element must not be queried after the foreground changes.
        guard = '$preReadForegroundStable = $false'
        route_read = '$valuePattern.Current.Value'
        self.assertIn('GetForegroundWindow()', self.source)
        self.assertIn('$preReadHwnd -eq $hwnd', self.source)
        self.assertIn('$preReadOwnerPid -eq $ownerPid', self.source)
        self.assertIn('$preReadProcess.ProcessName -ieq $process.ProcessName', self.source)
        self.assertIn('$preReadStartTimeUtc -ceq $processStartTimeUtc', self.source)
        self.assertIn('$routeClass = "foreground_window_changed_before_route_read"', self.source)
        self.assertLess(self.source.index(guard), self.source.index(route_read))
        self.assertLess(
            self.source.index('$routeClass = "foreground_window_changed_before_route_read"'),
            self.source.index(route_read),
        )
        self.assertIn('if (-not $preReadForegroundStable) {', self.source)

    def test_foreign_omnibox_sets_mismatch_flag_in_the_owner_gate(self):
        # Every foreign omnibox must poison the inventory, even beside a local one.
        start = self.source.index('if ($automationId -eq "omnibox") {')
        end = self.source.index("\n            }", start)
        owner_gate = self.source[start:end]
        self.assertIn(
            "if ($controlType -ne [System.Windows.Automation.ControlType]::Edit)",
            owner_gate,
        )
        self.assertIn("$omniboxControlTypeMismatch = $true", owner_gate)
        self.assertIn(
            "elseif ([int]$current.ProcessId -eq [int]$ownerPid)",
            owner_gate,
        )
        self.assertIn("$omniboxes += $element", owner_gate)
        self.assertIn("$omniboxOwnerMismatch = $true", owner_gate)
    def test_foreign_omnibox_mismatch_takes_precedence_over_a_single_local_candidate(self):
        # A mixed-owner UIA inventory is ambiguous even if one local candidate exists.
        mismatch_branch = '    } elseif ($omniboxOwnerMismatch) {'
        single_candidate_branch = '    } elseif ($omniboxes.Count -eq 1) {'
        self.assertIn(mismatch_branch, self.source)
        self.assertIn(single_candidate_branch, self.source)
        self.assertLess(
            self.source.index(mismatch_branch),
            self.source.index(single_candidate_branch),
        )
        self.assertIn('$routeClass = "omnibox_owner_mismatch"', self.source)
        self.assertIn('$threadId = $null', self.source)
        self.assertIn('thread_identity_verified = $false', self.source)
        self.assertIn('send_authorized = $false', self.source)

    def test_foreground_identity_requires_same_hwnd_owner_pid_and_process_instance(self):
        # HWND equality alone is insufficient if the owning process changes.
        self.assertIn("$finalHwnd -eq $hwnd", self.source)
        self.assertIn("$finalOwnerPid -eq $ownerPid", self.source)
        self.assertIn("$finalProcess.ProcessName -ieq $process.ProcessName", self.source)
        self.assertIn("$finalStartTimeUtc -ceq $processStartTimeUtc", self.source)

    def test_missing_initial_process_start_time_cannot_validate_foreground_identity(self):
        # If process provenance cannot be read, the final identity gate is skipped;
        # the initialized false result must therefore clear all route candidates.
        self.assertIn("$foregroundIdentityStable = $false", self.source)
        self.assertIn("if ($finalHwnd -eq $hwnd -and $null -ne $processStartTimeUtc)", self.source)
        self.assertIn("if (-not $foregroundIdentityStable)", self.source)
        self.assertIn('$conversationHost = $null', self.source)
        self.assertIn('$threadId = $null', self.source)
        self.assertIn("send_authorized = $false", self.source)


    def test_omnibox_value_read_is_nested_only_under_confirmed_pre_read_identity(self):
        # Both the foreground process and the retained UIA element must pass
        # their fail-closed gates before ValuePattern is acquired or read.
        self.assertIn('if (-not $preReadForegroundStable) {', self.source)
        self.assertIn('$preReadOmniboxOwnerStable = $false', self.source)
        self.assertIn('[int]$preReadOmniboxCurrent.ProcessId -eq [int]$ownerPid -and', self.source)
        self.assertIn('[string]$preReadOmniboxCurrent.AutomationId -ceq "omnibox"', self.source)
        self.assertIn('$routeClass = "omnibox_owner_changed_before_route_read"', self.source)
        owner_failure = 'if (-not $preReadOmniboxOwnerStable) {'
        value_read = '$valuePattern.Current.Value'
        self.assertLess(self.source.index(owner_failure), self.source.index(value_read))
        self.assertLess(self.source.index('$preReadOmniboxCurrent.ProcessId'), self.source.index(value_read))
        self.assertLess(self.source.index('$preReadForegroundStable = ('), self.source.index(value_read))


    def test_omnibox_value_read_revalidates_element_owner_and_identity(self):
        # The retained UIA element must still be the foreground-owned omnibox
        # immediately before its ValuePattern is acquired and read.
        owner_gate = (
            '            $preReadOmniboxOwnerStable = $false\n'
            '            try {\n'
            '                $preReadOmniboxCurrent = $omniboxes[0].Current\n'
            '                $preReadOmniboxOwnerStable = (\n'
            '                    [int]$preReadOmniboxCurrent.ProcessId -eq [int]$ownerPid -and\n'
            '                    [string]$preReadOmniboxCurrent.AutomationId -ceq "omnibox" -and\n'
            '                    $preReadOmniboxCurrent.ControlType -eq [System.Windows.Automation.ControlType]::Edit\n'
            '                )\n'
            '            } catch {\n'
            '                $preReadOmniboxOwnerStable = $false\n'
            '            }'
        )
        self.assertIn(owner_gate, self.source)
        self.assertIn('$routeClass = "omnibox_owner_changed_before_route_read"', self.source)
        self.assertLess(
            self.source.index('if (-not $preReadOmniboxOwnerStable) {'),
            self.source.index('$valuePattern.Current.Value'),
        )
        self.assertLess(
            self.source.index('$preReadOmniboxCurrent.ProcessId'),
            self.source.index('$valuePattern.Current.Value'),
        )
        self.assertIn('if (-not $preReadForegroundStable) {', self.source)


    def test_foreground_identity_is_revalidated_after_omnibox_owner_check_before_value_pattern(self):
        # UIA owner-property reads can take time; recheck the foreground process
        # instance after those reads and immediately before ValuePattern acquisition.
        owner_check = self.source.index("$preReadOmniboxOwnerStable = (")
        second_gate = self.source.index("$prePatternForegroundStable = $false")
        acquisition = self.source.index("$valuePattern = [System.Windows.Automation.ValuePattern]")
        self.assertLess(owner_check, second_gate)
        self.assertLess(second_gate, acquisition)
        for token in (
            "GetForegroundWindow()",
            "$prePatternHwnd -eq $hwnd",
            "$prePatternOwnerPid -eq $ownerPid",
            "$prePatternProcess.ProcessName -ieq $process.ProcessName",
            "$prePatternStartTimeUtc -ceq $processStartTimeUtc",
            '$routeClass = "foreground_window_changed_before_value_pattern"',
        ):
            self.assertIn(token, self.source)
        self.assertLess(
            self.source.index('$routeClass = "foreground_window_changed_before_value_pattern"'),
            acquisition,
        )

    def test_value_pattern_is_not_acquired_when_second_foreground_gate_fails(self):
        failure = (
            'if (-not $prePatternForegroundStable) {\n'
            '                    $routeClass = "foreground_window_changed_before_value_pattern"\n'
            '                } else {\n'
            '                    try {\n'
            '                        $valuePattern = [System.Windows.Automation.ValuePattern]'
        )
        self.assertIn(failure, self.source)
        self.assertLess(
            self.source.index(failure),
            self.source.index("$valuePattern.Current.Value"),
        )
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)

    def test_value_pattern_acquisition_is_inside_successful_element_owner_branch(self):
        # The retained element owner and a second foreground-process identity
        # check must both pass before ValuePattern is acquired.
        owner_failure = 'if (-not $preReadOmniboxOwnerStable) {'
        second_failure = 'if (-not $prePatternForegroundStable) {'
        acquisition = '$valuePattern = [System.Windows.Automation.ValuePattern]'
        owner_start = self.source.index(owner_failure)
        acquisition_at = self.source.index(acquisition, owner_start)
        read_statement = "$activeUri = [Uri]$valuePattern.Current.Value"
        read_end = self.source.index(read_statement, acquisition_at) + len(read_statement)
        block = self.source[owner_start:read_end]
        self.assertIn('$routeClass = "omnibox_owner_changed_before_route_read"', block)
        self.assertIn('$prePatternForegroundStable = $false', block)
        self.assertIn('$routeClass = "foreground_window_changed_before_value_pattern"', block)
        self.assertIn(second_failure, block)
        owner_success_at = block.index('} else {', owner_start - owner_start)
        self.assertNotIn(acquisition, block[:owner_success_at])
        second_failure_at = block.index(second_failure)
        second_success_at = block.index('} else {', second_failure_at)
        self.assertNotIn(acquisition, block[second_failure_at:second_success_at])
        self.assertIn(acquisition, block[second_success_at:])
        self.assertIn("$activeUri = [Uri]$valuePattern.Current.Value", block[second_success_at:])


    def test_second_foreground_gate_validates_complete_process_instance_before_pattern(self):
        # Pin the complete identity tuple and evaluation order, not merely token presence.
        start = self.source.index("                $prePatternForegroundStable = $false")
        acquire = self.source.index(
            "$valuePattern = [System.Windows.Automation.ValuePattern]", start
        )
        gate = self.source[start:acquire]
        ordered_checks = (
            "$prePatternHwnd = [EvaExistingChatSessionProbeNative]::GetForegroundWindow()",
            "if ($prePatternHwnd -eq $hwnd -and $null -ne $processStartTimeUtc)",
            "[EvaExistingChatSessionProbeNative]::GetWindowThreadProcessId(",
            "if ($prePatternOwnerPid -eq $ownerPid)",
            "$prePatternProcess = Get-Process -Id $prePatternOwnerPid -ErrorAction Stop",
            '$prePatternStartTimeUtc = $prePatternProcess.StartTime.ToUniversalTime().ToString("o")',
            "$prePatternForegroundStable = (",
            "$prePatternProcess.ProcessName -ieq $process.ProcessName",
            "$prePatternStartTimeUtc -ceq $processStartTimeUtc",
        )
        positions = [gate.index(token) for token in ordered_checks]
        self.assertEqual(positions, sorted(positions))
        self.assertRegex(gate, r"} catch \{\s+\$prePatternForegroundStable = \$false\s+\}")
        self.assertIn("if (-not $prePatternForegroundStable) {", self.source)
        self.assertIn(
            '$routeClass = "foreground_window_changed_before_value_pattern"',
            self.source,
        )


    def test_second_foreground_gate_requires_both_process_name_and_start_time(self):
        # The identity tuple is conjunctive: matching only one component is not enough.
        start = self.source.index("                $prePatternForegroundStable = $false")
        acquire = self.source.index(
            "$valuePattern = [System.Windows.Automation.ValuePattern]", start
        )
        gate = self.source[start:acquire]
        predicate = re.search(
            r"\$prePatternForegroundStable = \((.*?)\)", gate, re.DOTALL
        )
        self.assertIsNotNone(predicate)
        expression = predicate.group(1)
        self.assertRegex(
            expression,
            r"\$prePatternProcess\.ProcessName\s+-ieq\s+\$process\.ProcessName"
            r"\s+-and\s+\$prePatternStartTimeUtc\s+-ceq\s+\$processStartTimeUtc",
        )
        self.assertNotRegex(expression, r"\s-or\s")


    def test_post_pattern_foreground_gate_requires_same_process_name_and_start_time(self):
        # The foreground may change while UIA GetCurrentPattern is blocked.
        # Pin the complete process-instance identity tuple before Value is read.
        start = self.source.index("$postPatternForegroundStable = $false")
        read = self.source.index("$activeUri = [Uri]$valuePattern.Current.Value", start)
        gate = self.source[start:read]
        predicate = re.search(
            r"\$postPatternForegroundStable = \((.*?)\)", gate, re.DOTALL
        )
        self.assertIsNotNone(predicate)
        expression = predicate.group(1)
        self.assertRegex(
            expression,
            r"\$postPatternProcess\.ProcessName\s+-ieq\s+\$process\.ProcessName"
            r"\s+-and\s+\$postPatternStartTimeUtc\s+-ceq\s+\$processStartTimeUtc",
        )
        self.assertNotRegex(expression, r"\s-or\s")
        self.assertLess(
            gate.index("$postPatternProcess.ProcessName -ieq $process.ProcessName"),
            gate.index("$postPatternStartTimeUtc -ceq $processStartTimeUtc"),
        )
        self.assertIn(
            '$routeClass = "foreground_window_changed_before_value_read"', gate
        )

    def test_value_read_revalidates_omnibox_owner_and_foreground_after_pattern_acquisition(self):
        # GetCurrentPattern may block in a UIA provider. Revalidate the retained
        # element and foreground process instance after acquisition, before Value.
        acquisition = "$valuePattern = [System.Windows.Automation.ValuePattern]"
        owner_gate = "$postPatternOmniboxOwnerStable = ("
        foreground_gate = "$postPatternForegroundStable = ("
        owner_failure = 'if (-not $postPatternOmniboxOwnerStable) {'
        foreground_failure = 'elseif (-not $postPatternForegroundStable) {'
        value_read = "$activeUri = [Uri]$valuePattern.Current.Value"
        positions = [
            self.source.index(acquisition),
            self.source.index(owner_gate),
            self.source.index(foreground_gate),
            self.source.index(owner_failure),
            self.source.index(foreground_failure),
            self.source.index(value_read),
        ]
        self.assertEqual(positions, sorted(positions))
        for token in (
            "$postPatternOmniboxCurrent = $omniboxes[0].Current",
            "[int]$postPatternOmniboxCurrent.ProcessId -eq [int]$ownerPid",
            '[string]$postPatternOmniboxCurrent.AutomationId -ceq "omnibox"',
            "GetForegroundWindow()",
            "$postPatternHwnd -eq $hwnd",
            "$postPatternOwnerPid -eq $ownerPid",
            "$postPatternProcess.ProcessName -ieq $process.ProcessName",
            "$postPatternStartTimeUtc -ceq $processStartTimeUtc",
            '$routeClass = "omnibox_owner_changed_before_value_read"',
            '$routeClass = "foreground_window_changed_before_value_read"',
        ):
            self.assertIn(token, self.source)
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)



    def test_value_read_is_nested_only_in_post_pattern_identity_success_branch(self):
        # The post-acquisition owner and foreground checks must both succeed;
        # token ordering alone must not permit a read from a failure branch.
        start = self.source.index("$postPatternOmniboxOwnerStable = $false")
        read_statement = "$activeUri = [Uri]$valuePattern.Current.Value"
        read_at = self.source.index(read_statement, start)
        block = self.source[start:read_at + len(read_statement)]

        owner_gate = "$postPatternOmniboxOwnerStable = ("
        foreground_gate = "$postPatternForegroundStable = ("
        owner_failure = 'if (-not $postPatternOmniboxOwnerStable) {'
        owner_classification = '$routeClass = "omnibox_owner_changed_before_value_read"'
        foreground_failure = 'elseif (-not $postPatternForegroundStable) {'
        foreground_classification = '$routeClass = "foreground_window_changed_before_value_read"'
        success_else = block.index("} else {", block.index(foreground_failure))
        self.assertLess(block.index(owner_gate), block.index(foreground_gate))
        self.assertLess(block.index(owner_failure), block.index(foreground_failure))
        self.assertLess(block.index(owner_classification), block.index(foreground_failure))
        self.assertLess(block.index(foreground_classification), success_else)
        self.assertGreater(block.index(read_statement), success_else)
        self.assertNotIn(read_statement, block[:success_else])
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)



    def test_route_classification_exception_clears_partial_conversation_candidate(self):
        # URI parsing/classification may fail after one candidate field was assigned.
        # The catch must clear both fields before the serialized result is built.
        failure_branch = """                    } catch {
                        # A failed URI read/classification must never leave a partial candidate.
                        $routeClass = "omnibox_value_unavailable"
                        $conversationHost = $null
                        $threadId = $null
                    }"""
        self.assertIn(failure_branch, self.source)
        self.assertLess(
            self.source.index(failure_branch),
            self.source.index('[pscustomobject]@{\n    schema_version = 3'),
        )
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)



    def test_serialized_thread_candidate_requires_canonical_route_and_host(self):
        guard = """$conversationCandidateValid = (
    $routeClass -ceq "existing_conversation_candidate" -and
    $conversationHost -in @("chatgpt.com", "chat.openai.com") -and
    $threadId -match "^[A-Za-z0-9-]{8,128}$"
)
if ($routeClass -ceq "existing_conversation_candidate" -and -not $conversationCandidateValid) {
    $routeClass = "conversation_candidate_invariant_failed"
    $conversationHost = $null
    $threadId = $null
} elseif (-not $conversationCandidateValid) {
    # Invalid routes must never retain either half of a conversation candidate.
    $conversationHost = $null
    $threadId = $null
}"""
        self.assertIn(guard, self.source)
        self.assertLess(
            self.source.index(guard),
            self.source.index('[pscustomobject]@{\n    schema_version = 3'),
        )
        self.assertIn("thread_id_candidate_is_trusted = $false", self.source)
        self.assertIn("thread_identity_verified = $false", self.source)
        self.assertIn("send_authorized = $false", self.source)


    def test_serialization_guard_runs_after_final_foreground_fail_closed_gate(self):
        # The candidate invariant must be the final gate after foreground
        # identity revalidation, not an earlier check that can be bypassed by
        # a later window-change failure branch.
        foreground_failure = """if (-not $foregroundIdentityStable) {
    # Never associate a route candidate with a window that changed during inspection.
    $routeClass = "foreground_window_changed_during_probe"
    $conversationHost = $null
    $threadId = $null
}"""
        guard_start = "$conversationCandidateValid = ("
        serialization = '[pscustomobject]@{\n    schema_version = 3'
        self.assertIn(foreground_failure, self.source)
        self.assertIn(guard_start, self.source)
        self.assertLess(self.source.index(foreground_failure), self.source.index(guard_start))
        self.assertLess(self.source.index(guard_start), self.source.index(serialization))
        guard_block = self.source[self.source.index(guard_start):self.source.index(serialization)]
        self.assertIn('$conversationHost = $null', guard_block)
        self.assertIn('$threadId = $null', guard_block)
        self.assertIn('thread_identity_verified = $false', self.source)
        self.assertIn('send_authorized = $false', self.source)

    def test_original_path_extraction_is_anchored_and_excludes_query_fragment(self):
        # The raw-path guard must extract only the path from an absolute HTTPS
        # URI; query and fragment text must not be mistaken for path material.
        self.assertIn(
            "'^https://[^/?#]*(?<path>/[^?#]*)?(?:[?#]|$)'",
            self.helper,
        )
        self.assertIn("[System.Text.RegularExpressions.RegexOptions]::IgnoreCase", self.helper)
        self.assertIn('$originalPathMatch.Groups["path"].Value', self.helper)
        self.assertIn('if ([string]::IsNullOrEmpty($originalPath))', self.helper)
        self.assertIn('$originalPath = "/"', self.helper)
        extraction = self.helper.index("$originalPathMatch = [regex]::Match(")
        comparison = self.helper.index("if (-not $originalPathMatch.Success")
        self.assertLess(extraction, comparison)
        self.assertLess(
            self.helper.index('$originalPathMatch.Groups["path"].Value'),
            comparison,
        )


    def test_omnibox_candidate_requires_edit_control_type(self):
        # AutomationId alone must not promote a non-Edit provider element to a route source.
        candidate = self.source.index('if ($automationId -eq "omnibox") {')
        mismatch = self.source.index(
            'if ($controlType -ne [System.Windows.Automation.ControlType]::Edit)',
            candidate,
        )
        accepted = self.source.index('$omniboxes += $element', candidate)
        self.assertLess(candidate, mismatch)
        self.assertLess(mismatch, accepted)
        self.assertIn('$omniboxControlTypeMismatch = $true', self.source)
        self.assertIn('$routeClass = "omnibox_control_type_mismatch"', self.source)
        self.assertLess(
            self.source.index('$routeClass = "omnibox_control_type_mismatch"'),
            self.source.index('} elseif ($omniboxes.Count -eq 1) {'),
        )

    def test_retained_omnibox_rechecks_edit_control_type_before_value_read(self):
        # The retained UIA element must remain the same kind of control at both
        # validation boundaries, not merely keep its process and AutomationId.
        for prefix, token in (
            ("preRead", "$preReadOmniboxCurrent.ControlType"),
            ("postPattern", "$postPatternOmniboxCurrent.ControlType"),
        ):
            self.assertIn(
                token + " -eq [System.Windows.Automation.ControlType]::Edit",
                self.source,
            )
        self.assertLess(
            self.source.index("$preReadOmniboxCurrent.ControlType"),
            self.source.index("$valuePattern.Current.Value"),
        )
        self.assertLess(
            self.source.index("$postPatternOmniboxCurrent.ControlType"),
            self.source.index("$valuePattern.Current.Value"),
        )


    def test_retained_omnibox_identity_predicates_conjoin_all_three_properties(self):
        # Both retained-element gates must conjunctively bind owner, AutomationId,
        # and Edit control type in the same predicate; token presence elsewhere
        # must not satisfy this contract.
        for prefix in ("preRead", "postPattern"):
            with self.subTest(gate=prefix):
                expression = _extract_assignment_expression(
                    self.source, f"${prefix}OmniboxOwnerStable ="
                ).strip()
                expected = (
                    rf"\[int\]\${prefix}OmniboxCurrent\.ProcessId\s+-eq\s+\[int\]\$ownerPid"
                    rf"\s+-and\s+\[string\]\${prefix}OmniboxCurrent\.AutomationId"
                    rf"\s+-ceq\s+\"omnibox\"\s+-and\s+"
                    rf"\${prefix}OmniboxCurrent\.ControlType\s+-eq\s+"
                    r"\[System\.Windows\.Automation\.ControlType\]::Edit"
                )
                self.assertIsNotNone(re.fullmatch(expected, expression, re.IGNORECASE))

        pre_pattern = self.source.index("$preReadOmniboxOwnerStable = (")
        pattern_acquisition = self.source.index(
            "$valuePattern = [System.Windows.Automation.ValuePattern]", pre_pattern
        )
        post_pattern = self.source.index("$postPatternOmniboxOwnerStable = (")
        value_read = self.source.index("$activeUri = [Uri]$valuePattern.Current.Value", post_pattern)
        self.assertLess(pre_pattern, pattern_acquisition)
        self.assertLess(post_pattern, value_read)


    def test_serialized_safety_flags_are_literal_constants(self):
        # These fields are part of the serialized trust boundary. Token presence
        # elsewhere is insufficient: the final output must not derive them from
        # UIA state, URL candidates, or any caller-controlled variable.
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        for field in (
            "thread_id_candidate_is_trusted",
            "thread_identity_verified",
            "send_authorized",
            "message_sent",
            "raw_url_emitted",
            "focused_control_changed",
        ):
            with self.subTest(field=field):
                self.assertRegex(output, rf"(?m)^\s*{field} = \$false$")
        self.assertRegex(output, r"(?m)^\s*read_only = \$true$")


    def test_serialized_safety_flags_each_appear_exactly_once_under_lf_and_crlf(self):
        # A duplicate key or a second assignment could make the serialized
        # trust boundary ambiguous even when one expected literal is present.
        expected = {
            "thread_id_candidate_is_trusted": r"\$false",
            "thread_identity_verified": r"\$false",
            "send_authorized": r"\$false",
            "message_sent": r"\$false",
            "raw_url_emitted": r"\$false",
            "focused_control_changed": r"\$false",
            "read_only": r"\$true",
        }
        sources = {
            "LF": self.source.replace("\r\n", "\n"),
            "CRLF": self.source.replace("\r\n", "\n").replace("\n", "\r\n"),
        }
        for line_ending, source in sources.items():
            output_start = source.rindex("[pscustomobject]@{")
            output_end = source.index("} | ConvertTo-Json -Depth 6", output_start)
            output = source[output_start:output_end]
            for field, literal in expected.items():
                with self.subTest(line_ending=line_ending, field=field):
                    matches = re.findall(
                        rf"(?m)^[ \t]*{re.escape(field)}[ \t]*=[ \t]*{literal}[ \t\r]*$",
                        output,
                    )
                    self.assertEqual(len(matches), 1)



    def test_serialized_foreground_status_fields_share_final_identity_predicate_under_lf_and_crlf(self):
        # The two public status fields describe the same final foreground
        # identity decision. They must not diverge in the emitted JSON object.
        sources = {
            "LF": self.source.replace("\r\n", "\n"),
            "CRLF": self.source.replace("\r\n", "\n").replace("\n", "\r\n"),
        }
        for line_ending, source in sources.items():
            with self.subTest(line_ending=line_ending):
                output_start = source.rindex("[pscustomobject]@{")
                output_end = source.index("} | ConvertTo-Json -Depth 6", output_start)
                output = source[output_start:output_end]
                for field in (
                    "foreground_window_still_active",
                    "foreground_window_identity_stable",
                ):
                    pattern = (
                        r"(?m)^[ \t]*" + re.escape(field)
                        + r"[ \t]*=[ \t]*\$foregroundIdentityStable[ \t\r]*$"
                    )
                    self.assertEqual(len(re.findall(pattern, output)), 1)
                self.assertLess(
                    source.index("if (-not $foregroundIdentityStable)"),
                    output_start,
                )


    def test_foreground_mismatch_candidate_clear_is_reflected_once_in_serialized_output_under_lf_and_crlf(self):
        # The fail-closed branch must clear both candidate components before
        # the final JSON object, and that object must serialize only those
        # cleared variables (not stale pre-validation values).
        sources = {
            "LF": self.source.replace("\r\n", "\n"),
            "CRLF": self.source.replace("\r\n", "\n").replace("\n", "\r\n"),
        }
        for line_ending, source in sources.items():
            with self.subTest(line_ending=line_ending):
                normalized = source.replace("\r\n", "\n")
                fail_closed = (
                    'if (-not $foregroundIdentityStable) {\n'
                    '    # Never associate a route candidate with a window that changed during inspection.\n'
                    '    $routeClass = "foreground_window_changed_during_probe"\n'
                    '    $conversationHost = $null\n'
                    '    $threadId = $null\n'
                    '}'
                )
                self.assertEqual(normalized.count(fail_closed), 1)
                output_start = normalized.rindex("[pscustomobject]@{")
                output_end = normalized.index("} | ConvertTo-Json -Depth 6", output_start)
                output = normalized[output_start:output_end]
                self.assertLess(normalized.index(fail_closed), output_start)
                for field, variable in (
                    ("conversation_host", "$conversationHost"),
                    ("thread_id_candidate", "$threadId"),
                ):
                    pattern = (
                        r"(?m)^[ \t]*" + re.escape(field)
                        + r"[ \t]*=[ \t]*" + re.escape(variable) + r"[ \t\r]*$"
                    )
                    self.assertEqual(len(re.findall(pattern, output)), 1)
                self.assertIn('thread_identity_verified = $false', output)
                self.assertIn('send_authorized = $false', output)



    def test_ancestry_property_read_failure_marks_partial_path_incomplete(self):
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]

        # A provider/property failure during a parent read must leave the
        # partial path explicitly incomplete.
        loop_start = helper.index("while (")
        guard_start = helper.index("try {", loop_start)
        guard_end = helper.index("} catch {", guard_start)
        guarded = helper[guard_start:guard_end]
        for expression in (
            "$currentParent = $parent.Current",
            "$currentParent.ControlType", "$currentParent.ProcessId",
            "$currentParent.AutomationId", "$currentParent.ClassName",
            "$currentParent.FrameworkId", "$currentParent.NativeWindowHandle",
            "$Walker.GetParent($parent)",
        ):
            with self.subTest(expression=expression):
                self.assertIn(expression, guarded)
        catch_end = helper.index("}", guard_end + len("} catch {"))
        self.assertIn("$complete = $false", helper[guard_end:catch_end])
        self.assertIn("path = @($path)", helper)
        self.assertIn("complete = [bool]$complete", helper)


    def test_root_parent_provider_failure_marks_ancestry_incomplete(self):
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]

        initial_read = helper.index("$parent = $Walker.GetParent($Element)")
        initial_guard_start = helper.rfind("try {", 0, initial_read)
        initial_guard_end = helper.index("} catch {", initial_read)
        initial_guard = helper[initial_guard_start:initial_guard_end]
        initial_catch_end = helper.index("}", initial_guard_end + len("} catch {"))
        initial_catch = helper[initial_guard_end:initial_catch_end]

        # The very first provider call must be inside this exact guarded region;
        # an unrelated earlier try/catch must not satisfy the regression.
        self.assertGreaterEqual(initial_guard_start, 0)
        self.assertLess(initial_guard_start, initial_read)
        self.assertLess(initial_read, initial_guard_end)
        self.assertIn("$parent = $Walker.GetParent($Element)", initial_guard)
        self.assertIn("$complete = $false", initial_catch)
        self.assertLess(initial_read, helper.index("while ("))
        loop_start = helper.index("while (", initial_read)
        loop_end = helper.index(")", loop_start)
        loop_condition = helper[loop_start:loop_end + 1]
        self.assertIn("$complete -and $null -ne $parent", loop_condition)
        self.assertLess(initial_guard_end, loop_start)
        self.assertIn("$path = @()", helper)
        self.assertIn("complete = [bool]$complete", helper)


    def test_loop_parent_provider_failure_suppresses_next_ancestry_iteration(self):
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]

        # A provider exception during an iteration must clear completeness,
        # and the next loop condition must observe that state before another
        # parent read can occur.
        loop_start = helper.index("while (")
        loop_condition_end = helper.index(")", loop_start)
        loop_condition = helper[loop_start + len("while ("):loop_condition_end]
        self.assertRegex(
            loop_condition,
            r"^\$complete\s+-and\s+\$null\s+-ne\s+\$parent",
        )

        loop_body_end = helper.index("\n    if ($null -ne $parent", loop_start)
        loop_body = helper[loop_start:loop_body_end]
        guard_start = loop_body.index("try {")
        guard_end = loop_body.index("} catch {", guard_start)
        catch_end = loop_body.index("\n        }", guard_end)
        guarded = loop_body[guard_start:guard_end]
        catch = loop_body[guard_end:catch_end]

        self.assertIn("$currentParent = $parent.Current", guarded)
        self.assertIn("$parent = $Walker.GetParent($parent)", guarded)
        self.assertIn("$complete = $false", catch)
        self.assertLess(guard_end, catch_end)
        self.assertLess(catch_end, loop_body.index("$depth++"))


    def test_ancestry_depth_cap_marks_remaining_parent_incomplete_before_return(self):
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]

        loop_start = helper.index("while (")
        loop_end = helper.index("\n    if ($null -ne $parent", loop_start)
        loop = helper[loop_start:loop_end]
        condition_end = loop.index(")")
        condition = loop[len("while ("):condition_end]
        self.assertIn("$depth -lt $MaximumDepth", condition)
        self.assertEqual(loop.count("$depth++"), 1)

        truncation_start = helper.index("if ($null -ne $parent -and $depth -ge $MaximumDepth)")
        return_start = helper.index("return [pscustomobject]@{", truncation_start)
        truncation_guard = helper[truncation_start:return_start]
        self.assertIn("$complete = $false", truncation_guard)
        self.assertLess(truncation_start, return_start)
        self.assertIn("complete = [bool]$complete", helper[return_start:])


    def test_ancestry_depth_limit_is_validated_and_has_a_bounded_default(self):
        helper_start = self.source.index("function Get-EvaExistingChatControlAncestry")
        helper_end = self.source.index("\n}\n", helper_start) + len("\n}\n")
        helper = self.source[helper_start:helper_end]
        parameter_block_end = helper.index("    $path = @()")
        parameter_block = helper[:parameter_block_end]

        # A caller cannot request zero, negative, or unbounded traversal depth.
        self.assertIn("[ValidateRange(1, 8)]", parameter_block)
        self.assertRegex(parameter_block, r"(?m)^\s*\[int\]\$MaximumDepth = 6\s*$")
        self.assertRegex(
            helper,
            r"(?s)while \(\$complete -and \$null -ne \$parent "
            r"-and \$depth -lt \$MaximumDepth\)",
        )
        self.assertEqual(helper.count("$depth++"), 1)

        # If a parent remains when the configured cap is reached, the
        # returned ancestry must be explicitly incomplete.
        truncation = helper.index(
            "if ($null -ne $parent -and $depth -ge $MaximumDepth)"
        )
        return_start = helper.index("return [pscustomobject]@{", truncation)
        self.assertIn("$complete = $false", helper[truncation:return_start])
        self.assertLess(truncation, return_start)
        self.assertIn("complete = [bool]$complete", helper[return_start:])



    def test_edit_and_document_ancestry_calls_use_the_bounded_depth_budget(self):
        # Both inventory paths must pass the same explicit bounded budget;
        # relying on an implicit default would make future call-site drift easy.
        calls = re.findall(
            r"Get-EvaExistingChatControlAncestry\s+-Element\s+\$element"
            r"\s+-Walker\s+\$walker(?:\s+-MaximumDepth\s+(\d+))?",
            self.source,
        )
        self.assertEqual(calls, ["6", "6"])

        edit_start = self.source.index(
            "if ($controlType -eq [System.Windows.Automation.ControlType]::Edit"
        )
        edit_call = self.source.index("Get-EvaExistingChatControlAncestry", edit_start)
        edit_record = self.source.index("$editControls += [pscustomobject]@{", edit_start)
        self.assertLess(edit_call, edit_record)
        self.assertIn("-MaximumDepth 6", self.source[edit_start:edit_record])

        document_start = self.source.index(
            "} elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document",
            edit_start,
        )
        document_call = self.source.index("Get-EvaExistingChatControlAncestry", document_start)
        document_record = self.source.index("$documents += [pscustomobject]@{", document_start)
        self.assertLess(document_call, document_record)
        self.assertIn("-MaximumDepth 6", self.source[document_start:document_record])


    def test_edit_inventory_cap_is_reported_as_at_capacity(self):
        # The probe retains at most 40 Edit controls. Reaching that bound must
        # be explicit so the diagnostic output cannot imply a complete list.
        # The retained-list cap now guards collection only; discovery counting
        # must remain outside it so exact capacity can be distinguished from overflow.
        edit_start = self.source.index(
            "if ($controlType -eq [System.Windows.Automation.ControlType]::Edit"
        )
        edit_end = self.source.index(
            "} elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document",
            edit_start,
        )
        edit_block = self.source[edit_start:edit_end]
        self.assertIn("if ($editControls.Count -lt 40)", edit_block)
        self.assertIn("$editControlsDiscovered++", edit_block)
        self.assertLess(
            edit_block.index("$editControlsDiscovered++"),
            edit_block.index("if ($editControls.Count -lt 40)"),
        )
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        self.assertIn(
            "edit_inventory_at_capacity = ($editControls.Count -ge 40)",
            output,
        )
        self.assertEqual(output.count("edit_inventory_at_capacity ="), 1)
        self.assertIn("thread_identity_verified = $false", output)
        self.assertIn("send_authorized = $false", output)


    def test_edit_inventory_truncation_requires_actual_omission_or_incomplete_walk(self):
        # Exactly 40 observed controls fill the retention cap but are not
        # truncated unless the global UIA traversal was also incomplete.
        # A 41st observed control proves that the bounded list omitted data.
        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        expression = (
            "edit_inventory_truncated = "
            "($enumerationTruncated -or $editControlsDiscovered -gt $editControls.Count)"
        )
        self.assertIn(expression, output)
        self.assertEqual(output.count("edit_inventory_truncated ="), 1)
        self.assertIn("edit_inventory_at_capacity = ($editControls.Count -ge 40)", output)
        self.assertIn("edit_controls_discovered = $editControlsDiscovered", output)
        self.assertIn("enumeration_truncated = $enumerationTruncated", output)

        edit_start = self.source.index(
            "if ($controlType -eq [System.Windows.Automation.ControlType]::Edit"
        )
        edit_end = self.source.index(
            "} elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document",
            edit_start,
        )
        edit_block = self.source[edit_start:edit_end]
        self.assertIn("$editControlsDiscovered++", edit_block)
        self.assertLess(
            edit_block.index("$editControlsDiscovered++"),
            edit_block.index("if ($editControls.Count -lt 40)"),
        )
        self.assertEqual(edit_block.count("$editControlsDiscovered++"), 1)

        # Evaluate the extracted production expression, not a copied
        # constant expression: exact capacity is complete; overflow or an
        # incomplete global traversal is truncated.
        edit_expression = _extract_assignment_expression(output, "edit_inventory_truncated =")
        self.assertFalse(_evaluate_inventory_truncation_expression(
            edit_expression, "editControlsDiscovered", "editControls",
            enumeration_truncated=False, discovered=40, retained=40,
        ))
        self.assertTrue(_evaluate_inventory_truncation_expression(
            edit_expression, "editControlsDiscovered", "editControls",
            enumeration_truncated=False, discovered=41, retained=40,
        ))
        self.assertTrue(_evaluate_inventory_truncation_expression(
            edit_expression, "editControlsDiscovered", "editControls",
            enumeration_truncated=True, discovered=40, retained=40,
        ))
        self.assertIn("thread_identity_verified = $false", output)
        self.assertIn("send_authorized = $false", output)


    def test_edit_discovery_count_is_initialized_and_serialized_once(self):
        # The observed count must exist independently of the bounded retained
        # list, start from zero for each probe, and be exposed exactly once.
        self.assertEqual(self.source.count("$editControlsDiscovered = 0"), 1)

        edit_start = self.source.index(
            "if ($controlType -eq [System.Windows.Automation.ControlType]::Edit"
        )
        edit_end = self.source.index(
            "} elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document",
            edit_start,
        )
        edit_block = self.source[edit_start:edit_end]
        self.assertEqual(edit_block.count("$editControlsDiscovered++"), 1)
        self.assertEqual(edit_block.count("if ($editControls.Count -lt 40)"), 1)
        self.assertLess(
            edit_block.index("$editControlsDiscovered++"),
            edit_block.index("if ($editControls.Count -lt 40)"),
        )

        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        self.assertEqual(
            output.count("edit_controls_discovered = $editControlsDiscovered"),
            1,
        )
        self.assertEqual(output.count("edit_control_count = $editControls.Count"), 1)
        self.assertEqual(output.count("edit_controls = @($editControls)"), 1)
        self.assertIn("edit_inventory_at_capacity = ($editControls.Count -ge 40)", output)
        self.assertIn(
            "edit_inventory_truncated = ($enumerationTruncated -or $editControlsDiscovered -gt $editControls.Count)",
            output,
        )
        self.assertIn("thread_identity_verified = $false", output)
        self.assertIn("send_authorized = $false", output)


    def test_document_discovery_count_distinguishes_capacity_from_overflow(self):
        # Count all observed Documents independently from the 20-item retained
        # list. Exactly 20/20 is at capacity but complete; 21/20 is truncated.
        self.assertEqual(self.source.count("$documentsDiscovered = 0"), 1)
        document_start = self.source.index(
            "} elseif ($controlType -eq [System.Windows.Automation.ControlType]::Document)"
        )
        document_end = self.source.index("\n        } catch {", document_start)
        document_block = self.source[document_start:document_end]
        self.assertEqual(document_block.count("$documentsDiscovered++"), 1)
        self.assertEqual(document_block.count("if ($documents.Count -lt 20)"), 1)
        self.assertLess(
            document_block.index("$documentsDiscovered++"),
            document_block.index("if ($documents.Count -lt 20)"),
        )

        output_start = self.source.rindex("[pscustomobject]@{")
        output_end = self.source.index("} | ConvertTo-Json -Depth 6", output_start)
        output = self.source[output_start:output_end]
        self.assertEqual(output.count("documents_discovered = $documentsDiscovered"), 1)
        self.assertEqual(output.count("document_count = $documents.Count"), 1)
        self.assertEqual(output.count("document_inventory_at_capacity = ($documents.Count -ge 20)"), 1)
        self.assertEqual(output.count("document_inventory_truncated = $documentInventoryTruncated"), 1)
        self.assertIn(
            "$documentInventoryTruncated = ($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)",
            self.source,
        )
        # Execute the reviewed expression's truth table rather than
        # asserting unrelated hard-coded boolean constants.
        document_expression = _extract_assignment_expression(
            self.source, "$documentInventoryTruncated = ($enumerationTruncated"
        )
        self.assertFalse(_evaluate_inventory_truncation_expression(
            document_expression, "documentsDiscovered", "documents",
            enumeration_truncated=False, discovered=20, retained=20,
        ))
        self.assertTrue(_evaluate_inventory_truncation_expression(
            document_expression, "documentsDiscovered", "documents",
            enumeration_truncated=False, discovered=21, retained=20,
        ))
        self.assertTrue(_evaluate_inventory_truncation_expression(
            document_expression, "documentsDiscovered", "documents",
            enumeration_truncated=True, discovered=20, retained=20,
        ))
        self.assertIn("thread_identity_verified = $false", output)
        self.assertIn("send_authorized = $false", output)

    def test_document_inventory_truncation_assignment_is_unique_and_final(self):
        # The inventory guard is initialized once, then computed once after
        # traversal. A later reassignment could silently weaken the guard or
        # make the serialized diagnostic disagree with the matching decision.
        initial = "$documentInventoryTruncated = $false"
        computed = (
            "$documentInventoryTruncated = "
            "($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)"
        )
        self.assertEqual(self.source.count(initial), 1)
        self.assertEqual(self.source.count(computed), 1)
        self.assertEqual(self.source.count("$documentInventoryTruncated ="), 2)

        initial_at = self.source.index(initial)
        computed_at = self.source.index(computed)
        matching_at = self.source.index("foreach ($edit in $editControls)")
        output_start = self.source.rindex("[pscustomobject]@{")
        self.assertLess(initial_at, computed_at)
        self.assertLess(computed_at, matching_at)
        self.assertLess(computed_at, output_start)
        self.assertEqual(
            self.source.count("document_inventory_truncated = $documentInventoryTruncated"),
            1,
        )


    def test_document_inventory_truncation_waits_for_global_walk_finalization(self):
        # The predicate must observe the final pending-stack state after the
        # global traversal exits, not an earlier partial inventory snapshot.
        finalized_walk = (
            "        if ($enumerationTruncated) { break }\n"
            "    }\n\n"
            "    if ($pending.Count -gt 0) {\n"
            "        $enumerationTruncated = $true\n"
            "    }"
        )
        computed = (
            "$documentInventoryTruncated = "
            "($enumerationTruncated -or $documentsDiscovered -gt $documents.Count)"
        )
        self.assertEqual(self.source.count(finalized_walk), 1)
        self.assertEqual(self.source.count(computed), 1)
        finalization_at = self.source.index(finalized_walk)
        computed_at = self.source.index(computed)
        matching_at = self.source.index("foreach ($edit in $editControls)")
        output_start = self.source.rindex("[pscustomobject]@{")
        self.assertLess(finalization_at, computed_at)
        self.assertLess(computed_at, matching_at)
        self.assertLess(computed_at, output_start)


    def test_enumeration_truncation_flag_is_monotonic(self):
        # Once any UIA provider error or traversal-budget boundary makes the
        # inventory incomplete, no later assignment may restore completeness.
        assignments = re.findall(
            r"(?m)^\s*\$enumerationTruncated\s*=\s*(.+?)\s*$",
            self.source,
        )
        self.assertGreaterEqual(len(assignments), 2)
        self.assertEqual(assignments[0], "$false")
        self.assertEqual(assignments.count("$false"), 1)
        self.assertTrue(all(value == "$true" for value in assignments[1:]))



    def test_each_global_tree_walker_provider_error_marks_inventory_incomplete(self):
        # Bind each provider operation to its own same-indentation catch block.
        # Anchoring the catch prevents a regex from wandering into a later
        # catch and accidentally satisfying the fail-closed assertion.
        def matching_blocks(indent, operation):
            spaces = " " * indent
            pattern = re.compile(
                rf"(?ms)^{spaces}try \{{\n(.*?)^{spaces}\}} catch \{{\n(.*?)^{spaces}\}}"
            )
            return [
                (match.group(1), match.group(2))
                for match in pattern.finditer(self.source)
                if operation in match.group(1)
            ]

        current = matching_blocks(8, "$current = $element.Current")
        self.assertEqual(len(current), 1)
        self.assertEqual(current[0][1].strip(), "$enumerationTruncated = $true")

        first_child = matching_blocks(8, "$walker.GetFirstChild($element)")
        self.assertEqual(len(first_child), 1)
        self.assertEqual(
            [line.strip() for line in first_child[0][1].splitlines()],
            ["$enumerationTruncated = $true", "$child = $null"],
        )

        next_sibling = matching_blocks(12, "$walker.GetNextSibling($child)")
        self.assertEqual(len(next_sibling), 1)
        sibling_catch = [
            line.strip() for line in next_sibling[0][1].splitlines()
        ]
        self.assertEqual(sibling_catch[-2:], [
            "$enumerationTruncated = $true",
            "$child = $null",
        ])


    def test_global_current_provider_failure_covers_candidate_extraction_and_blocks_route(self):
        # Current/property access and all candidate extraction performed from
        # that snapshot must share the same fail-closed provider boundary.
        walk_start = self.source.index('if ($process.ProcessName -ieq "chrome")')
        operation = "            $current = $element.Current"
        guard_start = self.source.rindex("        try {", walk_start, self.source.index(operation, walk_start))
        guard_end = self.source.index("\n        } catch {", self.source.index(operation, walk_start))
        guarded = self.source[guard_start:guard_end]
        for expression in (
            "$current = $element.Current",
            "$controlType = $current.ControlType",
            "$automationId = [string]$current.AutomationId",
            "$omniboxes += $element",
            "$editControlsDiscovered++",
            "$editControls += [pscustomobject]@{",
            "$documentsDiscovered++",
            "$documents += [pscustomobject]@{",
        ):
            with self.subTest(expression=expression):
                self.assertIn(expression, guarded)

        catch_end = self.source.index("\n        }", guard_end + len("\n        } catch {"))
        catch = self.source[guard_end:catch_end]
        self.assertIn("$enumerationTruncated = $true", catch)

        # A partial inventory must win before any URL-derived route candidate
        # can be emitted, regardless of whether an omnibox was already seen.
        truncated_route = self.source.index(
            'if ($enumerationTruncated) {\n        $routeClass = "uia_enumeration_truncated"'
        )
        ambiguous_route = self.source.index(
            "} elseif ($omniboxControlTypeMismatch)", truncated_route
        )
        self.assertLess(truncated_route, ambiguous_route)
        self.assertIn('thread_identity_verified = $false', self.source)
        self.assertIn('send_authorized = $false', self.source)

if __name__ == "__main__":
    unittest.main()
