#!/usr/bin/env python
"""
Convenience script to run sword2epub from command line.

Usage:
    python sword2epub.py <module_path> -o output.epub
"""

from src.sword2epub.main import main

if __name__ == '__main__':
    main()
