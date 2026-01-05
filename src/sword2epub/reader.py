"""
SWORD module reader - reads SWORD Bible modules
"""

import os
import re
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Iterator
from dataclasses import dataclass, field
from configparser import ConfigParser

logger = logging.getLogger('sword2epub.reader')


@dataclass
class ModuleInfo:
    """Metadata about a SWORD module"""
    name: str
    description: str = ''
    module_type: str = 'Bible'  # Bible, Commentary, GenBook
    language: str = 'en'
    version: str = ''
    encoding: str = 'UTF-8'
    source_type: str = ''
    data_path: str = ''
    conf_path: str = ''
    extra: Dict[str, str] = field(default_factory=dict)


@dataclass
class Verse:
    """A single verse"""
    book: str
    chapter: int
    verse: int
    text: str
    
    @property
    def reference(self) -> str:
        return f"{self.book}.{self.chapter}.{self.verse}"


@dataclass
class Chapter:
    """A chapter containing verses"""
    book: str
    chapter: int
    verses: List[Verse] = field(default_factory=list)
    
    @property
    def reference(self) -> str:
        return f"{self.book}.{self.chapter}"


@dataclass
class Book:
    """A book containing chapters"""
    name: str
    osis_name: str
    chapters: List[Chapter] = field(default_factory=list)


# OSIS book names
OSIS_BOOKS = [
    'Gen', 'Exod', 'Lev', 'Num', 'Deut', 'Josh', 'Judg', 'Ruth',
    '1Sam', '2Sam', '1Kgs', '2Kgs', '1Chr', '2Chr', 'Ezra', 'Neh',
    'Esth', 'Job', 'Ps', 'Prov', 'Eccl', 'Song', 'Isa', 'Jer',
    'Lam', 'Ezek', 'Dan', 'Hos', 'Joel', 'Amos', 'Obad', 'Jonah',
    'Mic', 'Nah', 'Hab', 'Zeph', 'Hag', 'Zech', 'Mal',
    'Matt', 'Mark', 'Luke', 'John', 'Acts', 'Rom', '1Cor', '2Cor',
    'Gal', 'Eph', 'Phil', 'Col', '1Thess', '2Thess', '1Tim', '2Tim',
    'Titus', 'Phlm', 'Heb', 'Jas', '1Pet', '2Pet', '1John', '2John',
    '3John', 'Jude', 'Rev'
]

# Human-readable book names
BOOK_NAMES = {
    'Gen': 'Genesis', 'Exod': 'Exodus', 'Lev': 'Leviticus', 'Num': 'Numbers',
    'Deut': 'Deuteronomy', 'Josh': 'Joshua', 'Judg': 'Judges', 'Ruth': 'Ruth',
    '1Sam': '1 Samuel', '2Sam': '2 Samuel', '1Kgs': '1 Kings', '2Kgs': '2 Kings',
    '1Chr': '1 Chronicles', '2Chr': '2 Chronicles', 'Ezra': 'Ezra', 'Neh': 'Nehemiah',
    'Esth': 'Esther', 'Job': 'Job', 'Ps': 'Psalms', 'Prov': 'Proverbs',
    'Eccl': 'Ecclesiastes', 'Song': 'Song of Solomon', 'Isa': 'Isaiah', 'Jer': 'Jeremiah',
    'Lam': 'Lamentations', 'Ezek': 'Ezekiel', 'Dan': 'Daniel', 'Hos': 'Hosea',
    'Joel': 'Joel', 'Amos': 'Amos', 'Obad': 'Obadiah', 'Jonah': 'Jonah',
    'Mic': 'Micah', 'Nah': 'Nahum', 'Hab': 'Habakkuk', 'Zeph': 'Zephaniah',
    'Hag': 'Haggai', 'Zech': 'Zechariah', 'Mal': 'Malachi',
    'Matt': 'Matthew', 'Mark': 'Mark', 'Luke': 'Luke', 'John': 'John',
    'Acts': 'Acts', 'Rom': 'Romans', '1Cor': '1 Corinthians', '2Cor': '2 Corinthians',
    'Gal': 'Galatians', 'Eph': 'Ephesians', 'Phil': 'Philippians', 'Col': 'Colossians',
    '1Thess': '1 Thessalonians', '2Thess': '2 Thessalonians', '1Tim': '1 Timothy',
    '2Tim': '2 Timothy', 'Titus': 'Titus', 'Phlm': 'Philemon', 'Heb': 'Hebrews',
    'Jas': 'James', '1Pet': '1 Peter', '2Pet': '2 Peter', '1John': '1 John',
    '2John': '2 John', '3John': '3 John', 'Jude': 'Jude', 'Rev': 'Revelation'
}


