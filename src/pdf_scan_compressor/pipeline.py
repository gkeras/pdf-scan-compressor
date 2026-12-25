"""Compression pipeline for a single PDF."""

from dataclasses import dataclass
from pathlib import Path
import subprocess


class PipelineError(RuntimeError):
    """Raised when a compression pipeline step fails."""


@dataclass
class Result:
    source: Path
    output: Path
    size_before: int
    size_after: int


def run_command(args: list[str]) -> str:
    """Run an external command without a shell, returning stdout or raising PipelineError."""
    program = args[0]
    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise PipelineError(f"{program} not found") from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit code {completed.returncode}"
        raise PipelineError(f"{program} failed: {detail}")

    return completed.stdout


def format_bytes(num_bytes: int) -> str:
    """Format a byte count as B, KB, or MB."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    kb = num_bytes / 1024
    if kb < 1024:
        return f"{kb:.1f} KB"
    mb = kb / 1024
    return f"{mb:.1f} MB"


def format_summary(result: Result) -> str:
    """Format a one-line summary for a completed compression result."""
    before = format_bytes(result.size_before)
    after = format_bytes(result.size_after)
    if result.size_after <= 0:
        ratio_text = "n/a"
    else:
        ratio = result.size_before / result.size_after
        ratio_text = f"{ratio:.1f}x smaller"
    return f"{result.source.name}: {before} -> {after} ({ratio_text})"


def output_path_for(source: Path) -> Path:
    """book.pdf -> book.compressed.pdf, next to the original."""
    return source.with_name(f"{source.stem}.compressed.pdf")

def compress_pdf(source: Path, lang: str = "spa+eng") -> Result:
    """Render pages, run OCR, recode into layered PDF, clean up temp files."""
    raise NotImplementedError
