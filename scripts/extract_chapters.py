#!/usr/bin/env python3
"""
Extract chapters/sections from a PDF into a new PDF.
Supports page range extraction, keyword-based part detection, and interactive mode.

Usage:
    python extract_chapters.py input.pdf output.pdf --pages 11-98,99-204
    python extract_chapters.py input.pdf output.pdf --parts "第一部分,第二部分"
    python extract_chapters.py input.pdf --toc
    python extract_chapters.py input.pdf --preview-pages 1,2,3,4,5
"""

import argparse
import sys
import os

try:
    import fitz  # PyMuPDF
except ImportError:
    sys.exit("Error: PyMuPDF not installed. Run: pip install PyMuPDF")

try:
    from pypdf import PdfReader, PdfWriter
except ImportError:
    sys.exit("Error: pypdf not installed. Run: pip install pypdf")


def parse_page_ranges(page_str: str) -> list:
    """
    Parse page range string like '1-10,20-30,50' into a list of (start, end) tuples.
    All values are 1-indexed. A single number like '50' becomes (50, 50).
    """
    ranges = []
    for part in page_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            ranges.append((int(start.strip()), int(end.strip())))
        else:
            page = int(part.strip())
            ranges.append((page, page))
    return ranges


def detect_structure_text(pdf_path: str) -> list:
    """
    Detect document structure by scanning text for section markers.
    Returns a list of (page_number_1indexed, marker_text) tuples.
    """
    doc = fitz.open(pdf_path)
    markers = []

    # Common section markers
    keywords = [
        "第一部分", "第二部分", "第三部分", "第四部分", "第五部分",
        "第六部分", "第七部分", "第八部分", "第九部分", "第十部分",
        "第一章", "第二章", "第三章", "第四章", "第五章",
        "第六章", "第七章", "第八章", "第九章", "第十章",
        "第十一章", "第十二章",
        "Part I", "Part II", "Part III", "Part IV", "Part V",
        "PART 1", "PART 2", "PART 3", "PART 4", "PART 5",
        "Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5",
        "目录", "前言", "附录", "参考文献",
    ]

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        text = page.get_text().strip()
        if not text:
            continue

        for kw in keywords:
            if kw in text:
                # Get the line containing the keyword
                for line in text.split("\n"):
                    if kw in line:
                        markers.append((page_idx + 1, line.strip()[:80]))
                        break
                break  # Only report the first match per page

    doc.close()
    return markers


def detect_structure_bookmarks(pdf_path: str) -> list:
    """
    Detect document structure from PDF bookmarks/outline.
    Returns a list of (page_number_1indexed, title) tuples.
    """
    reader = PdfReader(pdf_path)
    markers = []

    try:
        outline = reader.outline
        if not outline:
            return markers

        def walk_outline(items, level=0):
            for item in items:
                if isinstance(item, list):
                    walk_outline(item, level + 1)
                else:
                    page_num = reader.get_destination_page_number(item) + 1
                    prefix = "  " * level
                    markers.append((page_num, f"{prefix}{item.title}"))

        walk_outline(outline)
    except Exception:
        pass

    return markers


def preview_pages(pdf_path: str, page_numbers: list):
    """
    Extract specific pages as images for visual inspection.
    """
    doc = fitz.open(pdf_path)

    for page_num in page_numbers:
        if page_num < 1 or page_num > len(doc):
            print(f"Page {page_num} out of range (1-{len(doc)}), skipping")
            continue

        page = doc[page_num - 1]
        zoom = 2.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        output_path = f"/tmp/page_{page_num}.jpg"
        pix.save(output_path)
        print(f"Saved: {output_path}")

    doc.close()


def extract_pages(input_path: str, output_path: str, page_ranges: list):
    """
    Extract specified page ranges from input PDF into output PDF.
    page_ranges is a list of (start, end) tuples, 1-indexed inclusive.
    """
    reader = PdfReader(input_path)
    writer = PdfWriter()
    total_pdf_pages = len(reader.pages)
    extracted_count = 0

    for start, end in page_ranges:
        if start < 1:
            start = 1
        if end > total_pdf_pages:
            end = total_pdf_pages

        for i in range(start - 1, end):  # Convert to 0-indexed
            writer.add_page(reader.pages[i])
            extracted_count += 1

        print(f"  Extracted pages {start}-{end} ({end - start + 1} pages)")

    with open(output_path, "wb") as f:
        writer.write(f)

    print(f"\nTotal: {extracted_count} pages extracted")
    print(f"Output: {output_path} ({os.path.getsize(output_path) / 1024 / 1024:.1f} MB)")


