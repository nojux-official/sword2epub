"""
EPUB writer - creates ePub files from SWORD content
"""

import os
import uuid
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape
from ebooklib import epub

from .reader import Book, Chapter, ModuleInfo, BOOK_NAMES

logger = logging.getLogger('sword2epub.writer')

# Default template directory (relative to this file)
DEFAULT_TEMPLATE_DIR = Path(__file__).parent / 'templates'

# Lithuanian book names
BOOK_NAMES_LT = {
    'Gen': 'Pradžios', 'Exod': 'Išėjimo', 'Lev': 'Kunigų', 'Num': 'Skaičių',
    'Deut': 'Pakartoto Įstatymo', 'Josh': 'Jozuės', 'Judg': 'Teisėjų', 'Ruth': 'Rutos',
    '1Sam': '1 Samuelio', '2Sam': '2 Samuelio', '1Kgs': '1 Karalių', '2Kgs': '2 Karalių',
    '1Chr': '1 Kronikų', '2Chr': '2 Kronikų', 'Ezra': 'Ezros', 'Neh': 'Nehemijo',
    'Esth': 'Esteros', 'Job': 'Jobo', 'Ps': 'Psalmių', 'Prov': 'Patarlių',
    'Eccl': 'Mokytojo', 'Song': 'Giesmių Giesmės', 'Isa': 'Izaijo', 'Jer': 'Jeremijo',
    'Lam': 'Raudų', 'Ezek': 'Ezechielio', 'Dan': 'Danieliaus', 'Hos': 'Ozėjo',
    'Joel': 'Joelio', 'Amos': 'Amoso', 'Obad': 'Abdijo', 'Jonah': 'Jonos',
    'Mic': 'Michėjo', 'Nah': 'Nahumo', 'Hab': 'Habakuko', 'Zeph': 'Sofonijo',
    'Hag': 'Agėjo', 'Zech': 'Zacharijo', 'Mal': 'Malachijo',
    'Matt': 'Mato', 'Mark': 'Morkaus', 'Luke': 'Luko', 'John': 'Jono',
    'Acts': 'Apaštalų darbai', 'Rom': 'Romiečiams', '1Cor': '1 Korintiečiams', '2Cor': '2 Korintiečiams',
    'Gal': 'Galatams', 'Eph': 'Efeziečiams', 'Phil': 'Filipiečiams', 'Col': 'Kolosiečiams',
    '1Thess': '1 Tesalonikiečiams', '2Thess': '2 Tesalonikiečiams', '1Tim': '1 Timotiejui',
    '2Tim': '2 Timotiejui', 'Titus': 'Titui', 'Phlm': 'Filemonui', 'Heb': 'Hebrajams',
    'Jas': 'Jokūbo', '1Pet': '1 Petro', '2Pet': '2 Petro', '1John': '1 Jono',
    '2John': '2 Jono', '3John': '3 Jono', 'Jude': 'Judo', 'Rev': 'Apreiškimo'
}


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
        language: str = 'en',
    ):
        """
        Initialize the ePub writer.
        
        Args:
            template_dir: Custom template directory path
            title: Override book title
            author: Override author name
            language: Language code for book names
        """
        self.custom_title = title
        self.custom_author = author
        self.language = language
        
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
    
    def get_book_name(self, osis_name: str, fallback: str = None) -> str:
        """Get localized book name"""
        if self.language == 'lt':
            return BOOK_NAMES_LT.get(osis_name, fallback or osis_name)
        return BOOK_NAMES.get(osis_name, fallback or osis_name)
    
    def _create_book(self, module_info: ModuleInfo) -> epub.EpubBook:
        """Create and initialize the ePub book"""
        book = epub.EpubBook()
        
        # Set metadata
        book.set_identifier(str(uuid.uuid4()))
        book.set_title(self.custom_title or module_info.description or module_info.name)
        book.set_language(module_info.language or 'en')
        
        # Update language from module
        if module_info.language:
            self.language = module_info.language
        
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

h3 {
    font-size: 1.2em;
    margin-top: 1em;
    margin-bottom: 0.3em;
    display: inline;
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
    margin-right: 0.3em;
}

p {
    margin: 0.5em 0;
    text-align: justify;
}

.book-intro {
    font-style: italic;
    margin-bottom: 1em;
}

/* Table of contents */
.toc-list {
    list-style: none;
    padding: 0;
    columns: 2;
}

.toc-list li {
    margin: 0.5em 0;
}

.toc-list a {
    text-decoration: none;
    color: #333;
}

.toc-list a:hover {
    text-decoration: underline;
}

/* Chapter links on book page */
.chapter-links {
    margin-top: 1em;
}

.chapter-links a {
    display: inline-block;
    width: 2.5em;
    height: 2.5em;
    line-height: 2.5em;
    text-align: center;
    margin: 0.2em;
    border: 1px solid #ccc;
    text-decoration: none;
    color: #333;
}

.chapter-links a:hover {
    background: #f0f0f0;
}

/* Chapter content - no page break */
.chapter {
    margin-bottom: 2em;
}

