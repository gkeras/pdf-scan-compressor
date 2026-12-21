"""Command-line interface for pdf-scan-compressor."""

import argparse


def build_parser() -> argparse.ArgumentParser:
    """Arguments: PATH (file or folder), --lang (default 'spa+eng')."""
    raise NotImplementedError


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns a process exit code."""
    raise NotImplementedError
