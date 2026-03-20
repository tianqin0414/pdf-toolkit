#!/usr/bin/env python3
"""
Convert PDF to editable Word document (.docx).
Supports both text-based PDFs (layout mode) and scanned PDFs (OCR mode).

Usage:
    python pdf_to_word.py input.pdf output.docx [--mode auto|layout|ocr] [--languages ch_sim,en] [--zoom 2.0]
"""

import argparse
import sys
import os
import time

try:
    import fitz  # PyMuPDF
except ImportError:
    sys.exit("Error: PyMuPDF not installed. Run: pip install PyMuPDF")


def detect_pdf_type(pdf_path: str, sample_pages: int = 10) -> str:
    """
    Detect whether a PDF is text-based or scanned (image-based).

    Returns 'text' or 'scanned'.
    """
    doc = fitz.open(pdf_path)
    total = min(len(doc), sample_pages)
    text_pages = 0
    image_pages = 0

    for i in range(total):
        page = doc[i]
        text = page.get_text().strip()
        images = page.get_images()

        if len(text) > 50:
            text_pages += 1
        elif images:
            image_pages += 1

    doc.close()

    if text_pages > image_pages:
        return "text"
    else:
        return "scanned"


def convert_layout(pdf_path: str, docx_path: str):
    """
    Convert PDF to Word preserving layout using pdf2docx.
    Best for text-based PDFs or when you want to keep original formatting.
    """
    try:
        from pdf2docx import Converter
    except ImportError:
        sys.exit("Error: pdf2docx not installed. Run: pip install pdf2docx")

    print("Converting with layout preservation (pdf2docx)...")
    start = time.time()

    cv = Converter(pdf_path)
    cv.convert(docx_path)
    cv.close()

    elapsed = time.time() - start
    print(f"Done in {elapsed:.1f}s")


def convert_ocr(pdf_path: str, docx_path: str, languages: list = None,
                zoom: float = 2.0, save_interval: int = 50):
    """
    Convert scanned PDF to Word using OCR (EasyOCR).
    Produces an editable text document.
    """
    try:
        import easyocr
    except ImportError:
        sys.exit("Error: easyocr not installed. Run: pip install easyocr")

    try:
        from docx import Document
        from docx.shared import Pt, Inches
    except ImportError:
        sys.exit("Error: python-docx not installed. Run: pip install python-docx")

    from PIL import Image
    import io

    if languages is None:
        languages = ["ch_sim", "en"]

    print(f"Initializing EasyOCR with languages: {languages}...")
    reader = easyocr.Reader(languages, gpu=False)

    print(f"Opening PDF: {pdf_path}")
    pdf = fitz.open(pdf_path)
    total_pages = len(pdf)
    print(f"Total pages: {total_pages}")

    doc = Document()

    # Set default style
    style = doc.styles['Normal']
    font = style.font
    font.size = Pt(11)

    # Set page margins
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    start_time = time.time()

    for page_idx in range(total_pages):
        page = pdf[page_idx]

        # Render page to image
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")

        # Run OCR
        results = reader.readtext(img_data, detail=0, paragraph=True)

        if results:
            for line in results:
                line = line.strip()
                if not line:
                    continue
                p = doc.add_paragraph()
                run = p.add_run(line)
                run.font.size = Pt(11)

        # Page break (except last page)
        if page_idx < total_pages - 1:
            doc.add_page_break()

        elapsed = time.time() - start_time
        avg_per_page = elapsed / (page_idx + 1)
        remaining = avg_per_page * (total_pages - page_idx - 1)

        print(f"[{page_idx + 1}/{total_pages}] "
              f"Elapsed: {elapsed:.0f}s, "
              f"ETA: {remaining:.0f}s (~{remaining / 60:.0f}min)", flush=True)

        # Save intermediate results
        if save_interval > 0 and (page_idx + 1) % save_interval == 0:
            doc.save(docx_path)
            print(f"  -> Intermediate save at page {page_idx + 1}", flush=True)

    print(f"\nSaving final document to {docx_path}...")
    doc.save(docx_path)

    total_time = time.time() - start_time
    print(f"Done! Total time: {total_time:.0f}s ({total_time / 60:.1f}min)")


def main():
    parser = argparse.ArgumentParser(
        description="Convert PDF to editable Word document (.docx)"
    )
    parser.add_argument("input", help="Path to input PDF file")
    parser.add_argument("output", help="Path to output .docx file")
    parser.add_argument("--mode", choices=["auto", "layout", "ocr"], default="auto",
                        help="Conversion mode (default: auto)")
    parser.add_argument("--languages", default="ch_sim,en",
                        help="OCR languages, comma-separated (default: ch_sim,en)")
    parser.add_argument("--zoom", type=float, default=2.0,
                        help="Image rendering zoom for OCR (default: 2.0)")
    parser.add_argument("--save-interval", type=int, default=50,
                        help="Save intermediate results every N pages during OCR (default: 50)")

    args = parser.parse_args()

    if not os.path.exists(args.input):
        sys.exit(f"Error: Input file not found: {args.input}")

    mode = args.mode
    if mode == "auto":
        print("Detecting PDF type...")
        pdf_type = detect_pdf_type(args.input)
        print(f"Detected: {pdf_type}")
        mode = "layout" if pdf_type == "text" else "ocr"

    print(f"Using mode: {mode}")

    if mode == "layout":
        convert_layout(args.input, args.output)
    elif mode == "ocr":
        languages = [lang.strip() for lang in args.languages.split(",")]
        convert_ocr(args.input, args.output,
                     languages=languages,
                     zoom=args.zoom,
                     save_interval=args.save_interval)

    output_size = os.path.getsize(args.output)
    print(f"\nOutput: {args.output} ({output_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
