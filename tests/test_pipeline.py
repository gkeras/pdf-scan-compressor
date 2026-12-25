import subprocess
from pathlib import Path

import pytest

from pdf_scan_compressor.pipeline import (
    PipelineError,
    Result,
    format_bytes,
    format_summary,
    output_path_for,
    run_command,
)


def test_adds_compressed_suffix_next_to_original():
    source = Path("/books/amauta.pdf")
    assert output_path_for(source) == Path("/books/amauta.compressed.pdf")


def test_keeps_dots_in_the_file_name():
    source = Path("/books/vol.2.final.pdf")
    assert output_path_for(source) == Path("/books/vol.2.final.compressed.pdf")


def test_uppercase_extension_is_normalized():
    source = Path("/books/Book.PDF")
    assert output_path_for(source) == Path("/books/Book.compressed.pdf")


def test_run_command_returns_stdout_on_success(monkeypatch):
    def fake_run(args, capture_output, text, check):
        assert args == ["pdftoppm", "-v"]
        assert capture_output is True
        assert text is True
        assert check is False
        return subprocess.CompletedProcess(args, returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert run_command(["pdftoppm", "-v"]) == "ok\n"


def test_run_command_raises_pipeline_error_with_stderr_on_failure(monkeypatch):
    def fake_run(args, capture_output, text, check):
        return subprocess.CompletedProcess(
            args, returncode=1, stdout="", stderr="broken pdf\n"
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(PipelineError, match="pdftoppm") as exc_info:
        run_command(["pdftoppm", "bad.pdf"])
    assert "broken pdf" in str(exc_info.value)


def test_run_command_raises_pipeline_error_when_program_missing(monkeypatch):
    def fake_run(args, capture_output, text, check):
        raise FileNotFoundError("No such file or directory")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(PipelineError, match="recode_pdf"):
        run_command(["recode_pdf", "--help"])


def test_format_bytes_formats_kb_and_mb():
    assert format_bytes(512) == "512 B"
    assert format_bytes(170 * 1024) == "170.0 KB"
    assert format_bytes(int(146.6 * 1024 * 1024)) == "146.6 MB"


def test_format_summary_shows_sizes_and_ratio():
    result = Result(
        source=Path("/books/amauta.pdf"),
        output=Path("/books/amauta.compressed.pdf"),
        size_before=int(146.6 * 1024 * 1024),
        size_after=int(11.0 * 1024 * 1024),
    )
    assert format_summary(result) == "amauta.pdf: 146.6 MB -> 11.0 MB (13.3x smaller)"


def test_format_summary_handles_zero_byte_output_without_dividing_by_zero():
    result = Result(
        source=Path("/books/empty.pdf"),
        output=Path("/books/empty.compressed.pdf"),
        size_before=1024,
        size_after=0,
    )
    assert format_summary(result) == "empty.pdf: 1.0 KB -> 0 B (n/a)"
