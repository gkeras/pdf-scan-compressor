# Plan: Single-file compression
Requirements: ./requirements.md
Status: Approved

## Approach and decisions
Keep `cli.py` thin and put the single-file pipeline inside `pipeline.py`: one shared `run_command` helper executes external programs (`pdftoppm`, `tesseract`, `recode_pdf`) as argument lists, captures stderr, and raises `PipelineError` on non-zero exit. `compress_pdf` creates a `tempfile.TemporaryDirectory(dir=source.parent)`, runs `render_pages`, `run_ocr`, `recode_pages`, moves the result to `output_path_for(source)`, and returns a `Result`.

**D1. Temporary directory location for output staging** (chosen: Option B)
- Option A: Create `tempfile.TemporaryDirectory()` in the system default temp dir (e.g. `/tmp`) and move the finished file with `shutil.move(tmp_output, final_output)`. *Trade-off:* simple and keeps `source.parent` clean during processing, but if `/tmp` and `source.parent` are on different filesystems the move copies instead of renaming (acceptable until Phase 2's atomic rename story).
- **Option B (selected):** Create `tempfile.TemporaryDirectory(dir=source.parent)`. *Trade-off:* guarantees same-filesystem rename from day one and keeps large PNGs off RAM-backed `/tmp`, but writes temporary PNGs into the user's books folder while running (and leaves a temp directory there if killed with `SIGKILL`).

**D2. How `compress_pdf` reports step progress to the CLI** (chosen: Option A)
- **Option A (selected):** Pass an optional callback `on_progress: Callable[[str], None] | None = None` into `compress_pdf`. `cli.py` passes `print`; unit tests leave it `None`. *Trade-off:* keeps `pipeline.py` pure of stdout printing and easy to test, with one tiny extra parameter.
- Option B: Print directly with `print(...)` inside `pipeline.py`. *Trade-off:* fewer parameters, but couples library logic to stdout and makes test output noisier.

## Persistence (if applicable)
No database. Writes only temporary working files inside a `TemporaryDirectory` and the final `<stem>.compressed.pdf` next to the original. Rules from `specs/tech-stack.md`: never overwrite the original, list PNGs with `pathlib` (never shell `ls`), and use only the safe `recode_pdf` flags (`-D 300 -J openjpeg --mask-compression jbig2 --denoise-mask none`).

## Affected files
- Modify: `src/pdf_scan_compressor/pipeline.py` — add `PipelineError`, `run_command`, `format_bytes`, `format_summary`, `render_pages`, `run_ocr`, `recode_pages`, and implement `compress_pdf`.
- Modify: `src/pdf_scan_compressor/cli.py` — implement `build_parser` and `main` for single-file mode with validation, skip-if-exists, progress/summary printing, and exit codes.
- Modify: `tests/test_pipeline.py` — add unit tests for `run_command`, `format_bytes`, `format_summary`, `render_pages`, `run_ocr`, `recode_pages`, and `compress_pdf` (using `monkeypatch` to fake subprocess calls so tests stay fast and need no external tools).
- Create: `tests/test_cli.py` — add unit tests for `build_parser` and `main` exit codes, skip behavior, and error output.

## Tasks
1. Foundation helpers in `pipeline.py`
   - [x] 1.1 Add `PipelineError` and `run_command(args: list[str]) -> str` (uses `subprocess.run(..., capture_output=True, text=True, check=False)`, raises `PipelineError` with command name and stderr on non-zero exit). Tests: success returns stdout, non-zero exit raises `PipelineError` including stderr, missing executable raises `PipelineError` (covers R8, E6).
   - [ ] 1.2 Add pure formatting helpers `format_bytes(num_bytes: int) -> str` and `format_summary(result: Result) -> str` (e.g., `book.pdf: 146.6 MB -> 11.0 MB (13.3x smaller)`). Tests: KB/MB formatting, ratio calculation, zero-byte guard (covers R6).
2. Pipeline steps in `pipeline.py`
   - [ ] 2.1 Add `render_pages(source: Path, pages_dir: Path) -> list[Path]` running `pdftoppm -r 300 -png <source> <pages_dir>/p` and returning `sorted(pages_dir.glob("*.png"))`. Tests: exact command args including paths with spaces, sorted PNG return order (covers R4, E4, E5).
   - [ ] 2.2 Add `run_ocr(images: list[Path], out_dir: Path, lang: str = "spa+eng") -> Path` writing `list.txt` with `pathlib` (one image path per line) and running `tesseract <list_txt> <out_dir>/ocr -l <lang> hocr`. Tests: `list.txt` preserves image order, exact `tesseract` args, returns `ocr.hocr` (covers R4, E5).
   - [ ] 2.3 Add `recode_pages(pages_dir: Path, hocr_path: Path, out_pdf: Path, threads: int) -> Path` running `recode_pdf -I <pages_dir>/*.png -T <hocr_path> -D 300 -J openjpeg --mask-compression jbig2 --denoise-mask none --threads <threads> -o <out_pdf>`. Tests: exact safe flags present and forbidden downsample/bw flags absent, returns `out_pdf` (covers R4, R5).
   - [ ] 2.4 Implement `compress_pdf(source: Path, lang: str = "spa+eng", on_progress: Callable[[str], None] | None = None) -> Result` using `tempfile.TemporaryDirectory(dir=source.parent)`, calling steps 2.1–2.3, renaming output to `output_path_for(source)`, and returning `Result`. Tests: full orchestration order, progress callback messages, threads default uses `os.cpu_count() or 1`, original untouched, failure leaves no output file at destination (covers R1, R2, R4, R5, R6, R8, E1, E2, E6).
3. CLI wiring in `cli.py`
   - [ ] 3.1 Implement `build_parser()` accepting positional `path` (`Path`) and `main(argv: list[str] | None = None) -> int` with input validation (exists, is file, `.pdf` case-insensitive), skip-if-exists (exit `0`), progress/summary printing, `PipelineError` handling (exit `1`), and invalid usage/input handling (exit `2`). Tests in `tests/test_cli.py`: missing file / dir / non-PDF -> exit `2`, existing output -> skip message + exit `0`, success -> summary + exit `0`, `PipelineError` -> stderr message + exit `1`, uppercase `.PDF` accepted (covers R1, R3, R6, R7, R8, E2, E3).

## Manual checks
1. Run `uv run compress-scan --help`. Expected: prints usage with `PATH` positional argument and exits `0`.
2. Run `uv run compress-scan path/to/sample-scan.pdf` on a real scanned PDF (e.g., a few pages of `AMAUTA`). Expected: prints rendering/OCR/recoding progress, writes `sample-scan.compressed.pdf` next to the original, prints size summary, original is untouched, visual check looks like a real scan.
3. Run the same command a second time. Expected: prints skip message saying output exists and exits `0`.

## Concepts likely new to the user
- `subprocess.run` with argument lists (avoiding shell injection and alias issues) and capturing `stderr`
- `tempfile.TemporaryDirectory` as a context manager (`with ... as tmp:`)
- Mocking/faking external commands in `pytest` with `monkeypatch` so unit tests run in milliseconds without real PDFs
- Optional callbacks (`Callable[[str], None] | None`) for decoupling CLI output from core logic

## Rules check
- Thin CLI, testable modules (`cli.py`, `pipeline.py`): compliant.
- One shared subprocess helper (`run_command`) in `pipeline.py`, no shell strings, raises `PipelineError`: compliant.
- Uses `pathlib`, never shell `ls`: compliant.
- Fixed safe `recode_pdf` flags (no `--bg-downsample`, `--fg-downsample`, `--downsample`, `--hq-pages`, `--grayscale-pdf`, `--bw-pdf`): compliant.
- Exit codes `0` / `1` / `2`: compliant.
- Note: `recode_pdf` in `PATH` vs venv lookup is explicitly scoped to Story 2 (`checks.py`); for Story 1, `run_command` runs `recode_pdf` directly (which works via `uv run compress-scan`).
- Conflicts found: none.

## What I learned
- (filled during feature-validate)
