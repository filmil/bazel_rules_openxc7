# SPDX-License-Identifier: Apache-2.0
"""Writes a Verilog or SystemVerilog file without its comments.

vivado_synthesis runs this on every Verilog and SystemVerilog source when
`normalize_sources` is set, and gives Yosys the output instead of the
source. An edit that changes only comments, or only trailing whitespace,
then produces the same output as before. Bazel finds the synthesis action
unchanged and takes its result from the cache.

What the output keeps:

- Pragma comments, verbatim. A comment whose text starts with `synthesis`,
  `synopsys`, `pragma`, `translate_off`, `translate_on` or `yosys`
  changes what synthesis does, so it stays.
- String literals and escaped identifiers, verbatim, so `//` inside them
  is not taken for a comment.

What it changes:

- Ordinary comments are removed.
- Each run of spaces and tabs becomes one space, and indentation and
  trailing whitespace are removed.
- Empty lines are removed, except one that ends a macro continued with a
  backslash.

So a comment, a blank line or a change of indentation leaves the output
unchanged. Line numbers are not kept: Yosys's messages give lines of the
normalized copy, which is a readable file in the target's output
directory.

Usage: hdl_normalize.py <input> <output>
"""

import re
import sys

# A comment that starts with one of these words affects synthesis.
_PRAGMA = re.compile(
    r"\s*(synthesis|synopsys|pragma|translate_off|translate_on|yosys)\b",
    re.IGNORECASE,
)


def _is_pragma(body):
    """Tells whether a comment's text is a synthesis pragma.

    Args:
        body: the comment's text, without its `//` or `/*` and `*/`.

    Returns:
        True if the comment must be kept.
    """
    return _PRAGMA.match(body) is not None


def normalize(text):
    """Removes the comments that do not affect synthesis.

    Args:
        text: the contents of a Verilog or SystemVerilog file.

    Returns:
        The file without ordinary comments, empty lines and extra
        whitespace.
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if c == '"':
            # A string literal, up to the closing quote; `\"` does not close
            # it. An unterminated string runs to the end of the line.
            j = i + 1
            while j < n and text[j] not in '"\n':
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n) if j < n and text[j] == '"' else j
            out.append(text[i:j])
            i = j
        elif c == "\\":
            # An escaped identifier runs to the next whitespace.
            j = i + 1
            while j < n and not text[j].isspace():
                j += 1
            out.append(text[i:j])
            i = j
        elif two == "//":
            j = text.find("\n", i)
            j = n if j < 0 else j
            if _is_pragma(text[i + 2:j]):
                out.append(text[i:j])
            i = j
        elif two == "/*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            comment = text[i:j]
            if _is_pragma(comment[2:]):
                out.append(comment)
            else:
                if "\n" in comment:
                    out.append("\n")
                elif not (out and out[-1].endswith(" ")):
                    out.append(" ")
            i = j
        elif c in " \t":
            j = i
            while j < n and text[j] in " \t":
                j += 1
            if not (out and out[-1].endswith(" ")):
                out.append(" ")
            i = j
        else:
            out.append(c)
            i += 1
    kept = []
    for line in "".join(out).split("\n"):
        line = line.strip(" ")
        if line or (kept and kept[-1].endswith("\\")):
            kept.append(line)
    return "\n".join(kept) + "\n" if kept else ""


def main(argv):
    """Normalizes one file.

    Args:
        argv: the program name, the input path and the output path.

    Returns:
        The process exit status: 0 on success, 2 on a usage error.
    """
    if len(argv) != 3:
        sys.stderr.write("usage: hdl_normalize.py <input> <output>\n")
        return 2
    with open(argv[1], encoding="utf-8", errors="surrogateescape") as f:
        text = f.read()
    with open(argv[2], "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(normalize(text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
