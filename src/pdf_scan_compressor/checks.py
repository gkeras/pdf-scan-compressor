"""Environment checks and input inspection."""

from pathlib import Path

REQUIRED_PROGRAMS = (
    "pdftoppm", "pdfimages", "pdfinfo",
    "tesseract", "jbig2", "opj_compress", "recode_pdf",
)


def find_missing_programs() -> list[str]:
    """Return the required external programs that are not on PATH."""
    raise NotImplementedError


def is_already_compressed(pdf: Path) -> bool:
    """Heuristic: True if the PDF already uses layered (MRC) pages."""
    raise NotImplementedError
