#!/usr/bin/env python
"""
sword2epub - Convert SWORD Bible modules to ePub format

Usage:
    python -m sword2epub <module_path> -o output.epub
    
    or if installed:
    sword2epub <module_path> -o output.epub
"""

import argparse
import logging
import sys
from pathlib import Path

from .reader import SwordReader
from .writer import EpubWriter

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger('sword2epub')


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Convert SWORD Bible modules to ePub format',
        prog='sword2epub'
    )
    
    parser.add_argument(
        'module_path',
        help='Path to SWORD module directory or .conf file'
    )
    
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='Output ePub file path'
    )
    
    parser.add_argument(
        '--template',
        help='Custom template directory'
    )
    
    parser.add_argument(
        '--title',
        help='Override book title'
    )
    
    parser.add_argument(
        '--author',
        help='Override author name'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    
    parser.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Suppress output except errors'
    )
    
    return parser.parse_args()


def convert(
    module_path: str,
    output_path: str,
    template_dir: str = None,
    title: str = None,
    author: str = None
) -> str:
    """
    Convert a SWORD module to ePub.
    
    Args:
        module_path: Path to SWORD module
        output_path: Output ePub path
        template_dir: Optional custom template directory
        title: Optional title override
        author: Optional author override
        
    Returns:
        Path to created ePub file
    """
    # Read module
    logger.info(f"Reading module from {module_path}")
    reader = SwordReader(module_path)
    module_info = reader.load()
    
    logger.info(f"Module: {module_info.name}")
    logger.info(f"Type: {module_info.module_type}")
    logger.info(f"Description: {module_info.description}")
    
    # Get content
    logger.info("Extracting content...")
    books = reader.get_all_content()
    logger.info(f"Found {len(books)} books")
    
    if not books:
        logger.warning("No content found in module")
        return None
    
    # Write ePub
    logger.info("Creating ePub...")
    writer = EpubWriter(
        template_dir=template_dir,
        title=title,
        author=author
    )
    
    result = writer.write(module_info, books, output_path)
    logger.info(f"Successfully created: {result}")
    
    return result


def main():
    """Main entry point"""
    args = parse_args()
    
    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    elif args.quiet:
        logging.getLogger().setLevel(logging.ERROR)
    
    try:
        result = convert(
            module_path=args.module_path,
            output_path=args.output,
            template_dir=args.template,
            title=args.title,
            author=args.author
        )
        
        if result:
            sys.exit(0)
        else:
            sys.exit(1)
            
    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
