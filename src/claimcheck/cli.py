"""Command line: `claimcheck ingest`, `claimcheck search`, `claimcheck chunks`."""

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from claimcheck.config import settings
from claimcheck.retrieval.index import PolicyIndex

app = typer.Typer(help="ClaimCheck: check health-insurance claims against your policy.")
console = Console()


@app.command()
def ingest(
    pdf: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    title: Annotated[str, typer.Option(help="Readable name, used in citations")],
    doc_id: Annotated[str | None, typer.Option(help="Defaults to a slug of the title")] = None,
    rebuild: Annotated[bool, typer.Option(help="Delete the whole index first")] = False,
):
    """Parse a policy or regulation PDF into clause chunks and index them."""
    if rebuild:
        PolicyIndex.wipe(settings)
    index = PolicyIndex(settings)
    with console.status(f"Ingesting {pdf.name}…"):
        chunks = index.ingest_pdf(pdf, title, doc_id)
    with_ids = sum(1 for c in chunks if c.clause_id)
    console.print(
        f"[green]Indexed {len(chunks)} chunks[/] from {pdf.name} "
        f"({with_ids} tied to a clause number) as doc_id=[bold]{chunks[0].doc_id}[/]"
    )
    index.close()


@app.command()
def search(
    query: str,
    doc: Annotated[list[str] | None, typer.Option(help="Limit to these doc_ids")] = None,
    k: Annotated[int, typer.Option("--k", "-k", help="Results to show")] = 5,
):
    """Hybrid search (BM25 + dense + rerank) over indexed documents."""
    index = PolicyIndex(settings)
    hits = index.search(query, doc, k)
    for i, h in enumerate(hits, 1):
        console.rule(f"[bold]{i}. {h.chunk.citation}[/]  score={h.score:.4f}  {h.sources}")
        console.print(" > ".join(h.chunk.heading_path), style="cyan")
        console.print(h.chunk.text[:700] + ("…" if len(h.chunk.text) > 700 else ""))
    index.close()


@app.command()
def chunks(doc_id: str, limit: int = 40):
    """Show how a document was chunked: the first thing to check when retrieval misses."""
    index = PolicyIndex(settings)
    table = Table("id", "clause", "pages", "heading path", "chars")
    for c in index.chunks(doc_id)[:limit]:
        table.add_row(
            c.chunk_id.split(":")[-1],
            c.clause_id or "-",
            f"{c.page_start}-{c.page_end}",
            " > ".join(c.heading_path)[:70],
            str(len(c.text)),
        )
    console.print(table)
    index.close()


@app.command()
def docs():
    """List indexed documents."""
    index = PolicyIndex(settings)
    for doc_id, title in index.documents().items():
        console.print(f"{doc_id:30} {title}  ({len(index.chunks(doc_id))} chunks)")
    index.close()


if __name__ == "__main__":
    app()
