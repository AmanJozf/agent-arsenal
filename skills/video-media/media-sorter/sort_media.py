#!/usr/bin/env python3
"""Entrypoint for the media-sorter CLI."""

from __future__ import annotations

import sys

from media_sorter.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
