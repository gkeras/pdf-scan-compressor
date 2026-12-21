# Tech Stack

## Stack
- **Language / runtime:** Python `>=3.13,<3.14` (pinned because Python 3.14 lacked prebuilt wheels for dependencies during testing — to be re-verified if upgraded).
- **Packaging / env:** `uv` with `uv_build` (`pyproject.toml` + `uv.lock`), `src/` layout, CLI entry point `compress-scan = pdf_scan_compressor.cli:main`.
- **Core recoder:** `archive-pdf-tools>=1.5.7` (provides `recode_pdf` inside the venv).
- **Testing:** `pytest>=9.2.0` (unit tests with no external tools; slow integration tests marked and skipped if external programs are missing).
- **External system programs:**
  - `pdftoppm`, `pdfinfo`, `pdfimages` (poppler) — render pages, read page count, inspect image structure.
  - `tesseract` + language data (`eng`, `spa`, etc.) — OCR to hOCR.
  - `opj_compress` (OpenJPEG) — JPEG2000 layer encoding for background/foreground.
  - `jbig2` (jbig2enc) — 1-bit JBIG2 mask encoding.

## Architecture rules (never violate)
- **Thin CLI, testable modules:** `cli.py` handles argument parsing, folder discovery, skip rules, summaries, and exit codes; `checks.py` handles environment/input inspection; `pipeline.py` runs single-file compression.
- **One subprocess helper:** All external commands go through a single shared helper in `pipeline.py` that passes argument lists (no shell strings), captures stderr, and raises a clear `PipelineError` on failure.
- **Use `pathlib`, never shell `ls`:** List/sort files with `pathlib` (e.g. `sorted(Path(...).glob("*.png"))`) because shell aliases can break listing output.
- **Fixed safe `recode_pdf` flags:** Render at 300 dpi, use `-D 300 -J openjpeg --mask-compression jbig2 --denoise-mask none`. Do **not** use `--bg-downsample`, `--fg-downsample`, `--downsample`, `--hq-pages`, `--grayscale-pdf`, or `--bw-pdf` (downsample flags caused corrupted PDFs in testing).
- **Search venv for `recode_pdf`:** Dependency checks must search system `PATH` **plus** the folder of the running Python interpreter (`Path(sys.executable).parent`).
- **Disk safety:** Never modify or overwrite the original PDF. Write verified output to its final path via atomic rename in the same directory as the original. Always delete the temporary directory via a context manager/`finally`, including on errors and Ctrl-C.
- **Pure helpers where possible:** Naming (`output_path_for`), formatting, and parsing stay pure so unit tests need no external programs.
- **Exit codes:** `0` for success (including skips), `1` if at least one file failed, `2` for usage errors or missing dependencies.

## Data / file rules
- **No database:** All state is local PDF files and temporary working directories.
- **Reference doc:** `specs/initial-design.md` is the detailed v0.1 design draft and test notes (reference-only; active feature requirements live under `specs/YYYY-MM-DD-name/`).
- **Output naming:** `book.pdf` -> `book.compressed.pdf` next to the original.
