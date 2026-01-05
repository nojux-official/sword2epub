# sword2epub

Convert SWORD Bible modules to ePub format.

This is based on [sword_studybibles](https://github.com/AndBible/sword_studybibles) but instead converts SWORD to ePub.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python sword2epub.py <module_path> -o output.epub
```

### Options

- `module_path`: Path to SWORD module directory or .conf file
- `-o, --output`: Output ePub file path
- `--template`: Custom template directory (optional)
- `--title`: Override book title
- `--author`: Override author name

## Template Customization

You can customize the ePub output by providing your own templates. Copy the `templates/` directory and modify:

- `templates/content.opf.j2` - ePub package document
- `templates/toc.ncx.j2` - Navigation
- `templates/chapter.xhtml.j2` - Chapter content
- `templates/styles.css` - Styling

Then use `--template /path/to/your/templates` when running.

## Supported Module Types

- Bible texts
- Commentaries
- General books
