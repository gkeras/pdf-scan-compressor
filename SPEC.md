# pdf-scan-compressor: Specification

Status: **draft for review** (v0.1 design). Nothing in this document is final until the author approves it.

Legend used below:

- **[verified]** was observed in real tests on the author's machine (CachyOS, Python 3.13).
- **[assumption]** is believed to be true but has not been tested yet.
- **[open]** is a decision that still has to be made.

---

## 1. Purpose

Some scanned books and magazines are huge (100+ MB) while others that look the same at normal reading size are tiny (about 10 MB). The goal of this tool is to take any scanned-book PDF and shrink it as much as possible **while keeping the look of a real scanned page** (paper tone, grain, real ink edges), not turn it into clean "digital-looking" text.

One-line description:

> `compress-scan book.pdf` writes `book.compressed.pdf` next to the original, typically 8-15x smaller, with the same look at normal reading zoom.

### 1.1 Goals

1. Large size reduction on color or grayscale scanned books and magazines.
2. The result still looks like a scanned page: no black-and-white conversion, no flattened paper, no clean "Word-like" glyphs.
3. Never modify or overwrite the original file.
4. Simple to use: one file at a time is the main use; a folder works too.
5. Copyable text as a by-product of the required OCR step (not a search-quality goal).
6. Understandable and testable code, suitable as a portfolio project.

### 1.2 Non-goals (for version 1)

- Searchable-PDF quality OCR (OCR exists because the compressor needs it, not as a product).
- Editing, splitting, merging, or rotating PDFs.
- A GUI or web interface.
- Compressing PDFs that are not scans (born-digital PDFs with real text and vector graphics).
- Beating commercial MRC tools; we wrap proven open-source tools.
- Supporting Windows or macOS (Linux first; other systems may work but are untested).

---

## 2. Background: why file sizes differ so much

A scanned PDF is mostly a stack of page images, so size depends on how those images are stored.

Two real files from the same magazine series (48 pages each) were compared with `pdfimages -list` **[verified]**:

||`AMAUTA-PUBAJCM-02-03.pdf`|`AMAUTA-PUBAJCM-02-07.pdf`|
|---|---|---|
|Size|146.6 MB|8.2 MB|
|Size per page|about 3.05 MB|about 170 KB|
|Structure|one full-page color JPEG per page|three layers per page|
|Resolution|600 ppi (about 5700 x 7870 px)|mask 300 ppi, background 150 ppi, foreground 75 ppi|
|Mask|none|1-bit JBIG2 (text and line art)|

The light file uses **MRC (Mixed Raster Content)**: each page is split into

- a **mask**: a sharp 1-bit image of where the "ink" is (high resolution, tiny after JBIG2);
- a **background**: the paper, stains, and illustrations (lower resolution, lossy);
- a **foreground**: the color of the ink (very low resolution is enough).

This keeps the real-page look (the background carries the paper texture; letters stay crisp because they live in the mask) while being far smaller than a flat 600 ppi JPEG.

