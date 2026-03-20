---
name: pdf-toolkit
description: PDF document processing toolkit — compress PDFs, convert scanned/text PDFs to editable Word documents (with Chinese OCR), and extract specific chapters/sections from PDFs. Use when the user wants to manipulate PDF files.
---

# PDF Toolkit

A comprehensive skill for processing PDF documents, especially scanned Chinese documents. Covers compression, OCR-powered Word conversion, and chapter/section extraction.

## When to Activate

- User wants to **compress** a PDF file
- User wants to **convert PDF to Word** (`.docx`)
- User wants to **extract chapters/sections** from a PDF
- User says "PDF转Word", "压缩PDF", "提取章节", "截取PDF", or similar
- User has a scanned (image-based) PDF and needs editable text

## Prerequisites

All scripts require a Python 3.10+ virtual environment with dependencies installed. **Always set up the environment first:**

```bash
python3 -m venv /tmp/pdfenv
source /tmp/pdfenv/bin/activate
pip install pypdf Pillow python-docx PyMuPDF pdf2docx easyocr
```

> **Note**: `easyocr` is only needed for OCR (scanned PDF → Word). It will download ~200MB of models on first run.

---

## Feature 1: Compress PDF

Reduce PDF file size by compressing embedded images and removing unnecessary metadata.

### When to Use

- PDF file is too large to email or upload
- PDF contains high-resolution scanned images
- User wants to reduce storage usage

### How to Run

```bash
source /tmp/pdfenv/bin/activate
python3 scripts/compress_pdf.py <input.pdf> <output.pdf> [--quality 70] [--max-width 1600] [--max-height 2400]
```

### Options

| Argument | Default | Description |
|----------|---------|-------------|
| `input` | required | Path to input PDF |
| `output` | required | Path to output compressed PDF |
| `--quality` | `70` | JPEG compression quality (1-100, lower = smaller file) |
| `--max-width` | `1600` | Max image width in pixels |
| `--max-height` | `2400` | Max image height in pixels |
| `--no-metadata` | `false` | Strip all metadata from output |

### Compression Strategy

1. **Image recompression**: All embedded images are re-encoded as JPEG at the specified quality level
2. **Image downscaling**: Images larger than max dimensions are scaled down proportionally
3. **Metadata removal**: Optionally strips producer, creator, and other metadata
4. **Stream compression**: Internal PDF streams are deflate-compressed

---

## Feature 2: PDF to Word Conversion

Convert PDF documents to editable Word (`.docx`) files. Supports both text-based and scanned (image-based) PDFs.

### When to Use

- User needs an editable Word document from a PDF
- PDF is a scanned document (images only, no selectable text)
- User wants to extract text content from a Chinese-language PDF

### How to Run

**Auto-detect mode** (recommended — automatically chooses the best conversion method):

```bash
source /tmp/pdfenv/bin/activate
python3 scripts/pdf_to_word.py <input.pdf> <output.docx>
```

**Force layout-preserving mode** (keeps original layout, embeds images for scanned PDFs):

```bash
python3 scripts/pdf_to_word.py <input.pdf> <output.docx> --mode layout
```

**Force OCR mode** (uses EasyOCR to recognize text, produces editable pure-text document):

```bash
python3 scripts/pdf_to_word.py <input.pdf> <output.docx> --mode ocr
```

### Options

| Argument | Default | Description |
|----------|---------|-------------|
| `input` | required | Path to input PDF |
| `output` | required | Path to output `.docx` file |
| `--mode` | `auto` | Conversion mode: `auto`, `layout`, or `ocr` |
| `--languages` | `ch_sim,en` | OCR languages (comma-separated, EasyOCR language codes) |
| `--zoom` | `2.0` | Image rendering zoom for OCR (higher = better accuracy but slower) |
| `--save-interval` | `50` | Save intermediate results every N pages |

### How Auto-Detection Works

1. Samples the first 10 pages
2. If **most pages have selectable text** → uses `pdf2docx` (layout mode)
3. If **most pages are image-only** → uses EasyOCR (OCR mode)

### OCR Language Codes

| Language | Code |
|----------|------|
| Simplified Chinese | `ch_sim` |
| Traditional Chinese | `ch_tra` |
| English | `en` |
| Japanese | `ja` |
| Korean | `ko` |

