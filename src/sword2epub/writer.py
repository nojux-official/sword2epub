"""
EPUB writer - creates ePub files from SWORD content
"""

import os
import uuid
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, PackageLoader, select_autoescape
from ebooklib import epub

from .reader import Book, Chapter, ModuleInfo, BOOK_NAMES

logger = logging.getLogger('sword2epub.writer')

# Default template directory (relative to this file)
DEFAULT_TEMPLATE_DIR = Path(__file__).parent / 'templates'


class EpubWriter:
    """
    Writer for creating ePub files from SWORD module content.
    
    Uses Jinja2 templates for customizable output.
    """
    
    def __init__(
        self,
        template_dir: Optional[str] = None,
        title: Optional[str] = None,
        author: Optional[str] = None,
    ):
        """
        Initialize the ePub writer.
        
        Args:
            template_dir: Custom template directory path
            title: Override book title
            author: Override author name
        """
        self.custom_title = title
        self.custom_author = author
        
        # Set up template environment
        if template_dir:
            self.template_dir = Path(template_dir)
            self.jinja_env = Environment(
                loader=FileSystemLoader(str(self.template_dir)),
                autoescape=select_autoescape(['html', 'xml', 'xhtml'])
            )
        else:
            self.template_dir = DEFAULT_TEMPLATE_DIR
            self.jinja_env = Environment(
                loader=FileSystemLoader(str(DEFAULT_TEMPLATE_DIR)),
                autoescape=select_autoescape(['html', 'xml', 'xhtml'])
            )
        
        self.book: Optional[epub.EpubBook] = None
    
    def _create_book(self, module_info: ModuleInfo) -> epub.EpubBook:
        """Create and initialize the ePub book"""
        book = epub.EpubBook()
        
        # Set metadata
        book.set_identifier(str(uuid.uuid4()))
        book.set_title(self.custom_title or module_info.description or module_info.name)
        book.set_language(module_info.language or 'en')
        
        author = self.custom_author or module_info.extra.get('DistributionSource', '')
        if author:
            book.add_author(author)
        
        # Add metadata
        book.add_metadata('DC', 'date', datetime.now().isoformat())
        book.add_metadata('DC', 'source', f'SWORD module: {module_info.name}')
        
        return book
    
    def _load_css(self) -> str:
        """Load CSS from template"""
        css_path = self.template_dir / 'styles.css'
        if css_path.exists():
            return css_path.read_text()
        return self._default_css()
    
    def _default_css(self) -> str:
        """Default CSS styles"""
        return """
body {
    font-family: Georgia, serif;
    line-height: 1.6;
    margin: 1em;
}

h1 {
    font-size: 1.8em;
    margin-top: 1em;
    margin-bottom: 0.5em;
    text-align: center;
}

h2 {
    font-size: 1.4em;
    margin-top: 1.5em;
    margin-bottom: 0.5em;
}

.verse {
    margin: 0.2em 0;
}

.verse-num {
    font-size: 0.75em;
    vertical-align: super;
    color: #666;
    margin-right: 0.2em;
}

.chapter-num {
    font-size: 1.5em;
    font-weight: bold;
    color: #333;
    float: left;
    margin-right: 0.3em;
    line-height: 1;
}

p {
    margin: 0.5em 0;
    text-align: justify;
}

.book-intro {
    font-style: italic;
    margin-bottom: 1em;
}
"""
    
    def _render_chapter(self, book_name: str, chapter: Chapter) -> str:
        """Render a chapter using template"""
        try:
            template = self.jinja_env.get_template('chapter.xhtml.j2')
            return template.render(
                book_name=book_name,
                chapter=chapter,
                human_book_name=BOOK_NAMES.get(chapter.book, chapter.book)
            )
        except Exception:
            # Fallback to basic rendering
            return self._render_chapter_basic(book_name, chapter)
    
    def _render_chapter_basic(self, book_name: str, chapter: Chapter) -> str:
        """Basic chapter rendering without template"""
        html = f'''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head>
    <title>{book_name} {chapter.chapter}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <h2>{book_name} {chapter.chapter}</h2>
    <div class="chapter">
'''
        for verse in chapter.verses:
            html += f'        <span class="verse"><span class="verse-num">{verse.verse}</span>{verse.text}</span>\n'
        
        html += '''    </div>
</body>
</html>'''
        return html
    
    def _render_book_intro(self, book: Book) -> str:
        """Render book introduction/title page"""
        try:
            template = self.jinja_env.get_template('book_intro.xhtml.j2')
            return template.render(
                book=book,
                human_name=BOOK_NAMES.get(book.osis_name, book.name)
            )
        except Exception:
            return f'''<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{book.name}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <h1>{BOOK_NAMES.get(book.osis_name, book.name)}</h1>
</body>
</html>'''
    
    def write(
        self,
        module_info: ModuleInfo,
        books: List[Book],
        output_path: str
    ) -> str:
        """
        Write content to ePub file.
        
        Args:
            module_info: Module metadata
            books: List of Book objects with content
            output_path: Output file path
            
        Returns:
            Path to written file
        """
        self.book = self._create_book(module_info)
        
        # Add CSS
        css_content = self._load_css()
        css_item = epub.EpubItem(
            uid="style",
            file_name="styles.css",
            media_type="text/css",
            content=css_content
        )
        self.book.add_item(css_item)
        
        # Track items for spine and TOC
        spine_items = ['nav']
        toc = []
        
        # Process each book
        for bible_book in books:
            book_toc = []
            human_name = BOOK_NAMES.get(bible_book.osis_name, bible_book.name)
            
            # Add book intro
            intro_content = self._render_book_intro(bible_book)
            intro_id = f'intro_{bible_book.osis_name}'
            intro_item = epub.EpubHtml(
                title=human_name,
                file_name=f'{intro_id}.xhtml',
                lang='en'
            )
            intro_item.content = intro_content
            intro_item.add_item(css_item)
            self.book.add_item(intro_item)
            spine_items.append(intro_item)
            
            # Add chapters
            for chapter in bible_book.chapters:
                chapter_content = self._render_chapter(human_name, chapter)
                chapter_id = f'{bible_book.osis_name}_{chapter.chapter}'
                
                chapter_item = epub.EpubHtml(
                    title=f'{human_name} {chapter.chapter}',
                    file_name=f'{chapter_id}.xhtml',
                    lang='en'
                )
                chapter_item.content = chapter_content
                chapter_item.add_item(css_item)
                self.book.add_item(chapter_item)
                spine_items.append(chapter_item)
                
                book_toc.append(chapter_item)
            
            # Add book section to TOC
            if book_toc:
                toc.append((
                    epub.Section(human_name),
                    book_toc
                ))
        
        # Set TOC and spine
        self.book.toc = toc
        self.book.spine = spine_items
        
        # Add navigation files
        self.book.add_item(epub.EpubNcx())
        self.book.add_item(epub.EpubNav())
        
        # Write file
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        epub.write_epub(str(output_path), self.book, {})
        logger.info(f"Written ePub to {output_path}")
        
        return str(output_path)
