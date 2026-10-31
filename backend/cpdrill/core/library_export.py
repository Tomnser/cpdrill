"""The template library as an ICPC team notebook: one Markdown file and one LaTeX file. Pure.

Sections are ordered by title and entries by name, so the same library always exports the
same bytes. Each entry is exported at the version it is given (the service passes the latest).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import groupby


@dataclass(frozen=True)
class NotebookEntry:
    section: str
    name: str
    code: str


def section_title(section: str) -> str:
    """`data-structures` → `Data structures`."""
    words = re.sub(r"[-_]+", " ", section).strip()
    return words[:1].upper() + words[1:]


def _ordered(entries: Iterable[NotebookEntry]) -> list[tuple[str, list[NotebookEntry]]]:
    def section_key(entry: NotebookEntry) -> str:
        return section_title(entry.section).casefold()

    ordered = sorted(entries, key=lambda e: (section_key(e), e.name.casefold(), e.name))
    return [
        (section_title(group[0].section), group)
        for group in (list(items) for _, items in groupby(ordered, key=section_key))
    ]


def _code(code: str) -> str:
    return code.rstrip() + "\n"


# --- Markdown -------------------------------------------------------------------------------


def to_markdown(entries: Sequence[NotebookEntry], title: str) -> str:
    out = [f"# {title}\n"]
    for heading, group in _ordered(entries):
        out.append(f"\n## {heading}\n")
        for entry in group:
            code = _code(entry.code)
            # A fence longer than any backtick run inside the code cannot be closed by it.
            longest = max((len(run) for run in re.findall(r"`+", code)), default=0)
            fence = "`" * max(3, longest + 1)
            out.append(f"\n### {entry.name}\n\n{fence}cpp\n{code}{fence}\n")
    return "".join(out)


# --- LaTeX ----------------------------------------------------------------------------------

LATEX_PREAMBLE = r"""\documentclass[10pt,landscape,twocolumn]{article}
\usepackage[a4paper,landscape,margin=1cm,top=1.2cm,bottom=1.2cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{listings}
\setlength{\columnsep}{0.8cm}
\setlength{\parindent}{0pt}
\lstset{
  language=C++,
  basicstyle=\small\ttfamily,
  columns=flexible,
  keepspaces=true,
  breaklines=true,
  tabsize=4,
  showstringspaces=false,
  aboveskip=2pt,
  belowskip=4pt%LITERATE%
}
"""

_LATEX_SPECIALS = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "^": r"\textasciicircum{}",
    "_": r"\_",
    "%": r"\%",
    "~": r"\textasciitilde{}",
}
_ACCENTS = {"\u0300": "`", "\u0301": "'", "\u0302": "^", "\u0308": '"', "\u0303": "~"}
_END_LISTING = "\\end{lstlisting}"


def latex_escape(text: str) -> str:
    return "".join(_LATEX_SPECIALS.get(char, char) for char in text)


def to_latex(entries: Sequence[NotebookEntry], title: str) -> str:
    """`article`, two columns, landscape, `\\small` monospace listings; section → `\\section`,
    entry → `\\subsection`. Meant for pdflatex."""
    body = []
    for heading, group in _ordered(entries):
        body.append(f"\\section{{{latex_escape(heading)}}}\n")
        for entry in group:
            # The listing ends at the first `\end{lstlisting}`, even inside a C++ comment.
            code = _code(entry.code).replace(_END_LISTING, "\\end {lstlisting}")
            body.append(
                f"\\subsection{{{latex_escape(entry.name)}}}\n"
                f"\\begin{{lstlisting}}\n{code}\\end{{lstlisting}}\n"
            )
    literate = _literate("".join(entry.code for entry in entries))
    preamble = LATEX_PREAMBLE.replace("%LITERATE%", f",\n  literate={literate}" if literate else "")
    return (
        f"{preamble}\n\\begin{{document}}\n\\small\n"
        f"{{\\Large\\bfseries {latex_escape(title)}\\par}}\n\\tableofcontents\n\n"
        + "\n".join(body)
        + "\n\\end{document}\n"
    )


def _literate(code: str) -> str:
    """listings cannot typeset multi-byte UTF-8 under pdflatex: map each non-ASCII character
    in the code to an accent command (è → \\`e) or, failing that, its ASCII fallback."""
    entries = []
    for char in sorted({c for c in code if ord(c) > 127}):
        entries.append(f"{{{char}}}{{{{{_ascii_form(char)}}}}}1")
    return " ".join(entries)


def _ascii_form(char: str) -> str:
    decomposed = unicodedata.normalize("NFD", char)
    if len(decomposed) == 2 and decomposed[0].isascii() and decomposed[1] in _ACCENTS:
        return f"\\{_ACCENTS[decomposed[1]]}{{{decomposed[0]}}}"
    fallback = unicodedata.normalize("NFKD", char).encode("ascii", "ignore").decode()
    return latex_escape(fallback) if fallback.strip() else "?"
