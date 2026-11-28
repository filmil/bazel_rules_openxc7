# SPDX-License-Identifier: Apache-2.0
"""Tests for hdl_normalize."""

import unittest

from openxc7.private.hdl_normalize import normalize


class NormalizeTest(unittest.TestCase):

    def test_line_comment_removed(self):
        self.assertEqual(normalize("assign a = b; // note\n"), "assign a = b;\n")

    def test_comment_only_edit_gives_same_output(self):
        before = "module m; // old words\nendmodule\n"
        after = "module m; // new, longer words here\nendmodule\n"
        self.assertEqual(normalize(before), normalize(after))

    def test_block_comment_removed(self):
        self.assertEqual(normalize("a\n/* one\ntwo\nthree */ b\nc\n"), "a\nb\nc\n")

    def test_added_comment_line_gives_same_output(self):
        self.assertEqual(normalize("a;\nb;\n"), normalize("a;\n// new line\n\n  b;\n"))

    def test_inline_comment_gives_same_output(self):
        self.assertEqual(
            normalize("always @(posedge clk) begin\n"),
            normalize("always @(posedge clk) /* note */ begin\n"),
        )

    def test_indentation_ignored(self):
        self.assertEqual(normalize("  a  =\tb;\n"), normalize("a = b;\n"))

    def test_macro_continuation_keeps_empty_line(self):
        self.assertEqual(normalize("`define X 1 \\\n\nwire w;\n"), "`define X 1 \\\n\nwire w;\n")

    def test_inline_block_comment_becomes_space(self):
        self.assertEqual(normalize("x/* y */z"), "x z\n")

    def test_pragmas_kept(self):
        for p in (
            "// synthesis translate_off",
            "// synopsys full_case parallel_case",
            "// pragma protect",
            "/* synthesis syn_keep = 1 */",
            "// yosys something",
        ):
            with self.subTest(p=p):
                self.assertIn(p, normalize("wire w; " + p + "\n"))

    def test_slashes_in_string_kept(self):
        src = 'initial $display("a // b /* c */");\n'
        self.assertEqual(normalize(src), src)

    def test_spaces_in_string_kept(self):
        src = 'initial $display("a    b");\n'
        self.assertEqual(normalize(src), src)

    def test_escaped_quote_in_string(self):
        src = 'initial $display("say \\"hi\\" // x"); // gone\n'
        self.assertEqual(normalize(src), 'initial $display("say \\"hi\\" // x");\n')

    def test_escaped_identifier_kept(self):
        src = "wire \\a//b ;\n"
        self.assertEqual(normalize(src), src)

    def test_trailing_whitespace_removed(self):
        self.assertEqual(normalize("a   \nb\t\n"), "a\nb\n")

    def test_unterminated_block_comment(self):
        self.assertEqual(normalize("a /* never closed\nb"), "a\n")

    def test_attribute_kept(self):
        src = "(* keep *) wire w;\n"
        self.assertEqual(normalize(src), src)

    def test_multiline_pragma_kept_verbatim(self):
        src = "/* synthesis\n   keep_hierarchy\n\n   yes */\nwire w;\n"
        self.assertEqual(normalize(src), src)

    def test_string_with_escaped_newline_kept(self):
        src = 'initial $display("a \\\n   b");\n'
        self.assertEqual(normalize(src), src)

    def test_escaped_identifier_at_end_of_line(self):
        self.assertEqual(normalize("wire \\foo\\ \nwire b;\n"), "wire \\foo\\ \nwire b;\n")

    def test_macro_continuation(self):
        src = "`define X a \\\n  b\nwire w;\n"
        self.assertEqual(normalize(src), "`define X a \\\nb\nwire w;\n")


if __name__ == "__main__":
    unittest.main()
