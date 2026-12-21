# Requirements: Single-file compression
Status: Approved

## Story
As a user, I want to run `compress-scan book.pdf` and get `book.compressed.pdf` next to the original via the 300 dpi -> OCR -> MRC recode pipeline, so that a single scanned PDF is shrunk without losing its scanned look.

## Purpose
This is the walking skeleton for the tool: the thinnest end-to-end slice that actually compresses a real scanned book PDF. Having a working single-file command first proves the full pipeline from CLI argument to compressed output file before adding preflight checks, extra flags, folder mode, or hardened safety layers.

## Scope
**In:**
- Accepting a single PDF file path on the command line (`compress-scan <file>`).
- Writing the compressed result next to the original using the `<stem>.compressed.pdf` naming rule.
- Skipping the run (without overwriting) when the target output file already exists.
- Running the three-stage pipeline (render at 300 dpi, OCR using default Spanish+English language data, layered MRC recode) using all available CPU cores by default.
- Printing concise step progress during execution and a final size/ratio summary line on success (e.g., `book.pdf: 146.6 MB -> 11.0 MB (13.3x smaller)`).
- Reporting clear errors and exiting with `0` on success/skip, `1` on compression failure, and `2` on invalid usage or invalid input path.

**Out:**
- Preflight dependency checks and installed OCR language checks (Story 2).
- Custom OCR language CLI flag (Story 3).
- Hardened cleanup guarantees on unexpected interrupts/signals and Ctrl-C (Story 4; basic temporary directory usage is included here, full hardening comes in Story 4).
- Discarding outputs that are not smaller than the original ("no gain"), output page-count verification, atomic rename, and free-disk checks (Phase 2).
- Folder mode and already-compressed detection (Phase 2).

## Behavior
- **R1.** Running `compress-scan <path>` with an existing `.pdf` file (case-insensitive extension) compresses it and writes `<stem>.compressed.pdf` in the same directory as the input file.
- **R2.** The original input file is never modified or overwritten.
- **R3.** If the target output file already exists, the command prints a skip message explaining that the output already exists, leaves both files untouched, and exits with code `0`.
- **R4.** Compression renders every page at 300 dpi, runs OCR using the default Spanish+English setting, and produces a layered MRC PDF that preserves the scanned-page appearance (no black-and-white conversion, no downsampled background/foreground layers).
- **R5.** Recoding uses all available CPU cores by default (falling back to 1 if the count cannot be determined).
- **R6.** While running, the command prints concise progress messages for each stage (rendering, OCR, recoding) and, when finished, prints a summary line containing the input filename, size before, size after, and compression ratio (e.g., `13.3x smaller`).
- **R7.** Exit codes are: `0` when compression succeeds or is skipped because output exists; `1` when any step of the compression pipeline fails; `2` when CLI arguments are invalid, the path does not exist, is not a file, or does not have a `.pdf` extension.
- **R8.** On a pipeline step failure, the command prints a clear error message identifying which step failed and includes diagnostic output, without leaving a partial file at the final output path.

## Edge cases
- **E1.** Input filename contains multiple dots (e.g., `vol.2.final.pdf`) -> output is `vol.2.final.compressed.pdf`.
- **E2.** Input extension is uppercase (e.g., `Book.PDF`) -> accepted and output is `Book.compressed.pdf`.
- **E3.** Input path points to a directory, a missing path, or a non-PDF file -> fails immediately with a clear error message and exit code `2`.
- **E4.** Input path contains spaces -> handled cleanly without breaking argument splitting.
- **E5.** A document has enough pages that rendered page filenames vary in digit width (e.g., 9 vs 10 vs 100 pages) -> page ordering passed to OCR remains in natural sorted order.
- **E6.** One of the underlying compression stages returns a non-zero exit status -> raises a clear error, prints a message to stderr, leaves no output file at the destination path, and exits with code `1`.

## Open questions
- (none)
