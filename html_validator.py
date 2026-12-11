"""HTML File Validator (DSA assignment).

Usage: python html_validator.py <file.html>

Tokenizes an HTML file by hand and validates tag nesting with a
stack implemented as a singly linked list.
"""

import sys
from bisect import bisect_right

VOID = {"br", "hr", "img", "meta", "link", "input"}
WS = " \t\r\n\f"


# --------------------------------------------------------------------
# Stack (linked list): push, pop, peek, is_empty
# --------------------------------------------------------------------
class _Node:
    def __init__(self, name, line, nxt):
        self.name = name
        self.line = line
        self.next = nxt


class Stack:
    def __init__(self):
        self._top = None

    def push(self, name, line):
        self._top = _Node(name, line, self._top)

    def pop(self):
        if self._top is None:
            raise IndexError("pop from empty stack")
        node = self._top
        self._top = node.next
        return node.name, node.line

    def peek(self):
        if self._top is None:
            raise IndexError("peek at empty stack")
        return self._top.name, self._top.line

    def is_empty(self):
        return self._top is None


# --------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------
class HTMLError(Exception):
    def __init__(self, line, message):
        super().__init__(message)
        self.line = line
        self.message = message


# --------------------------------------------------------------------
# Tokenizer
# Tokens: (kind, value, line)
#   ("text", str, line)           ("comment", None, line)
#   ("doctype", None, line)       ("close", name, line)
#   ("open", (name, self_closing), line)
# --------------------------------------------------------------------
class Tokenizer:
    def __init__(self, src):
        self.src = src
        self.n = len(src)
        self.newlines = [i for i, c in enumerate(src) if c == "\n"]

    def line_of(self, pos):
        return bisect_right(self.newlines, pos - 1) + 1 if pos > 0 else 1

    def tokens(self):
        s, n, i = self.src, self.n, 0
        while i < n:
            if s[i] != "<":
                j = s.find("<", i)
                if j == -1:
                    j = n
                yield ("text", s[i:j], self.line_of(i))
                i = j
                continue

            start = i
            line = self.line_of(start)

            if s.startswith("<!--", i):
                end = s.find("-->", i + 4)
                if end == -1:
                    raise HTMLError(line, "Unterminated comment (missing -->)")
                yield ("comment", None, line)
                i = end + 3
            elif s.startswith("<!", i):
                end = self._find_gt(i + 2)
                if end == -1:
                    raise HTMLError(line, "Unterminated <! declaration")
                body = s[i + 2:end]
                parts = body.split()
                if len(parts) == 2 and parts[0].lower() == "doctype" \
                        and parts[1].lower() == "html":
                    yield ("doctype", None, line)
                else:
                    raise HTMLError(line, "Malformed declaration; only "
                                          "<!DOCTYPE html> is supported")
                i = end + 1
            elif s.startswith("</", i):
                i = self._closing_tag(i, line)
                yield self._pending
            elif i + 1 < n and s[i + 1].isalpha():
                i = self._opening_tag(i, line)
                yield self._pending
            else:
                raise HTMLError(line, "Literal '<' in text; write it as &lt;")

    def _find_gt(self, i):
        return self.src.find(">", i)

    @staticmethod
    def _is_name_char(c):
        return c.isalnum() or c == "-"

    def _read_name(self, i):
        j = i
        while j < self.n and self._is_name_char(self.src[j]):
            j += 1
        return self.src[i:j].lower(), j

    def _closing_tag(self, i, line):
        s, n = self.src, self.n
        if i + 2 >= n or not s[i + 2].isalpha():
            raise HTMLError(line, "Malformed closing tag")
        name, j = self._read_name(i + 2)
        while j < n and s[j] in WS:
            j += 1
        if j >= n:
            raise HTMLError(line, "Unfinished closing tag </%s" % name)
        if s[j] != ">":
            raise HTMLError(line, "Malformed closing tag </%s>" % name)
        self._pending = ("close", name, line)
        return j + 1

    def _opening_tag(self, i, line):
        s, n = self.src, self.n
        name, j = self._read_name(i + 1)
        unfinished = HTMLError(line, "Unfinished tag <%s>" % name)
        if j < n and not (s[j] in WS or s[j] in "/>"):
            raise HTMLError(line, "Malformed tag <%s>: invalid character %r"
                            % (name, s[j]))
        self_closing = False
        while True:
            while j < n and s[j] in WS:
                j += 1
            if j >= n:
                raise unfinished
            c = s[j]
            if c == ">":
                j += 1
                break
            if c == "/":
                if j + 1 < n and s[j + 1] == ">":
                    self_closing = True
                    j += 2
                    break
                if j + 1 >= n:
                    raise unfinished
                raise HTMLError(line, "Malformed tag <%s>: stray '/'" % name)
            # attribute name
            k = j
            while k < n and s[k] not in WS and s[k] not in "=>/\"'<":
                k += 1
            if k == j:
                raise HTMLError(line, "Malformed attribute in <%s>" % name)
            j = k
            m = j
            while m < n and s[m] in WS:
                m += 1
            if m < n and s[m] == "=":
                m += 1
                while m < n and s[m] in WS:
                    m += 1
                if m >= n:
                    raise unfinished
                q = s[m]
                if q not in "\"'":
                    raise HTMLError(line, "Attribute value in <%s> must be "
                                          "quoted" % name)
                end = s.find(q, m + 1)
                if end == -1:
                    raise HTMLError(line, "Unterminated attribute value in "
                                          "<%s>" % name)
                j = end + 1
                if j < n and not (s[j] in WS or s[j] in "/>"):
                    raise HTMLError(line, "Malformed tag <%s>: expected space "
                                          "after attribute value" % name)
        self._pending = ("open", (name, self_closing), line)
        return j


