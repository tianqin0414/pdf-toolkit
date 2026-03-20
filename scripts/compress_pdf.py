#!/usr/bin/env python3
"""
Compress PDF by recompressing images and removing unnecessary data.

Usage:
    python compress_pdf.py input.pdf output.pdf [--quality 70] [--max-width 1600] [--max-height 2400] [--no-metadata]
"""

import argparse
import sys
import os

try:
    import fitz  # PyMuPDF
except ImportError:
    sys.exit("Error: PyMuPDF not installed. Run: pip install PyMuPDF")

try:
    from PIL import Image
except ImportError:
    sys.exit("Error: Pillow not installed. Run: pip install Pillow")

import io


def compress_pdf(input_path: str, output_path: str, quality: int = 70,
                 max_width: int = 1600, max_height: int = 2400,
                 strip_metadata: bool = False) -> dict:
    """
    Compress a PDF by recompressing images in-place using PyMuPDF.

    Returns a dict with compression stats.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    input_size = os.path.getsize(input_path)
    doc = fitz.open(input_path)
    total_pages = len(doc)
    images_processed = 0
    images_skipped = 0

    print(f"Input: {input_path} ({input_size / 1024 / 1024:.1f} MB, {total_pages} pages)")
    print(f"Settings: quality={quality}, max_size={max_width}x{max_height}")

    # Collect all unique image xrefs across the document
    xref_set = set()
    for page_idx in range(total_pages):
        page = doc[page_idx]
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            xref_set.add(xref)

    print(f"Found {len(xref_set)} unique images to process")

    for xref in sorted(xref_set):
        try:
            base_image = doc.extract_image(xref)
            if base_image is None:
                images_skipped += 1
                continue

            img_bytes = base_image["image"]
            original_size = len(img_bytes)

            # Open with PIL
            img = Image.open(io.BytesIO(img_bytes))

            # Convert to RGB if necessary (JPEG doesn't support alpha)
            if img.mode in ("RGBA", "P", "PA", "LA"):
                img = img.convert("RGB")
            elif img.mode not in ("RGB", "L"):
                img = img.convert("RGB")

            # Downscale if needed
            w, h = img.size
            if w > max_width or h > max_height:
                ratio = min(max_width / w, max_height / h)
                new_w = int(w * ratio)
                new_h = int(h * ratio)
                img = img.resize((new_w, new_h), Image.LANCZOS)

            # Compress to JPEG
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality, optimize=True)
            compressed_bytes = buf.getvalue()

            # Only replace if the compressed version is actually smaller
            if len(compressed_bytes) < original_size:
                # Replace image data in the PDF using PyMuPDF
                doc.update_stream(xref, compressed_bytes)

                # Update the image dictionary entries
                doc.xref_set_key(xref, "Filter", "/DCTDecode")
                doc.xref_set_key(xref, "ColorSpace", "/DeviceRGB" if img.mode == "RGB" else "/DeviceGray")
                doc.xref_set_key(xref, "Width", str(img.size[0]))
                doc.xref_set_key(xref, "Height", str(img.size[1]))
                doc.xref_set_key(xref, "BitsPerComponent", "8")
                doc.xref_set_key(xref, "Length", str(len(compressed_bytes)))

                # Remove incompatible keys
                for key in ["DecodeParms", "Predictor", "SMask"]:
                    try:
                        doc.xref_set_key(xref, key, "null")
                    except Exception:
                        pass

                images_processed += 1
            else:
                images_skipped += 1

        except Exception as e:
            images_skipped += 1
            continue

    if strip_metadata:
        doc.set_metadata({})

    # Save with garbage collection and deflate
    doc.save(output_path, garbage=4, deflate=True, clean=True)
    doc.close()

    output_size = os.path.getsize(output_path)
    ratio = (1 - output_size / input_size) * 100 if input_size > 0 else 0

    stats = {
        "input_size": input_size,
        "output_size": output_size,
        "compression_ratio": ratio,
        "pages": total_pages,
        "images_processed": images_processed,
        "images_skipped": images_skipped,
    }

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Compress PDF by recompressing images and cleaning up data."
    )
    parser.add_argument("input", help="Path to input PDF file")
    parser.add_argument("output", help="Path to output compressed PDF file")
    parser.add_argument("--quality", type=int, default=70,
                        help="JPEG compression quality 1-100 (default: 70)")
    parser.add_argument("--max-width", type=int, default=1600,
                        help="Max image width in pixels (default: 1600)")
    parser.add_argument("--max-height", type=int, default=2400,
                        help="Max image height in pixels (default: 2400)")
    parser.add_argument("--no-metadata", action="store_true",
                        help="Strip all metadata from output PDF")

    args = parser.parse_args()

    if not os.path.exists(args.input):
        sys.exit(f"Error: Input file not found: {args.input}")

    stats = compress_pdf(
        args.input, args.output,
        quality=args.quality,
        max_width=args.max_width,
        max_height=args.max_height,
        strip_metadata=args.no_metadata,
    )

    print(f"\n{'=' * 50}")
    print(f"Input:  {stats['input_size'] / 1024 / 1024:.1f} MB")
    print(f"Output: {stats['output_size'] / 1024 / 1024:.1f} MB")
    print(f"Saved:  {stats['compression_ratio']:.1f}%")
    print(f"Pages:  {stats['pages']}")
    print(f"Images: {stats['images_processed']} compressed, {stats['images_skipped']} skipped")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