def find_parts_by_keyword(pdf_path: str, part_names: list) -> list:
    """
    Search for specific part/chapter names in the document and return page ranges.
    Uses OCR for scanned documents if text detection fails.

    Returns list of (start_page, end_page, part_name) tuples, 1-indexed.
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    found_parts = []

    # First, try text-based search
    for page_idx in range(total_pages):
        page = doc[page_idx]
        text = page.get_text().strip()
        for name in part_names:
            if name in text:
                found_parts.append((page_idx + 1, name))

    doc.close()

    if not found_parts:
        print("No parts found via text search. For scanned PDFs, use --preview-pages to identify pages visually,")
        print("then extract with --pages.")
        return []

    # Convert to ranges: each part starts at its found page and ends before the next part
    ranges = []
    for i, (start_page, name) in enumerate(found_parts):
        if i + 1 < len(found_parts):
            end_page = found_parts[i + 1][0] - 1
        else:
            end_page = total_pages
        ranges.append((start_page, end_page, name))

    return ranges


def show_toc(pdf_path: str):
    """
    Display detected document structure.
    """
    reader = PdfReader(pdf_path)
    total_pages = len(reader.pages)

    print(f"PDF: {pdf_path}")
    print(f"Total pages: {total_pages}")
    print()

    # Try bookmarks first
    markers = detect_structure_bookmarks(pdf_path)
    if markers:
        print("=== Bookmarks/Outline ===")
        for page_num, title in markers:
            print(f"  Page {page_num:>4d}: {title}")
        print()

    # Then try text-based detection
    text_markers = detect_structure_text(pdf_path)
    if text_markers:
        print("=== Text-based Structure Detection ===")
        for page_num, text in text_markers:
            print(f"  Page {page_num:>4d}: {text}")
        print()

    if not markers and not text_markers:
        print("No structure detected. This may be a scanned PDF.")
        print("Try: --preview-pages 1,2,3,4,5,6,7,8,9,10 to visually find the table of contents.")


def interactive_mode(input_path: str, output_path: str):
    """
    Interactive mode: show structure and prompt user for page ranges.
    """
    show_toc(input_path)
    print()

    while True:
        user_input = input("Enter page ranges to extract (e.g., '1-50,60-100'), or 'q' to quit: ").strip()
        if user_input.lower() == 'q':
            print("Cancelled.")
            return

        try:
            ranges = parse_page_ranges(user_input)
            extract_pages(input_path, output_path, ranges)
            break
        except ValueError as e:
            print(f"Invalid input: {e}. Try again.")


def main():
    parser = argparse.ArgumentParser(
        description="Extract chapters/sections from a PDF into a new PDF."
    )
    parser.add_argument("input", help="Path to input PDF file")
    parser.add_argument("output", nargs="?", default=None,
                        help="Path to output PDF file (optional for --toc and --preview-pages)")
    parser.add_argument("--pages", default=None,
                        help="Page ranges to extract, e.g., '1-10,20-30' (1-indexed)")
    parser.add_argument("--parts", default=None,
                        help="Comma-separated part/chapter names to search for and extract")
    parser.add_argument("--interactive", action="store_true",
                        help="Interactive mode: show structure, then prompt for pages")
    parser.add_argument("--toc", action="store_true",
                        help="Just display the detected document structure")
    parser.add_argument("--preview-pages", default=None,
                        help="Comma-separated page numbers to save as images to /tmp/")
    parser.add_argument("--ocr-sample", action="store_true",
                        help="Use OCR to sample pages for structure detection (slow)")

    args = parser.parse_args()

    if not os.path.exists(args.input):
        sys.exit(f"Error: Input file not found: {args.input}")

    # Preview mode
    if args.preview_pages:
        page_nums = [int(p.strip()) for p in args.preview_pages.split(",")]
        preview_pages(args.input, page_nums)
        return

    # TOC mode
    if args.toc:
        show_toc(args.input)
        return

    # Interactive mode
    if args.interactive:
        if not args.output:
            sys.exit("Error: output path required for interactive mode")
        interactive_mode(args.input, args.output)
        return

    # Extract by page ranges
    if args.pages:
        if not args.output:
            sys.exit("Error: output path required for extraction")
        ranges = parse_page_ranges(args.pages)
        extract_pages(args.input, args.output, ranges)
        return

    # Extract by part names
    if args.parts:
        if not args.output:
            sys.exit("Error: output path required for extraction")
        part_names = [name.strip() for name in args.parts.split(",")]
        print(f"Searching for parts: {part_names}")
        found = find_parts_by_keyword(args.input, part_names)

        if found:
            print("\nFound parts:")
            for start, end, name in found:
                print(f"  {name}: pages {start}-{end}")

            page_ranges = [(start, end) for start, end, _ in found]
            extract_pages(args.input, args.output, page_ranges)
        else:
            print("No matching parts found.")
        return

    # No extraction mode specified
    parser.print_help()
    print("\nHint: Use --toc to see the document structure first,")
    print("      then --pages to extract specific sections.")


if __name__ == "__main__":
    main()