# --------------------------------------------------------------------
# Validator
# --------------------------------------------------------------------
def validate(src):
    """Return None if valid, else raise HTMLError for the first problem."""
    tok = Tokenizer(src)
    stack = Stack()
    doctype_seen = False
    root_seen = False
    root_closed = False
    html_children = []

    for kind, val, line in tok.tokens():
        if kind == "comment":
            continue

        if kind == "doctype":
            if doctype_seen:
                raise HTMLError(line, "Duplicate <!DOCTYPE html>")
            if root_seen:
                raise HTMLError(line, "<!DOCTYPE html> must come before <html>")
            doctype_seen = True

        elif kind == "text":
            if val.strip(WS) == "":
                continue
            if stack.is_empty():
                raise HTMLError(line, "Text is not allowed outside <html>")
            top, _ = stack.peek()
            if top in ("html", "head"):
                raise HTMLError(line, "Text is not allowed directly inside "
                                      "<%s>" % top)

        elif kind == "open":
            name, self_closing = val
            if not doctype_seen:
                raise HTMLError(line, "Missing <!DOCTYPE html> before <%s>"
                                % name)
            if self_closing and name not in VOID:
                raise HTMLError(line, "<%s/> is not allowed; <%s> needs an "
                                      "explicit closing tag" % (name, name))
            if stack.is_empty():
                if root_closed:
                    raise HTMLError(line, "Only one root <html> is allowed")
                if name != "html":
                    raise HTMLError(line, "Expected <html> as root, found <%s>"
                                    % name)
                root_seen = True
            else:
                parent, _ = stack.peek()
                if name == "html":
                    raise HTMLError(line, "<html> may only be the root element")
                if parent == "html":
                    expected = "head" if len(html_children) == 0 else (
                        "body" if len(html_children) == 1 else None)
                    if expected is None:
                        raise HTMLError(line, "<html> must have exactly two "
                                              "children; unexpected <%s>" % name)
                    if name != expected:
                        raise HTMLError(line, "Expected <%s> as child of "
                                              "<html>, found <%s>"
                                        % (expected, name))
                    html_children.append(name)
                elif name in ("head", "body"):
                    raise HTMLError(line, "<%s> is only allowed as a direct "
                                          "child of <html>" % name)
            if name not in VOID:
                stack.push(name, line)

        elif kind == "close":
            name = val
            if name in VOID:
                raise HTMLError(line, "Void element <%s> must not have a "
                                      "closing tag" % name)
            if stack.is_empty():
                raise HTMLError(line, "Unexpected closing tag </%s> with no "
                                      "open element" % name)
            top, _ = stack.peek()
            if top != name:
                raise HTMLError(line, "Expected </%s>, found </%s>"
                                % (top, name))
            stack.pop()
            if name == "html":
                if html_children != ["head", "body"]:
                    raise HTMLError(line, "<html> must contain <head> then "
                                          "<body>")
                root_closed = True

    last_line = tok.line_of(len(src)) if src else 1
    if not stack.is_empty():
        name, line = stack.peek()
        raise HTMLError(line, "Unclosed tag <%s>" % name)
    if not doctype_seen:
        raise HTMLError(last_line, "Missing <!DOCTYPE html>")
    if not root_seen:
        raise HTMLError(last_line, "Missing <html> root element")


def main(argv):
    if len(argv) != 2:
        print("Usage: python html_validator.py <file.html>")
        return 2
    path = argv[1]
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            src = f.read()
    except FileNotFoundError:
        print("Error: file not found: %s" % path)
        return 2
    except UnicodeDecodeError:
        print("Error: %s is not valid UTF-8" % path)
        return 2
    except OSError as e:
        print("Error: cannot read %s (%s)" % (path, e.strerror or e))
        return 2

    try:
        validate(src)
    except HTMLError as e:
        print("Line %d: %s" % (e.line, e.message))
        return 1
    print("Valid HTML under the assignment rules")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

    """ Name: Eftiom Asefa 
        ID: UGR/1565/17 """
