"""Team-notebook export: Markdown and LaTeX rendering of the template library."""

from __future__ import annotations

from cpdrill.core.library_export import (
    NotebookEntry,
    latex_escape,
    section_title,
    to_latex,
    to_markdown,
)

DSU = NotebookEntry("data-structures", "DSU", "struct DSU {};\n\n\n")
FENWICK = NotebookEntry("data-structures", "Fenwick", "struct BIT {};")
DIJKSTRA = NotebookEntry("graphs", "Dijkstra", "void dijkstra() {}")


def test_section_titles() -> None:
    assert section_title("data-structures") == "Data structures"
    assert section_title("graphs") == "Graphs"
    assert section_title("number_theory") == "Number theory"


def test_markdown_groups_sections_and_sorts_entries() -> None:
    text = to_markdown([DIJKSTRA, FENWICK, DSU], "Notebook")
    assert text == (
        "# Notebook\n"
        "\n## Data structures\n"
        "\n### DSU\n\n```cpp\nstruct DSU {};\n```\n"
        "\n### Fenwick\n\n```cpp\nstruct BIT {};\n```\n"
        "\n## Graphs\n"
        "\n### Dijkstra\n\n```cpp\nvoid dijkstra() {}\n```\n"
    )


def test_markdown_fence_outlasts_backticks_in_code() -> None:
    entry = NotebookEntry("misc", "Raw", 'auto s = R"(```)";')
    assert "\n````cpp\n" in to_markdown([entry], "N")
    assert to_markdown([entry], "N").endswith("\n````\n")


def test_markdown_of_an_empty_library() -> None:
    assert to_markdown([], "Notebook") == "# Notebook\n"


def test_latex_layout() -> None:
    text = to_latex([DIJKSTRA, DSU], "Team notebook")
    assert text.startswith("\\documentclass[10pt,landscape,twocolumn]{article}")
    assert "\\usepackage{listings}" in text
    assert "basicstyle=\\small\\ttfamily" in text
    assert "literate" not in text  # ASCII only
    body = text[text.index("\\begin{document}") :]
    assert body.index("\\section{Data structures}") < body.index("\\subsection{DSU}")
    assert body.index("\\subsection{DSU}") < body.index("\\section{Graphs}")
    assert "\\begin{lstlisting}\nstruct DSU {};\n\\end{lstlisting}" in body
    assert text.endswith("\\end{document}\n")
    assert text.count("\\begin{lstlisting}") == text.count("\\end{lstlisting}") == 2


def test_latex_escapes_names_but_not_code() -> None:
    entry = NotebookEntry("a_b", "Sum & 100% #1", "int x = a_b % 3; // {}&#")
    text = to_latex([entry], "T")
    assert "\\section{A b}" in text
    assert "\\subsection{Sum \\& 100\\% \\#1}" in text
    assert "int x = a_b % 3; // {}&#\n" in text
    assert latex_escape("\\~^$") == ("\\textbackslash{}\\textasciitilde{}\\textasciicircum{}\\$")


def test_latex_cannot_be_closed_from_inside_the_code() -> None:
    entry = NotebookEntry("misc", "Trap", "// \\end{lstlisting}\nint x;")
    text = to_latex([entry], "T")
    assert "// \\end {lstlisting}\nint x;\n\\end{lstlisting}" in text


def test_latex_maps_non_ascii_code_for_pdflatex() -> None:
    entry = NotebookEntry("misc", "Comments", "// è perché →\nint x;")
    text = to_latex([entry], "T")
    assert "{è}{{\\`{e}}}1" in text
    assert "{é}{{\\'{e}}}1" in text
    assert "{→}{{?}}1" in text
