# sword2epub

## What is this?

**sword2epub** converts SWORD Bible modules into **ePub** files — readable on e-readers or in any e-book reading software, such as [Calibre](https://calibre-ebook.com/).

SWORD is the open-source Bible platform by CrossWire Bible Society. SWORD's data ships as **SWORD modules** (Bibles, commentaries, books, etc.)

## Installation

Requires Python ≥ 3.8.

Clone the repo or download the zip: <https://github.com/nojux-official/sword2epub/archive/refs/heads/main.zip>.

```bash
pip install -r requirements.txt
```

## Usage

Run from the repository root:

```bash
python sword2epub.py <module_path> -o output.epub
```

### Arguments

| Argument | Description |
|---|---|
| `module_path` | Path to SWORD module directory or `.conf` file (required) |
| `-o, --output` | Output ePub file path (required) |
| `--template` | Custom template directory |
| `--title` | Override book title |
| `--author` | Override author name |
| `-v, --verbose` | Enable verbose output |
| `-q, --quiet` | Suppress output except errors |

### Example

```bash
sword2epub LTKBV -o LTKBV.epub
```

## Supported module types

- Bibles (OT/NT) — tested and working
- Commentaries / general books — not yet.

## Getting modules

SWORD modules are free to download from CrossWire:

- SWORD add-ins — Bibles, commentaries, and more: <https://ftp.crosswire.org/sword/modules/index.jsp>
- Direct bible zip downloads (raw data): <https://ftp.crosswire.org/ftpmirror/pub/sword/packages/rawzip/>

Each zip contains two folders: `mods.d` (module config) and `modules` (book data). Move them into a single named directory, e.g. `LTKBV/`:

```
LTKBV/
├── mods.d/
│   └── ltkbb.conf
└── modules/
    └── texts/
```

Then use the **named directory** as the `module_path` argument — not the zip or the inner folders:

```bash
sword2epub LTKBV -o LTKBV.epub
```

## Template Customization (Optional)

The ePub output is rendered with Jinja2 templates in `src/sword2epub/templates/`:

- `book_intro.xhtml.j2` — book title pages
- `chapter.xhtml.j2` — chapter content
- `styles.css` — styling

Copy the directory, modify, then pass it with `--template`:

```bash
sword2epub LTKBV -o LTKBV.epub --template /path/to/your/templates
```

## Credits

Inspired by [sword_studybibles](https://github.com/AndBible/sword_studybibles).

## License

GPL v3 — see [LICENCE.txt](LICENCE.txt).
