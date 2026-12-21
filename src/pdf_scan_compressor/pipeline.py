"""Compression pipeline for a single PDF."""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Result:
    source: Path
    output: Path
    size_before: int
    size_after: int


def output_path_for(source: Path) -> Path:
    """book.pdf -> book.compressed.pdf, next to the original."""
    return source.with_name(f"{source.stem}.compressed.pdf")

def compress_pdf(source: Path, lang: str = "spa+eng") -> Result:
    """Render pages, run OCR, recode into layered PDF, clean up temp files."""
    raise NotImplementedError
