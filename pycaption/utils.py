"""Shared utility functions for pycaption."""

import re


_LINE_TERMINATOR_RE = re.compile("\r\n|\r|\n")


def split_lines(content):
    """Split a line-based caption file at its line terminators: CR, LF or CRLF.

    str.splitlines() also breaks at characters that belong to the text, such as
    U+2028 LINE SEPARATOR. Right before a line terminator, one of those makes
    an empty line, which ends the cue early.

    :type content: str
    :rtype: list[str]
    """
    lines = _LINE_TERMINATOR_RE.split(content)
    if not lines[-1]:
        lines.pop()
    return lines


def is_leaf(element):
    """Return True if element is a BeautifulSoup leaf (NavigableString or <br>).

    :param element: A BeautifulSoup Tag or NavigableString.
    :rtype: bool
    """
    name = getattr(element, "name", None)
    if not name or name == "br":
        return True
    return False


def encode_leading_nbsp(text):
    """Write the leading non-breaking spaces of text as &#160; entities.

    prettify() strips the ends of a paragraph's text, and Python counts U+00A0
    as whitespace, so the indentation of a cue's first line would be lost.

    :type text: str
    :rtype: str
    """
    stripped = text.lstrip("\xa0")
    return "&#160;" * (len(text) - len(stripped)) + stripped