.chapter-header {
    margin-top: 1.5em;
    margin-bottom: 0.5em;
}
"""
    
    def _render_title_page(self, module_info: ModuleInfo) -> str:
        """Render the title page"""
        try:
            template = self.jinja_env.get_template('title_page.xhtml.j2')
            return template.render(module_info=module_info)
        except Exception:
            title = self.custom_title or module_info.description or module_info.name
            return f'''<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{title}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <div style="text-align: center; margin-top: 30%;">
        <h1>{title}</h1>
    </div>
</body>
</html>'''
    
    def _render_contents_page(self, books: List[Book]) -> str:
        """Render the table of contents page with links to books"""
        try:
            template = self.jinja_env.get_template('contents.xhtml.j2')
            book_data = [(b, self.get_book_name(b.osis_name, b.name)) for b in books]
            return template.render(books=book_data, title="Turinys" if self.language == 'lt' else "Contents")
        except Exception:
            title = "Turinys" if self.language == 'lt' else "Contents"
            html = f'''<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{title}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <h1>{title}</h1>
    <ul class="toc-list">
'''
            for book in books:
                name = self.get_book_name(book.osis_name, book.name)
                html += f'        <li><a href="book_{book.osis_name}.xhtml">{name}</a></li>\n'
            
            html += '''    </ul>
</body>
</html>'''
            return html
    
    def _render_book_page(self, book: Book) -> str:
        """Render a book page with chapter links"""
        name = self.get_book_name(book.osis_name, book.name)
        try:
            template = self.jinja_env.get_template('book_page.xhtml.j2')
            return template.render(book=book, book_name=name)
        except Exception:
            toc_label = "Turinys" if self.language == 'lt' else "Contents"
            html = f'''<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{name}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <div class="nav-bar">
        <a href="contents.xhtml">← {toc_label}</a>
    </div>
    <h1>{name}</h1>
    <div class="chapter-links">
'''
            for chapter in book.chapters:
                html += f'        <a href="{book.osis_name}_content.xhtml#chapter_{chapter.chapter}">{chapter.chapter}</a>\n'
            
            html += '''    </div>
</body>
</html>'''
            return html
    
    def _render_book_content(self, book: Book) -> str:
        """Render all chapters of a book in a single file (no page breaks)"""
        book_name = self.get_book_name(book.osis_name, book.name)
        try:
            template = self.jinja_env.get_template('book_content.xhtml.j2')
            return template.render(book=book, book_name=book_name)
        except Exception:
            toc_label = "Turinys" if self.language == 'lt' else "Contents"
            html = f'''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head>
    <title>{book_name}</title>
    <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
    <div class="nav-bar">
        <a href="book_{book.osis_name}.xhtml">← {book_name}</a>
        <a href="contents.xhtml" class="nav-right">{toc_label}</a>
    </div>
    <h1>{book_name}</h1>
'''
            for chapter in book.chapters:
                html += f'    <div class="chapter" id="chapter_{chapter.chapter}">\n'
                html += f'        <a href="book_{book.osis_name}.xhtml" class="chapter-num">{chapter.chapter}</a>\n'
                for verse in chapter.verses:
                    html += f'        <span class="verse"><span class="verse-num">{verse.verse}</span>{verse.text}</span>\n'
                html += '    </div>\n'
            
            html += '''</body>
</html>'''
            return html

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
        
        # 1. Title page
        title_content = self._render_title_page(module_info)
        title_item = epub.EpubHtml(
            title=module_info.description or module_info.name,
            file_name='title.xhtml',
            lang=self.language
        )
        title_item.content = title_content
        title_item.add_item(css_item)
        self.book.add_item(title_item)
        spine_items.append(title_item)
        
        # 2. Contents page (links to books)
        contents_content = self._render_contents_page(books)
        contents_item = epub.EpubHtml(
            title="Turinys" if self.language == 'lt' else "Contents",
            file_name='contents.xhtml',
            lang=self.language
        )
        contents_item.content = contents_content
        contents_item.add_item(css_item)
        self.book.add_item(contents_item)
        spine_items.append(contents_item)
        toc.append(contents_item)
        
        # 3. Process each book
        book_toc_items = []
        for bible_book in books:
            book_name = self.get_book_name(bible_book.osis_name, bible_book.name)
            
            # Book page with chapter links
            book_page_content = self._render_book_page(bible_book)
            book_page_item = epub.EpubHtml(
                title=book_name,
                file_name=f'book_{bible_book.osis_name}.xhtml',
                lang=self.language
            )
            book_page_item.content = book_page_content
            book_page_item.add_item(css_item)
            self.book.add_item(book_page_item)
            spine_items.append(book_page_item)
            
            # Book content (all chapters in one file, no page breaks)
            book_content = self._render_book_content(bible_book)
            book_content_item = epub.EpubHtml(
                title=f'{book_name}',
                file_name=f'{bible_book.osis_name}_content.xhtml',
                lang=self.language
            )
            book_content_item.content = book_content
            book_content_item.add_item(css_item)
            self.book.add_item(book_content_item)
            spine_items.append(book_content_item)
            
            # Add to TOC
            book_toc_items.append((book_page_item, book_name))
        
        # Build simple TOC structure (just books)
        for book_item, book_name in book_toc_items:
            toc.append(book_item)
        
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
