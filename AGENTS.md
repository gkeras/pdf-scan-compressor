# Project Rules

- Follow the SDD workflow: `sdd-constitution` -> `feature-spec` -> `feature-implement` -> `feature-validate` -> `replan`.
- Write production code only inside `feature-implement` with an approved `requirements.md` and `plan.md`.
- During implementation, load only `specs/tech-stack.md` and the active `plan.md`.
- Architecture and data rules live in `specs/tech-stack.md`.

## Conventions
- **Language / style:** Python `>=3.13,<3.14` managed with `uv`, type hints on function signatures, pure functions where possible.
- **Naming:** `snake_case` modules and functions, `PascalCase` classes/dataclasses, `UPPER_SNAKE_CASE` constants.
- **Error handling:** Fail fast during preflight; run all external commands through one shared subprocess helper in `pipeline.py` that captures stderr and raises `PipelineError`; return exit codes `0` (success/skips), `1` (file failure), `2` (usage/missing dependency).
- **Folder layout:** `src/pdf_scan_compressor/` (`cli.py`, `checks.py`, `pipeline.py`), `tests/` (`test_pipeline.py`, `test_checks.py`), `specs/` for SDD docs.
- **Docstrings:** Docstrings on public functions: purpose, inputs, outputs, errors. Inline comments only for the why.

## Verification commands
| Command | Run from | Status |
|---|---|---|
| `uv run pytest` | repo root | works (3 tests passing) |
| `uv run compress-scan --help` | repo root | to configure (not implemented yet) |

## Git
- Never work on `main`. Use `feat/<story>` or `docs/<name>`.
- Merge locally (or via PR if a remote exists) only after validation passes.
