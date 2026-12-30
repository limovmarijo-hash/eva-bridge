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


    def test_parentheses_inside_line_comments_do_not_end_assignment(self):
        source = (
            "$predicate = (\n"
            "    $left -eq 1 # this ) and ( are comment text\n"
            "    -and $right -eq 2\n"
            ")\n"
            "$following = ($unrelated -eq 3)"
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            "\n    $left -eq 1 # this ) and ( are comment text\n    -and $right -eq 2\n",
        )

    def test_parentheses_inside_nested_block_comments_do_not_end_assignment(self):
        source = (
            "$predicate = ($left -eq 1 "
            "<# ignored ) <# nested ( ) #> still ignored ( #> "
            "-and $right -eq 2)"
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            "$left -eq 1 <# ignored ) <# nested ( ) #> still ignored ( #> -and $right -eq 2",
        )


    def test_comment_markers_inside_quoted_strings_are_not_comments(self):
        source = (
            '$predicate = ($label -eq "# <# ) #>" -and '
            "$other -eq '# ) <# #>')"
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            '$label -eq "# <# ) #>" -and $other -eq \'# ) <# #>\'',
        )


    def test_incomplete_expressions_cannot_be_closed_by_comment_or_quote_text(self):
        malformed_sources = (
            # A closing parenthesis inside a line comment is not PowerShell syntax.
            "$predicate = ($left -eq 1 # fake ) closer at end of file",
            # Nested block-comment text must not close an otherwise open expression.
            "$predicate = ($left -eq 1 <# outer ) <# nested ) #> still comment",
            # Parentheses inside an unterminated quoted literal are not delimiters.
            '$predicate = ($left -eq "unterminated )',
            # An unterminated single-quoted literal cannot be closed by its own text.
            "$predicate = ($label -eq 'unterminated )",
            # A dangling PowerShell escape cannot consume a nonexistent closing delimiter.
            "$predicate = ($left -eq 1`",
        )
        for source in malformed_sources:
            with self.subTest(source=source):
                with self.assertRaises(AssertionError):
                    _extract_assignment_expression(source, "$predicate =")


    def test_escaped_quote_cannot_hide_missing_outer_close(self):
        # The backtick escapes the only double quote; the final ')' is still
        # inside the unterminated literal and cannot close the assignment.
        source = '$predicate = ($label -eq "unterminated`")'
        with self.assertRaises(AssertionError):
            _extract_assignment_expression(source, "$predicate =")



    def test_double_quoted_here_string_contents_do_not_close_assignment(self):
        source = (
            '$predicate = ($label -eq @"\n'
            'text with "quotes", ) parentheses, # and <# markers\n'
            '"@)\n$following = ($other -eq 1)'
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            '$label -eq @"\ntext with "quotes", ) parentheses, # and <# markers\n"@',
        )


    def test_here_string_opening_delimiter_allows_trailing_whitespace(self):
        valid_sources = (
            '$predicate = ($label -eq @"   \nbody\n"@)',
            "$predicate = ($label -eq @' \t\nbody\n'@)",
        )
        expected_expressions = (
            '$label -eq @"   \nbody\n"@',
            "$label -eq @' \t\nbody\n'@",
        )
        for source, expected in zip(valid_sources, expected_expressions):
            with self.subTest(source=source):
                self.assertEqual(
                    _extract_assignment_expression(source, "$predicate ="),
                    expected,
                )


    def test_here_string_opening_delimiter_rejects_trailing_source_text(self):
        malformed_sources = (
            '$predicate = ($label -eq @"unexpected text\nbody\n"@)',
            "$predicate = ($label -eq @'unexpected text\nbody\n'@)",
        )
        for source in malformed_sources:
            with self.subTest(source=source):
                with self.assertRaises(AssertionError):
                    _extract_assignment_expression(source, "$predicate =")


    def test_dangling_backtick_inside_double_quoted_literal_is_rejected(self):
        # The final backtick escapes no character; the quote and expression
        # remain unterminated and must not be accepted as balanced.
        source = '$predicate = ($label -eq "unterminated`'
        with self.assertRaises(AssertionError):
            _extract_assignment_expression(source, "$predicate =")


    def test_single_quoted_here_string_contents_do_not_close_assignment(self):
        source = (
            "$predicate = ($label -eq @'\n"
            "text with 'quotes', ) parentheses, # and <# markers\n"
            "'@)\n$following = ($other -eq 1)"
        )
        self.assertEqual(
            _extract_assignment_expression(source, "$predicate ="),
            "$label -eq @'\ntext with 'quotes', ) parentheses, # and <# markers\n'@",
        )

    def test_unterminated_here_string_is_rejected(self):
        source = '$predicate = ($label -eq @"\nbody with ) and # markers'
        with self.assertRaises(AssertionError):
            _extract_assignment_expression(source, "$predicate =")


    def test_here_string_openers_and_terminators_support_crlf(self):
        valid_sources = (
            '$predicate = ($label -eq @" \t\\r\\nbody with ) and # markers\\r\\n"@)\\r\\n$next = ($x -eq 1)',
            "$predicate = ($label -eq @'  \\r\\nbody with ) and # markers\\r\\n'@)\\r\\n$next = ($x -eq 1)",
        )
        expected_expressions = (
            '$label -eq @" \\t\\r\\nbody with ) and # markers\\r\\n"@',
            "$label -eq @'  \\r\\nbody with ) and # markers\\r\\n'@",
        )
        for source, expected in zip(valid_sources, expected_expressions):
            with self.subTest(source=source):
                self.assertEqual(
                    _extract_assignment_expression(source, "$predicate ="),
                    expected,
                )

        malformed_sources = (
            '$predicate = ($label -eq @"unexpected text\\r\\nbody\\r\\n"@)',
            "$predicate = ($label -eq @'unexpected text\\r\\nbody\\r\\n'@)",
        )
        for source in malformed_sources:
            with self.subTest(source=source):
                with self.assertRaises(AssertionError):
                    _extract_assignment_expression(source, "$predicate =")


if __name__ == "__main__":
    unittest.main()
