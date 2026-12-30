"""Direct regression tests for the balanced PowerShell assignment extractor."""
import unittest

from test_existing_chat_session_probe_contract import _extract_assignment_expression


class BalancedAssignmentExpressionTests(unittest.TestCase):
    def test_nested_parentheses_and_quoted_parentheses_do_not_end_assignment(self):
        source = (
            '$predicate = ($ownerPid -eq 1 -and '
            '($automationId -eq "omnibox" -and $label -eq "x(y)"))\n'
            '$following = ($unrelated -eq 2)'
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            '$ownerPid -eq 1 -and ($automationId -eq "omnibox" -and $label -eq "x(y)")',
        )

    def test_single_quoted_parentheses_are_ignored_during_balancing(self):
        source = "$predicate = ($label -eq 'literal (parentheses)')"
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            "$label -eq 'literal (parentheses)'",
        )

    def test_extractor_stops_at_matching_outer_close_not_later_assignment(self):
        source = (
            '$first = (($left -eq "one(two)") -and ($right -eq 3))\n'
            '$second = ($other -eq 4)'
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$first ="),
            '($left -eq "one(two)") -and ($right -eq 3)',
        )

    def test_backtick_escaped_double_quotes_do_not_end_quoted_string(self):
        source = '$predicate = ($label -eq "literal `" (parentheses) `"")'
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            '$label -eq "literal `" (parentheses) `""',
        )

    def test_doubled_single_quotes_do_not_end_quoted_string(self):
        source = "$predicate = ($label -eq 'literal ''(parentheses)''')"
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            "$label -eq 'literal ''(parentheses)'''",
        )


if __name__ == "__main__":
    unittest.main()
