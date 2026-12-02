#!/usr/bin/env python3
"""Demo entry point — exits 0."""
import sys

from cache_ttl_eval.cli import main

if __name__ == "__main__":
    sys.exit(main(["demo"]))
