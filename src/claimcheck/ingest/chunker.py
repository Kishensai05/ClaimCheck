"""Clause-aware chunking for insurance policy wordings.

Policy documents are legal text organised as numbered clauses ("4.1.2"), sections
("SECTION C") and IRDAI-standardised exclusion codes ("Excl03"). Splitting them every N
characters cuts conditions off from the clause they belong to (e.g. "subject to a
waiting period of 24 months" ends up separated from "Cataract"). So instead:

1. find clause boundaries from numbering and layout (bold / larger font),
2. make one chunk per clause, carrying its heading path for context and citation,
3. only split a clause when it is longer than `max_chars`, with overlap.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from claimcheck.ingest.pdf_parser import Line
from claimcheck.models import Chunk

_NUMBERED = re.compile(r"^(?P<num>\d{1,2}(?:\.\d{1,2}){0,3})\.?\)?\s+(?P<rest>[A-Z(\"'].*)$")
_SECTION = re.compile(
    r"^(?P<kind>SECTION|Section|PART|Part)\s+(?P<num>[A-Z0-9IVX]{1,4})\b[\s:.\-\u2013]*(?P<rest>.*)$"
)
_EXCL = re.compile(
    r"^(?:Code\s*[-\u2013:]\s*)?(?P<num>Excl\s?\d{2})\b[\s:.\-\u2013)]*(?P<rest>.*)$", re.I
)
# Words that follow a number in running text ("2 Lakh", "30 Days"), not a clause title.
_UNIT_WORDS = {
    "lakh",
    "lakhs",
    "crore",
    "days",
    "day",
    "months",
    "month",
    "years",
    "year",
    "hours",
    "hrs",
    "percent",
    "per",
    "times",
    "rs",
    "inr",
}
# A line starting with a number right after these words is a wrapped reference, not a clause.
_REFERENCE_TAILS = ("clause", "section", "sections", "clauses", "of", "under", "para", "and", "or")


@dataclass
class _Clause:
    clause_id: str | None
    title: str
    path: list[str]
    page_start: int
    heading: str = ""  # the clause's own heading line, kept out of `lines` (the body)
    lines: list[str] = field(default_factory=list)
    page_end: int = 0


def _is_quantity(num: str, rest: str) -> bool:
    """'10 Lakh per year', '30 days', '1.5 lakh': a number in running text, not a clause.
    '3.3 Day Care Treatment' is a clause: dotted number followed by a capitalised word."""
    word = rest.split()[0].strip(".,;:")
    if word.lower() not in _UNIT_WORDS:
        return False
    return "." not in num or word.islower()


def _body_size(lines: list[Line]) -> float:
    counts = Counter(ln.size for ln in lines)
    return counts.most_common(1)[0][0] if counts else 10.0


def _short_title(rest: str) -> str:
    """Title for a clause whose number starts a body paragraph: text before ':' or the
    first few words."""
    head, sep, _ = rest.partition(":")
    if sep and len(head) <= 80:
        return head.strip()
    words = rest.split()
    return " ".join(words[:8]) + ("…" if len(words) > 8 else "")


def _is_heading_style(line: Line, body: float) -> bool:
    return line.bold or line.size >= body + 1.0


def chunk_lines(
    lines: list[Line],
    doc_id: str,
    doc_title: str,
    max_chars: int = 1600,
    overlap_chars: int = 200,
) -> list[Chunk]:
    body = _body_size(lines)
    clauses: list[_Clause] = []
    section_title: str | None = None
    numbered_titles: dict[str, str] = {}
    current = _Clause(None, "Preamble", [], lines[0].page if lines else 1)
    prev_text = ""

    def start(clause_id: str | None, title: str, path: list[str], page: int, heading: str) -> None:
        nonlocal current
        clauses.append(current)
        current = _Clause(clause_id, title, path, page, heading)

    for ln in lines:
        text = ln.text
        heading_style = _is_heading_style(ln, body)
        wrapped_ref = prev_text.lower().rstrip(" ,").endswith(_REFERENCE_TAILS)

        if (m := _SECTION.match(text)) and (heading_style or text.isupper()):
            rest = m["rest"].strip()
            section_title = f"{m['kind'].title()} {m['num']}" + (f": {rest}" if rest else "")
            numbered_titles.clear()
            start(None, section_title, [section_title], ln.page, text)

        elif (m := _EXCL.match(text)) and not wrapped_ref:
            code = m["num"].replace(" ", "").capitalize()  # "EXCL 03" -> "Excl03"
            rest = m["rest"].strip()
            title = f"{code} {_short_title(rest)}".strip() if rest else code
            start(code, title, [p for p in [section_title, title] if p], ln.page, "")
            current.lines.append(text)

        elif (
            (m := _NUMBERED.match(text))
            and not wrapped_ref
            and not _is_quantity(m["num"], m["rest"])
            and ("." in m["num"] or heading_style)
        ):
            num, rest = m["num"], m["rest"].strip()
            is_heading_line = heading_style and len(rest) <= 120
            title = rest if is_heading_line else _short_title(rest)
            numbered_titles[num] = title
            parts = num.split(".")
            parents = [".".join(parts[:i]) for i in range(1, len(parts))]
            path = [p for p in [section_title] if p]
            path += [f"{p} {numbered_titles[p]}" for p in parents if p in numbered_titles]
            path.append(f"{num} {title}")
            if is_heading_line:
                start(num, title, path, ln.page, f"{num} {rest}")
            else:  # a body paragraph that starts with its own clause number
                start(num, title, path, ln.page, "")
                current.lines.append(text)

        elif heading_style and text.isupper() and len(text) <= 80:
            # Unnumbered ALL-CAPS heading, e.g. "DEFINITIONS" or "EXCLUSIONS".
            section_title = text.title()
            numbered_titles.clear()
            start(None, section_title, [section_title], ln.page, text)

        else:
            current.lines.append(text)

        current.page_end = ln.page
        prev_text = text

    clauses.append(current)

    chunks: list[Chunk] = []
    for clause in clauses:
        body = _join(clause.lines)
        if not body:
            continue  # bare heading: its title lives on in its children's heading paths
        text = f"{clause.heading}\n{body}" if clause.heading else body
        for piece in _split(text, max_chars, overlap_chars):
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}:{len(chunks):04d}",
                    doc_id=doc_id,
                    doc_title=doc_title,
                    clause_id=clause.clause_id,
                    heading_path=clause.path,
                    page_start=clause.page_start,
                    page_end=max(clause.page_end, clause.page_start),
                    text=piece,
                )
            )
    return chunks


def _join(lines: list[str]) -> str:
    """Join PDF lines, mending words hyphenated across line breaks."""
    out = ""
    for line in lines:
        if out.endswith("-") and line[:1].islower():
            out = out[:-1] + line
        else:
            out = f"{out} {line}" if out else line
    return out.strip()


def _split(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = re.split(r"(?<=[.;:])\s+(?=[A-Z(\d])", text)
    pieces, buf = [], ""
    for sent in sentences:
        while len(sent) > max_chars:  # a single run-on "sentence": hard split
            pieces.append((buf + " " + sent[:max_chars]).strip() if buf else sent[:max_chars])
            buf, sent = "", sent[max_chars - overlap :]
        if buf and len(buf) + 1 + len(sent) > max_chars:
            pieces.append(buf)
            buf = buf[-overlap:].split(" ", 1)[-1] + " " + sent  # carry overlap, word-aligned
        else:
            buf = f"{buf} {sent}" if buf else sent
    if buf:
        pieces.append(buf)
    return pieces