class SwordReader:
    """
    Reader for SWORD Bible modules.
    
    Supports reading from:
    - Module directory with mods.d/*.conf and modules/ data
    - Direct path to .conf file
    """
    
    def __init__(self, path: str):
        """
        Initialize reader with path to module.
        
        Args:
            path: Path to module directory, .conf file, or sword modules root
        """
        self.path = Path(path)
        self.module_info: Optional[ModuleInfo] = None
        self._sword_module = None
        
    def _find_conf_file(self) -> Optional[Path]:
        """Find the .conf file for the module"""
        if self.path.suffix == '.conf':
            return self.path
        
        # Look in mods.d directory
        mods_d = self.path / 'mods.d'
        if mods_d.exists():
            conf_files = list(mods_d.glob('*.conf'))
            if conf_files:
                return conf_files[0]
        
        # Look for conf file in path itself
        conf_files = list(self.path.glob('*.conf'))
        if conf_files:
            return conf_files[0]
            
        return None
    
    def _parse_conf(self, conf_path: Path) -> ModuleInfo:
        """Parse SWORD .conf file"""
        config = ConfigParser()
        # SWORD conf files have sections like [ModuleName]
        with open(conf_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse manually since SWORD conf format is not standard INI
        info = ModuleInfo(name='', conf_path=str(conf_path))
        
        current_section = None
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Section header
            if line.startswith('[') and line.endswith(']'):
                current_section = line[1:-1]
                info.name = current_section
                continue
            
            # Key=Value pair
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                if key == 'Description':
                    info.description = value
                elif key == 'ModDrv':
                    info.source_type = value
                elif key == 'DataPath':
                    info.data_path = value
                elif key == 'Lang':
                    info.language = value
                elif key == 'Encoding':
                    info.encoding = value
                elif key == 'Version':
                    info.version = value
                elif key == 'Category':
                    if 'Commentary' in value:
                        info.module_type = 'Commentary'
                    elif 'Book' in value:
                        info.module_type = 'GenBook'
                else:
                    info.extra[key] = value
        
        return info
    
    def load(self) -> ModuleInfo:
        """
        Load module metadata.
        
        Returns:
            ModuleInfo with module metadata
        """
        conf_path = self._find_conf_file()
        if not conf_path:
            raise FileNotFoundError(f"No .conf file found in {self.path}")
        
        self.module_info = self._parse_conf(conf_path)
        logger.info(f"Loaded module: {self.module_info.name}")
        
        return self.module_info
    
    def _get_sword_root(self) -> Path:
        """
        Find the SWORD module root directory (containing mods.d/).
        """
        path = self.path
        
        # If it's a .conf file, go up to parent of mods.d
        if path.suffix == '.conf':
            return path.parent.parent
        
        # If path contains mods.d, use it directly
        if (path / 'mods.d').exists():
            return path
        
        # Check if we're inside mods.d
        if path.name == 'mods.d':
            return path.parent
            
        # Check parent
        if (path.parent / 'mods.d').exists():
            return path.parent
            
        return path
    
    def _init_pysword(self):
        """Initialize pysword module for reading"""
        if self._sword_module is not None:
            return
            
        try:
            from pysword.modules import SwordModules
            
            # Determine sword path - must be directory containing mods.d/
            sword_path = self._get_sword_root()
            logger.debug(f"Using SWORD path: {sword_path}")
            
            modules = SwordModules(str(sword_path))
            found = modules.parse_modules()
            logger.debug(f"Found modules: {list(found.keys())}")
            
            if self.module_info and self.module_info.name in found:
                self._sword_module = modules.get_bible_from_module(self.module_info.name)
            elif found:
                # Use first found module
                first_name = list(found.keys())[0]
                self._sword_module = modules.get_bible_from_module(first_name)
                if not self.module_info:
                    self.module_info = ModuleInfo(name=first_name)
                    
            self._structure = self._sword_module.get_structure() if self._sword_module else None
                
        except ImportError:
            logger.warning("pysword not installed, falling back to manual parsing")
        except Exception as e:
            logger.warning(f"pysword initialization failed: {e}")
    
    def iter_books(self) -> Iterator[Book]:
        """
        Iterate over books in the module.
        
        Yields:
            Book objects with chapters and verses
        """
        self._init_pysword()
        
        if self._sword_module:
            yield from self._iter_books_pysword()
        else:
            yield from self._iter_books_manual()
    
    def _iter_books_pysword(self) -> Iterator[Book]:
        """Iterate using pysword library"""
        if not self._structure:
            return
        
        # Get all books from structure
        all_books = self._structure.get_books()
        
        for testament in ['ot', 'nt']:
            testament_books = all_books.get(testament, [])
            
            for book_struct in testament_books:
                osis_name = book_struct.osis_name
                human_name = book_struct.name
                
                try:
                    book = Book(
                        name=human_name,
                        osis_name=osis_name
                    )
                    
                    # Iterate through chapters
                    num_chapters = book_struct.num_chapters
                    
                    for chap_num in range(1, num_chapters + 1):
                        chapter = Chapter(book=osis_name, chapter=chap_num)
                        
                        # Get verses for this chapter using get_iter
                        verse_num = 1
                        for verse_text in self._sword_module.get_iter(osis_name, chap_num):
                            if verse_text and verse_text.strip():
                                verse = Verse(
                                    book=osis_name,
                                    chapter=chap_num,
                                    verse=verse_num,
                                    text=verse_text.strip()
                                )
                                chapter.verses.append(verse)
                            verse_num += 1
                        
                        if chapter.verses:
                            book.chapters.append(chapter)
                    
                    if book.chapters:
                        logger.debug(f"Loaded book {osis_name} with {len(book.chapters)} chapters")
                        yield book
                        
                except Exception as e:
                    logger.debug(f"Skipping book {osis_name}: {e}")
    
    def _iter_books_manual(self) -> Iterator[Book]:
        """
        Manual iteration fallback when pysword is not available.
        This is a simplified implementation.
        """
        logger.warning("Manual parsing not fully implemented, install pysword for best results")
        # Yield empty for now - would need to implement SWORD binary format parsing
        return
        yield  # Make it a generator
    
    def get_all_content(self) -> List[Book]:
        """Get all books as a list"""
        return list(self.iter_books())
