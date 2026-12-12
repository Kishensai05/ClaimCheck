"""Core data types shared across ingestion, retrieval and the agent."""

from pydantic import BaseModel, Field


class Chunk(BaseModel):
    """One retrievable unit: usually a single clause of a policy document."""

    chunk_id: str
    doc_id: str
    doc_title: str
    clause_id: str | None = Field(None, description="e.g. '4.1.2' or 'Excl03'")
    heading_path: list[str] = Field(default_factory=list, description="Section > clause titles")
    page_start: int
    page_end: int
    text: str

    @property
    def citation(self) -> str:
        where = f"clause {self.clause_id}" if self.clause_id else "untitled section"
        pages = (
            f"p.{self.page_start}"
            if self.page_start == self.page_end
            else f"pp.{self.page_start}-{self.page_end}"
        )
        return f"{self.doc_title}, {where}, {pages}"

    def contextual_text(self) -> str:
        """Text used for indexing: the heading path is prepended so a short clause such as
        'Limited to 1% of Sum Insured per day' still carries the words 'Room Rent'."""
        header = " > ".join(self.heading_path)
        return f"[{self.doc_title}] {header}\n{self.text}" if header else self.text


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float
    sources: dict[str, float] = Field(
        default_factory=dict, description="Rank in each retriever, e.g. {'bm25': 1, 'dense': 4}"
    )
