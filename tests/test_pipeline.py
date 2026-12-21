from pathlib import Path

from pdf_scan_compressor.pipeline import output_path_for


def test_adds_compressed_suffix_next_to_original():
    source = Path("/books/amauta.pdf")
    assert output_path_for(source) == Path("/books/amauta.compressed.pdf")


def test_keeps_dots_in_the_file_name():
    source = Path("/books/vol.2.final.pdf")
    assert output_path_for(source) == Path("/books/vol.2.final.compressed.pdf")


def test_uppercase_extension_is_normalized():
    source = Path("/books/Book.PDF")
    assert output_path_for(source) == Path("/books/Book.compressed.pdf")
