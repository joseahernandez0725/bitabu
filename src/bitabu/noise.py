"""Changes that do not change the code: spacing, comments, and a statement split over more or fewer lines.

A line is read as its code tokens, without comments (by the file's extension). Lines whose tokens are the same on both
sides of a change are noise. Rules measured in CoordiBu on Apache Kafka. Limits, on purpose: this is a scanner, not a
parser, so when it is unsure (a quote inside a JavaScript regular expression, a `#` right after a word) it reads the
text as code, and the change counts.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

C_LIKE = {"line": "//", "block": True, "multi": ("`",)}
CSS = {"line": "", "block": True, "multi": ()}
HASH = {"line": "#", "block": False, "multi": ()}
PYTHON = {"line": "#", "block": False, "multi": ('"""', "'''")}
NONE = {"line": "", "block": False, "multi": ()}
STYLES = {ext: C_LIKE for ext in ("java kt kts scala groovy gradle js jsx mjs cjs ts tsx mts cts c h cc cpp cxx hh hpp "
                                  "cs go rs swift php dart proto").split()}
STYLES |= {ext: HASH for ext in "sh bash zsh rb pl r yaml yml toml cfg conf ini mk cmake".split()}
STYLES |= {"py": PYTHON, "pyi": PYTHON, "css": CSS, "scss": C_LIKE, "less": C_LIKE}
WORD = re.compile(r"\w+")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)
BIG_HUNK = 1_000_000             # old lines x new lines: a larger hunk is only compared whole


def style_for(path: str) -> dict:
    name = path.rsplit("/", 1)[-1].lower()
    if name in ("makefile", "dockerfile"):
        return HASH
    return STYLES.get(name.rsplit(".", 1)[-1], NONE) if "." in name else NONE


def code_lines(text: str, path: str) -> list[tuple[str, ...]]:
    """The code tokens of each line; empty for a blank line or one with only a comment."""
    style = style_for(path)
    out, inside = [], ""         # inside: the mark that ends the comment or string still open from the line before
    for number, line in enumerate(text.split("\n")):
        tokens: list[str] = []
        i = 0
        if inside:
            end = line.find(inside)
            stop = len(line) if end < 0 else end + len(inside)
            if inside != "*/" and line[:stop].strip():
                tokens.append(line[:stop].rstrip())
            i, inside = stop, inside if end < 0 else ""
        while i < len(line):
            ch = line[i]
            if ch.isspace():
                i += 1
                continue
            before = line[i - 1] if i else " "
            if style["line"] and line.startswith(style["line"], i) and not (number == 0 and line.startswith("#!")):
                if before.isspace() if style["line"] == "#" else before not in "\\:":
                    break
            if style["block"] and line.startswith("/*", i) and before != "\\":
                end = line.find("*/", i + 2)
                if end < 0:
                    inside = "*/"
                    break
                i = end + 2
                continue
            mark = next((m for m in style["multi"] if line.startswith(m, i)), "")
            if mark:
                end = _closing(line, mark, i + len(mark))
                tokens.append(line[i:end] if end else line[i:].rstrip())
                if not end:
                    inside = mark
                    break
                i = end
                continue
            if ch in "\"'":
                end = _closing(line, ch, i + 1) or len(line)
                tokens.append(line[i:end].rstrip())
                i = end
                continue
            word = WORD.match(line, i)
            tokens.append(word.group(0) if word else ch)
            i = word.end() if word else i + 1
        out.append(tuple(tokens))
    return out


def _closing(line: str, mark: str, i: int) -> int:
    """The position after the mark that closes a string opened before `i`; 0 when this line does not close it."""
    while i < len(line):
        if line[i] == "\\":
            i += 2
        elif line.startswith(mark, i):
            return i + len(mark)
        else:
            i += 1
    return 0


def _joined(lines: list[tuple[str, ...]]) -> list[str]:
    return [t for line in lines for t in line]


def noise(old: str, new: str, diff: str, path: str) -> tuple[set[int], set[int]]:
    """Lines of `old` and lines of `new` (1-based) that `diff` (git diff -U0 between them) shows as changed although
    their code is the same."""
    was, now = code_lines(old, path), code_lines(new, path)
    old_noise: set[int] = set()
    new_noise: set[int] = set()
    for h in HUNK.finditer(diff):
        a, b, c, d = (int(x) if x is not None else 1 for x in h.groups())
        olds = [n for n in range(a, a + b) if n <= len(was)]
        news = [n for n in range(c, c + d) if n <= len(now)]
        if _joined([was[n - 1] for n in olds]) == _joined([now[n - 1] for n in news]):
            old_noise |= set(olds)
            new_noise |= set(news)
            continue
        old_noise |= {n for n in olds if not was[n - 1]}
        new_noise |= {n for n in news if not now[n - 1]}
        olds = [n for n in olds if was[n - 1]]
        news = [n for n in news if now[n - 1]]
        if not olds or not news or len(olds) * len(news) > BIG_HUNK:
            continue
        x, y = [was[n - 1] for n in olds], [now[n - 1] for n in news]
        for op, i1, i2, j1, j2 in SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if op == "equal" or (op == "replace" and _joined(x[i1:i2]) == _joined(y[j1:j2])):
                old_noise |= set(olds[i1:i2])
                new_noise |= set(news[j1:j2])
    return old_noise, new_noise
