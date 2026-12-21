# Roadmap

Each item is a user story: `As a <user>, I want <task>, so that <benefit>.`
When a story gets a spec, append `(spec: specs/YYYY-MM-DD-name)`. Tick it when merged.

## Phase 1: Walking skeleton (v0.1)
- [ ] As a user, I want to run `compress-scan book.pdf` and get `book.compressed.pdf` next to the original via the 300 dpi -> OCR -> MRC recode pipeline, so that a single scanned PDF is shrunk without losing its scanned look. (spec: specs/2026-12-21-single-file-compression)
- [ ] As a user, I want `compress-scan` to verify required programs (including `recode_pdf` in the venv) and requested Tesseract languages before starting, so that missing dependencies fail immediately with exit code 2 and actionable messages.
- [ ] As a user, I want to choose the OCR language with `--lang` (default `spa+eng`), so that books in other languages get appropriate OCR.
- [ ] As a user, I want temporary files to always be cleaned up (including on errors and Ctrl-C) and the original file left untouched, so that a failed run never leaves garbage or damages my PDF.

## Phase 2: Safety & folder mode (v0.2–v0.4)
- [ ] As a user, I want compressed outputs that are not smaller than the original to be discarded with a "no gain" report, so that I never keep a worse file.
- [ ] As a user, I want output files to be verified (exists, non-empty, matching page count) and moved into place with an atomic rename, so that a crash never leaves a corrupt file under the final name.
- [ ] As a user, I want a preflight free-disk-space check based on page count before rendering, so that large PDFs fail cleanly instead of filling up my disk.
- [ ] As a user, I want `compress-scan folder/` to process every `*.pdf` directly inside the folder (non-recursive), skip `.compressed.pdf` and existing outputs, continue past single-file failures, and print a summary with exit code `0` or `1`.
- [ ] As a user, I want files that are already MRC-compressed to be detected and skipped automatically, so that I do not waste time or degrade quality by recompressing them.

## Phase 3: Confidence & docs (v1 release)
- [ ] As a developer, I want a marked integration test (skipped when external tools are missing) on a tiny synthetic 2-page PDF, so that the full pipeline can be verified automatically.
- [ ] As a user, I want a clear `README.md` with installation instructions, usage examples, exit codes, and known limitations (including metadata/bookmarks loss and license notes).

## Later
- [ ] Chunked processing for very long books (hundreds of pages) to limit temporary disk usage.
- [ ] Optional CLI flags: `--force`, `--recursive`, `--tmp-dir`, `--threads`, `--dry-run`, `--keep-temp`.
- [ ] Preserve original PDF metadata and bookmarks via `recode_pdf --metadata-*`.
- [ ] Quality profiles or direct extraction of embedded images to avoid an extra decode step.
- [ ] Docker image and CI pipeline.