Full list: [EasyOCR supported languages](https://www.jaided.ai/easyocr/)

### Performance Notes

- **Layout mode**: ~30 seconds for a 200-page document
- **OCR mode**: ~7 seconds per page on CPU (~23 minutes for 200 pages)
- OCR accuracy is generally good but may produce occasional misrecognized characters, especially for:
  - Handwritten annotations
  - Non-standard fonts
  - Low-quality scans
  - Tables and complex layouts

---

## Feature 3: Extract Chapters/Sections

Extract specific chapters, sections, or page ranges from a PDF into a new, standalone PDF file.

### When to Use

- User wants to split a PDF book into parts
- User needs only certain chapters from a large document
- User wants to extract a specific page range

### How to Run

**Extract by page range:**

```bash
source /tmp/pdfenv/bin/activate
python3 scripts/extract_chapters.py <input.pdf> <output.pdf> --pages 11-98,99-204
```

**Interactive mode** (scans the document, shows structure, and lets you choose):

```bash
python3 scripts/extract_chapters.py <input.pdf> <output.pdf> --interactive
```

**Extract by scanning for part/chapter markers** (auto-detection):

```bash
python3 scripts/extract_chapters.py <input.pdf> <output.pdf> --parts "第一部分,第二部分"
```

### Options

| Argument | Default | Description |
|----------|---------|-------------|
| `input` | required | Path to input PDF |
| `output` | required | Path to output PDF |
| `--pages` | — | Page ranges to extract (e.g., `1-10,20-30,50-60`). 1-indexed. |
| `--parts` | — | Comma-separated part names to search for and extract |
| `--interactive` | `false` | Interactive mode: displays structure and prompts for selection |
| `--toc` | `false` | Just display the detected structure without extracting |
| `--preview-pages` | — | Comma-separated page numbers to preview as images (saved to `/tmp/`) |
| `--ocr-sample` | `false` | Use OCR to sample page content for structure detection |

### How Structure Detection Works

For **text-based PDFs**:
1. Reads PDF bookmarks/outline if available
2. Scans page text for common section markers (第X部分, 第X章, Part, Chapter, etc.)

For **scanned PDFs** (with `--ocr-sample`):
1. Extracts key pages as images
2. Runs OCR on suspected table-of-contents pages
3. Identifies part/chapter boundaries

### Manual Workflow for Scanned PDFs

When automatic detection doesn't work well for scanned documents, use this workflow:

1. **Preview pages** to find the table of contents:
   ```bash
   python3 scripts/extract_chapters.py input.pdf --preview-pages 1,2,3,4,5,6,7,8,9,10
   ```
   This saves page images to `/tmp/page_N.jpg` for visual inspection.

2. **Calculate page offset**: Compare book page numbers in the TOC with PDF page numbers. Usually: `PDF page = book page + offset` (offset accounts for cover, preface, TOC pages).

3. **Extract by page range**:
   ```bash
   python3 scripts/extract_chapters.py input.pdf output.pdf --pages 11-98,99-204
   ```

---

## Common Workflows

### Workflow 1: Compress and extract chapters from a textbook

```bash
# 1. Extract Part 1 and Part 2
python3 scripts/extract_chapters.py textbook.pdf part1_2.pdf --pages 11-204

# 2. Compress the extracted PDF
python3 scripts/compress_pdf.py part1_2.pdf part1_2_compressed.pdf --quality 60
```

### Workflow 2: Convert a scanned Chinese textbook to editable Word

```bash
# 1. Extract the relevant chapters
python3 scripts/extract_chapters.py textbook.pdf chapters.pdf --pages 11-204

# 2. Convert to Word with OCR
python3 scripts/pdf_to_word.py chapters.pdf chapters.docx --mode ocr
```

### Workflow 3: Quick conversion of a text-based PDF to Word

```bash
python3 scripts/pdf_to_word.py report.pdf report.docx
```

---

## Key Principles

1. **Auto-detect first**: Always try auto-detection before asking the user for manual input.
2. **Preserve quality**: Default compression settings balance file size and readability.
3. **Incremental saves**: For long OCR jobs, save intermediate results to prevent data loss.
4. **Preview before extract**: For scanned PDFs, preview pages visually to identify structure before extracting.
5. **Chinese-first OCR**: Default OCR configuration prioritizes Chinese text recognition since this is the most common use case.
