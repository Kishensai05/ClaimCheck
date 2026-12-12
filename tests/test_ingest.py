from claimcheck.ingest.chunker import chunk_lines
from claimcheck.ingest.pdf_parser import Line, extract_lines


def test_headers_and_page_numbers_removed(sample_pdf):
    texts = [ln.text for ln in extract_lines(sample_pdf)]
    assert not any("UIN: DEMO-HLT-0001" in t for t in texts)
    assert not any(t.startswith("Page ") and " of " in t for t in texts)


def test_one_chunk_per_clause_with_paths(index):
    by_clause = {c.clause_id: c for c in index.chunks("demo")}
    for cid in ["2.1", "2.3", "3.1.1", "3.1.2", "4.2", "4.3", "6.1", "7.2", "Excl02", "Excl12"]:
        assert cid in by_clause, f"missing clause {cid}"

    room = by_clause["3.1.1"]
    assert room.heading_path == [
        "Section C: BENEFITS COVERED",
        "3.1 In-patient Hospitalisation",
        "3.1.1 Room Rent",
    ]
    assert "1% of the Sum Insured" in room.text
    assert "ICU" in room.text and "Proportionate" not in room.text  # no bleed into 3.1.2

    excl = by_clause["Excl08"]
    assert excl.heading_path[0] == "Section E: EXCLUSIONS"
    assert "Excl08 Cosmetic or plastic surgery" in excl.heading_path[-1]


def test_wrapped_reference_is_not_a_new_clause(index):
    # "...admissible under clause 3.1 of this Policy" must stay inside 3.2.
    pre_post = [c for c in index.chunks("demo") if c.clause_id == "3.2"]
    assert len(pre_post) == 1 and "60 days" in pre_post[0].text
    assert sum(c.clause_id == "3.1" for c in index.chunks("demo")) == 1


def test_citation_format(index):
    c = next(c for c in index.chunks("demo") if c.clause_id == "4.2")
    assert c.citation.startswith("Demo Health Policy, clause 4.2, p.")


def _line(text, bold=False, size=10.0, page=1):
    return Line(text, page, size, bold, 0, 0)


def test_numbers_in_running_text_are_not_clauses():
    lines = [
        _line("1 Benefits", bold=True),
        _line("Sum insured options are 5 lakh or"),
        _line("10 Lakh per policy year, and claims within"),
        _line("30 days are excluded."),
    ]
    chunks = chunk_lines(lines, "d", "D")
    assert [c.clause_id for c in chunks] == ["1"]
    assert "10 Lakh per policy year" in chunks[0].text


def test_long_clause_is_split_with_overlap():
    body = " ".join(f"Sentence number {i} about coverage terms." for i in range(120))
    chunks = chunk_lines(
        [_line("5.1 Long clause", bold=True), _line(body)],
        "d",
        "D",
        max_chars=500,
        overlap_chars=100,
    )
    assert len(chunks) > 1
    assert all(c.clause_id == "5.1" and len(c.text) <= 600 for c in chunks)
    assert chunks[0].text[-40:].split()[-1] in chunks[1].text  # overlap carried over


def test_every_clause_of_the_sample_is_found(index):
    # Regression: "3.3 Day Care Treatment" was once rejected because "day" is a unit word.
    found = {c.clause_id for c in index.chunks("demo") if c.clause_id}
    expected = {
        "2.1",
        "2.2",
        "2.3",
        "2.4",
        "3.1",
        "3.1.1",
        "3.1.2",
        "3.2",
        "3.3",
        "3.4",
        "4.1",
        "4.2",
        "4.3",
        "Excl02",
        "Excl03",
        "Excl04",
        "Excl08",
        "Excl12",
        "6.1",
        "6.2",
        "7.1",
        "7.2",
        "7.3",
    }
    assert found == expected


def test_no_heading_only_chunks(index):
    # Regression: bare "SECTION B: DEFINITIONS" lines used to become 22-char chunks.
    assert all(len(c.text) > 60 for c in index.chunks("demo"))


def test_quantity_vs_clause_heading():
    from claimcheck.ingest.chunker import _is_quantity

    assert _is_quantity("10", "Lakh per policy year")
    assert _is_quantity("1.5", "lakh sum insured")
    assert not _is_quantity("3.3", "Day Care Treatment")
    assert not _is_quantity("4", "Waiting Periods")
