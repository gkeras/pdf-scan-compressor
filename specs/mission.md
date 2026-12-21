# Mission

## Core idea
`pdf-scan-compressor` shrinks large scanned-book and magazine PDFs (often 100+ MB) by 8–15x while keeping the look of a real scanned page (paper tone, grain, crisp ink edges). It runs a simple CLI (`compress-scan book.pdf`) that wraps proven open-source tools (`pdftoppm`, `tesseract`, `recode_pdf`) into a safe, repeatable MRC compression pipeline and writes `book.compressed.pdf` next to the original.

## Audience
Anyone with large scanned-book or magazine PDFs who wants smaller files without losing the scanned-page look. v1 is developed and tested on Linux; other systems where the required external tools are installed may work, though they are untested.

## Domain terms
- **MRC (Mixed Raster Content):** Splitting each page into three layers — a 1-bit ink **mask**, a **background** (paper/illustrations), and a **foreground** (ink color) — each compressed with a format suited to it.
- **JBIG2:** Compression format for 1-bit images, used for the sharp text/line-art mask.
- **JPEG2000 (JPX):** Wavelet-based image compression used for the background and foreground layers.
- **hOCR:** HTML-based OCR output storing recognized text with word positions (required by `recode_pdf`).
- **dpi / ppi:** Dots/pixels per inch. 300 dpi is used here for reading quality and matches the reference light scan's mask resolution.
- **Atomic rename:** Writing to a temporary file and renaming it into place at the end, so a crash never leaves a half-written output under the final name.

## Principles
- **Preserve the scanned look:** No black-and-white conversion, no flattened paper, no synthetic "digital" glyphs.
- **Never surprise on disk:** Never modify or overwrite the original; never delete outside the temp directory; always clean up temp files (including on errors or Ctrl-C).
- **Fail loudly and early:** Run preflight checks before expensive rendering/OCR/recoding work, and give actionable error messages.
- **Discard when there is no gain:** If the compressed output is not smaller than the original, discard it, leave the original untouched, and report "no gain".
- **Simple and testable:** Pure functions where possible, one shared helper for external commands, and a thin CLI.

## v1 scope
- Single-file CLI: `compress-scan PATH [--lang LANG]` (default `--lang spa+eng`).
- Non-recursive folder mode (process `*.pdf` directly inside the folder; skip `.compressed.pdf`, existing outputs, and already-compressed files; continue past single-file failures).
- Preflight checks for input validity, required external programs (including `recode_pdf` in the venv), installed Tesseract languages, existing output, free disk space, and already-compressed detection.
- Pipeline: inspect page count (`pdfinfo`) -> render 300 dpi PNGs (`pdftoppm`) -> OCR to hOCR (`tesseract`) -> MRC recode (`recode_pdf`) -> verify page count and smaller size -> atomic publish and cleanup -> summary output.
- Copyable text as a by-product of the required OCR step.
- Clear exit codes (`0` success/skips, `1` file failure, `2` usage or missing dependency).

## Non-goals
- Searchable-PDF-quality OCR (OCR exists because `recode_pdf` requires hOCR).
- Preserving original PDF metadata, bookmarks, or links (known limitation in v1).
- Editing, splitting, merging, or rotating PDFs.
- GUI or web interface.
- Compressing born-digital PDFs (real text and vector graphics).
- Beating commercial MRC tools, or guaranteeing Windows/macOS support in v1 (untested).
- Optional flags not yet decided (`--force`, `--recursive`, `--tmp-dir`, `--threads`, `--dry-run`, `--keep-temp`).