Generic online tools (iLovePDF, PDF24) did not help, because they mostly re-encode each page as one flat image and cannot exploit this structure **[verified by the author's own trials]**.

---

## 3. Approach

The tool re-creates the structure of the light file from any heavy scan:

```
original.pdf
    |
    v  (1) render every page to a 300 dpi PNG                  [pdftoppm]
page images
    |
    v  (2) OCR every page to produce an hOCR file              [tesseract]
hOCR file
    |
    v  (3) split each page into mask/background/foreground,
           compress each layer, rebuild a PDF                  [recode_pdf]
original.compressed.pdf
```

The core compression is done by `recode_pdf`, the command from the Internet Archive's `archive-pdf-tools` package. Our project is the pipeline, safety rules, checks, and usability around it.

### 3.1 Why each design choice

|Decision|Reason|
|---|---|
|Render pages to **300 dpi** images first, instead of feeding the original images|The heavy originals are 600 ppi (4x the pixels, no visible benefit when reading) and some pages are made of several separate images, which confuses the recoder. Rendering gives one clean image per page. 300 dpi also matches the mask resolution of the light reference file.|
|Use **MRC layers**|It is the only approach tested that is both much smaller and keeps the real-page look.|
|**No** black-and-white (JBIG2-only) conversion|It makes pages look digital and removes the paper, which the author does not want.|
|**No** `--bg-downsample` / `--fg-downsample` flags|In a test, `--bg-downsample 2 --fg-downsample 4` produced a **corrupted** PDF (diagonal dashes, stripes, text mask misplaced) in two browsers. The layers came out at different sizes (background 150 ppi, foreground and mask 75 ppi). Without those flags all three layers are 300 ppi and the file looked clean. **[verified]** The exact mechanism of the corruption was not proven; the working rule is simply "do not use these flags".|
|`--denoise-mask none`|In a visual comparison of three variants, this one looked best at normal reading size. **[verified, subjective]**|
|No `--hq-pages`|The author does not need a high-quality cover; the variant using it looked worst in the comparison. **[verified, subjective]**|
|**JPEG2000 via OpenJPEG** for background and foreground|It is the tool's recommended format for the layers and is available on Arch as `openjpeg2`.|
|**JBIG2** for the mask|Very efficient for 1-bit text masks; produced the small files seen in the reference.|
|`tesseract ... hocr`|`recode_pdf` **requires** an hOCR file (`-T` is documented as "currently not optional"), so OCR cannot be skipped. **[verified]** The same OCR gives copyable text.|
|Not using `pdfcomp` (wrapper shipped with the package)|It converts an existing text layer to hOCR and does not run OCR; scans usually have no text layer. **[verified by reading the script]**|

### 3.2 Measured result

Full test on `AMAUTA-PUBAJCM-02-03.pdf` **[verified]**:

- Before: 146.6 MB, after: 11 MB (about 13x smaller, 48 pages).
- The final recode step took about 87 seconds.
- OCR of 5 pages took about 4 seconds (several CPU cores).
- Looks good at normal reading size. At extreme zoom, the cover illustration shows some speckle along ink edges and smoother paper grain than the original. The cover is likely the hardest page type.

---

## 4. Pipeline in detail

For one input PDF. Each step must fail with a clear message and leave no garbage behind.

### Step 0: Preflight checks

1. The input exists, is a file, and has a `.pdf` extension (case-insensitive).
2. All required external programs are available (see section 6).
3. The OCR languages requested are installed in Tesseract (for `spa+eng`, both `spa` and `eng`). Checked with `tesseract --list-langs`. **[assumption: output format to be confirmed]**
4. The output file `NAME.compressed.pdf` does not already exist (otherwise skip, do not overwrite).
5. There is enough free disk space in the temporary directory for the page images (estimate: pages x 15 MB, plus margin; the 5 test pages were 10-15 MB each as PNG **[verified]**).
6. The input is not already compressed (heuristic, see section 7). If it looks already compressed, skip with a message.

### Step 1: Inspect

Run `pdfinfo` to read the page count. The count is later compared with the output.

### Step 2: Render pages

```
pdftoppm -r 300 -png INPUT.pdf TMP/pages/p
```

- Produces `p-01.png`, `p-02.png`, ... (the number of digits depends on the page count, so ordering must never rely on guessing the names).
- Temporary size for a 48-page book is roughly 650 MB. **[verified order of magnitude]**
- Note: pages that were stored as JPEG in the original go through one extra decode step here. This costs a little quality but makes handling uniform. **[open: could extract embedded images directly in a later version]**

### Step 3: OCR

1. Build the list of images in Python (`sorted(Path(...).glob("*.png"))`), writing one path per line to `list.txt`.
    - Lesson learned **[verified]**: never build the list with `ls`; on the author's machine `ls` is aliased to a tool that prints permissions and dates, which broke Tesseract. Use `pathlib`, not shell listing.
2. Run:
    
    ```
    tesseract TMP/list.txt TMP/ocr -l LANG hocr
    ```
    
    This writes one `ocr.hocr` for all pages, in list order.
    
3. Default `LANG` is `spa+eng` (user can choose with `--lang`).

Observed OCR quality: good enough for copying text; stylized covers and advertisements produce errors (e.g. "GRONOMETRO" for "CRONOMETRO"). Acceptable because OCR quality is not a goal. **[verified]**

### Step 4: Recode (the compression)

```
recode_pdf -I 'TMP/pages/*.png' -T TMP/ocr.hocr -D 300 \
  -J openjpeg --mask-compression jbig2 --denoise-mask none \
  --threads N -o TMP/output.partial.pdf
```

Settings and what they mean:

|Flag|Meaning|
|---|---|
|`-I`|Glob of the page images (the image stack).|
|`-T`|The hOCR file (required).|
|`-D 300`|Tells the recoder the images are 300 dpi, so page sizes in the PDF are correct.|
|`-J openjpeg`|Use OpenJPEG for JPEG2000 layers.|
|`--mask-compression jbig2`|1-bit mask stored as JBIG2.|
|`--denoise-mask none`|Do not clean the mask (looked best in the author's comparison).|
|`--threads N`|Default: number of CPU cores (to be tuned). **[open]**|

Flags deliberately **not** used: `--bg-downsample`, `--fg-downsample`, `--downsample`, `--hq-pages`, `--grayscale-pdf`, `--bw-pdf`.

### Step 5: Verify the result

1. The output file exists and is non-empty.
2. Page count equals the input's page count.
3. The output is smaller than the input. If it is not (compression gave no gain), discard the output, keep the original untouched, and report "no gain".

### Step 6: Publish and clean up

1. Move the verified file to `NAME.compressed.pdf` in the **same folder as the original**, using an atomic rename so a crash never leaves a half-written file under the final name.
2. Delete the temporary directory, **always**, including after errors and Ctrl-C (use a context manager / `finally`).
3. Print a summary, for example: `AMAUTA-PUBAJCM-02-03.pdf: 146.6 MB -> 11.0 MB (13.3x smaller) in 2m 10s`

---

## 5. Command-line interface

### 5.1 Usage

```
compress-scan PATH [--lang LANG]
```

- `PATH` is a PDF file or a folder.
- `--lang LANG`: Tesseract language code(s), default `spa+eng`. Example: `--lang eng`.

### 5.2 Folder mode

- Processes every `*.pdf` directly inside the folder (not recursive in v1 **[open]**).
- Skips files whose name ends with `.compressed.pdf`, so it never recompresses its own output.
- Skips files whose output already exists.
- Skips files detected as already compressed.
- A failure in one file does not stop the others; failures are listed at the end.
- Files are processed one at a time (each already uses all CPU cores and lots of disk).

### 5.3 Output naming

`book.pdf` becomes `book.compressed.pdf` in the same folder. The naming function is pure and tested separately (already implemented).

### 5.4 Exit codes

|Code|Meaning|
|---|---|
|0|Everything requested succeeded (skips count as success).|
|1|At least one file failed.|
|2|Usage error or missing dependency.|

### 5.5 Messages

Errors tell the user what to do. Examples:

- `jbig2 not found. On Arch/CachyOS: paru -S jbig2enc`
- `Tesseract language 'spa' not installed. On Arch: sudo pacman -S tesseract-data-spa`
- `Output exists, skipping: book.compressed.pdf`

### 5.6 Candidate options (not decided, not in v1 unless approved) **[open]**

`--force` (overwrite output), `--recursive`, `--tmp-dir`, `--threads`, `--dry-run`, `--keep-temp` (for debugging).

---

## 6. Dependencies

### 6.1 System programs (cannot be installed through Python)

|Program|Provided by|Arch / CachyOS package|
|---|---|---|
|`pdftoppm`, `pdfinfo`, `pdfimages`|poppler|`poppler`|
|`tesseract` + language data|Tesseract|`tesseract`, `tesseract-data-eng`, `tesseract-data-spa`|
|`opj_compress`|OpenJPEG|`openjpeg2`|
|`jbig2`|jbig2enc|`jbig2enc` (AUR: `paru -S jbig2enc`)|

### 6.2 Python (managed by uv)

- Python pinned to `>=3.13,<3.14` (3.14 lacked prebuilt wheels for dependencies at the time of testing **[verified]**).
- `archive-pdf-tools` (provides `recode_pdf`), declared as a normal dependency.
- Dev: `pytest`.

### 6.3 Note on `recode_pdf` location

`recode_pdf` lives in the project's virtual environment, not necessarily on the system `PATH`. The dependency check searches the system `PATH` **plus the folder of the running Python interpreter**.

---

## 7. "Already compressed" detection **[open]**

Goal: avoid recompressing a file that is already light and layered (like `02-07`), which would only add loss.

Candidate signals, all obtainable from `pdfimages -list` (to be validated against real files):

- Presence of 1-bit `mask`/`smask` entries encoded as `jbig2`.
- Low average bytes per page (for example under about 300 KB, to be tuned).
- Image resolutions at or below 300 ppi.

Decision to take after examining real files: which combination is reliable and has few false positives. A false positive means skipping a file that could have been compressed (harmless, the user can force); a false negative means recompressing a light file (costly in quality). This favors a conservative rule.

---

## 8. Software design

### 8.1 Layout

```
pdf-scan-compressor/
├── pyproject.toml
├── README.md
├── SPEC.md
├── src/pdf_scan_compressor/
│   ├── __init__.py
│   ├── cli.py
│   ├── checks.py
│   └── pipeline.py
└── tests/
    ├── test_pipeline.py
    └── test_checks.py
```

### 8.2 Responsibilities

**`cli.py`**

- Parse arguments (`PATH`, `--lang`).
- Decide file vs folder; list PDFs in folder mode (with `pathlib`).
- Apply skip rules (existing output, `.compressed.pdf` names, already compressed).
- Call the pipeline for each file; collect results and failures.
- Print summaries and error messages; return the exit code.

**`checks.py`**

- `find_missing_programs(path=None)`: lists required programs not found (done in design; to be implemented).
- Language check for Tesseract (to be added).
- `is_already_compressed(pdf)`.
- Disk-space estimation.

**`pipeline.py`**

- `output_path_for(source)`: pure naming function (implemented, tested).
- `compress_pdf(source, lang)`: runs steps 1 to 6 for one file and returns a `Result` (source, output, size before, size after).
- Small internal functions per step: render, OCR, recode, verify. Each runs an external program through one shared helper that captures stderr and raises a clear `PipelineError` on failure.

### 8.3 Design principles

1. **Pure functions where possible** (naming, parsing, size formatting), so they are easy to test.
2. **One place runs external programs**, so error handling and logging are consistent.
3. **Fail loudly and early**: preflight before doing expensive work.
4. **No surprises on disk**: never overwrite, never delete anything outside the temporary folder, always clean up.
5. **Keep the CLI thin**: logic lives in testable modules.

---

## 9. Testing plan

1. **Unit tests (fast, no external programs):** output naming (done), program detection with fake executables in a temp folder (designed), size formatting, folder listing and skip rules.
2. **Integration test (slow, marked, skipped if programs are missing):** generate a tiny 2-page scanned-like PDF in the test, run the whole pipeline, and check that the output exists, has 2 pages, and is smaller. **[open: how to generate a realistic small input]**
3. **Manual acceptance tests**, before calling v1 done, on books other than the magazine:
    - a plain black-and-white text book;
    - an old, yellowed scan with noise;
    - a long book (several hundred pages), to check disk usage and time;
    - a file that is already light (should be skipped).

Success criteria for v1:

- At least 8x reduction on color scanned magazines like the test series.
- Text readable and paper look preserved at normal reading zoom (author's judgment).
- Original untouched; no temporary files left; clear errors when something is missing.

---

## 10. Known limitations and risks

1. **Tested on one magazine series only.** Other kinds of books may need different settings. **[verified limitation]**
2. **Disk usage:** about 650 MB of temporary PNGs for 48 pages. A 500-page book would need several GB. Chunked processing is not designed yet because it is unknown how `recode_pdf` handles partial runs. **[open]**
3. **Original metadata, bookmarks, and links are probably lost**, because the output is rebuilt from images. **[assumption, to verify]** Title and author could be passed with the recoder's `--metadata-*` options.
4. **Lossy by nature:** at extreme zoom, ink edges can show speckle and the paper grain is smoother than the original. **[verified]**
5. **OCR quality** on old typography and decorative lettering is imperfect. **[verified]**
6. **Processing time:** about 1.5-2 minutes per 48-page book on the author's machine; scales with page count and page size. **[verified order of magnitude]**
7. **Licenses:** `archive-pdf-tools` and its dependencies have their own licenses (I believe `archive-pdf-tools` is AGPL-3.0, to be verified). Calling them as separate programs is expected to be fine for personal use, but check before publishing the repository. **[open]**
8. **Platform:** instructions target Arch/CachyOS; other distributions need equivalent packages.

---

## 11. Roadmap

|Version|Content|
|---|---|
|v0.1|Single-file pipeline, preflight checks, `--lang`, summary output, README.|
|v0.2|Folder mode with skip rules.|
|v0.3|"Already compressed" detection validated on real files.|
|v0.4|Atomic output, free-disk check, better error messages.|
|Later|Chunked processing for very long books, quality profiles, metadata preservation, Docker image, CI.|

Implementation order inside v0.1 (each step testable on its own): `output_path_for` (done) -> `find_missing_programs` -> subprocess helper -> render -> OCR -> recode -> verify and publish -> CLI.

---

## 12. Decisions log

|Decision|Choice|Source|
|---|---|---|
|Keep real-page look|Yes (no B/W conversion)|Author's requirement|
|Compression method|MRC layers via `recode_pdf`|Compared against reference file 02-07|
|Render resolution|300 dpi|Matches reference mask|
|Downsample flags|Not used|Caused corrupted output in test|
|Mask denoise|`none`|Best in visual comparison|
|High-quality cover|Not needed|Author's preference|
|Language|English project; Python with uv|Author|
|OCR language|`--lang`, default `spa+eng`|Author|
|Input|One file at a time; folders if cheap|Author|
|Output|Next to the original with `.compressed` suffix|Author|
|Project name / command|`pdf-scan-compressor` / `compress-scan`|Author|

## 13. Open questions

1. Folder mode: recursive or not in v1?
2. Which signals define "already compressed"?
3. Should failing to beat the original size produce a warning only, or keep the output anyway?
4. Thread count: use all cores or leave some free for the user?
5. Preserve original metadata and bookmarks in v1, or document it as a limitation?
6. How to generate a small realistic test PDF for integration tests?
7. Which license for this repository?

---

## 14. Glossary

- **dpi / ppi:** dots/pixels per inch. 300 is enough for reading on screen; 600 is common in archival scans.
- **MRC (Mixed Raster Content):** splitting a page into mask, background, and foreground layers, each compressed with the method that suits it.
- **JBIG2:** compression format for 1-bit images, very efficient for text masks.
- **JPEG2000 (JPX):** wavelet-based image format, used here for the background and foreground layers.
- **hOCR:** an HTML-based format where OCR results are stored together with the position of each word.
- **Atomic rename:** writing a file under a temporary name and renaming it at the end, so the final name never points to a half-written file.