#!/usr/bin/env python3
"""
PDF Metadata Cleaner V2
=======================
Improved version that handles large files and avoids temp directory issues.
"""

import os
import sys
import re
import tempfile
from pathlib import Path
from pypdf import PdfReader, PdfWriter
import argparse

# Set custom temp directory with more space
CUSTOM_TEMP_DIR = os.path.expanduser("~/Documents/Scripts/PDF Organizer/temp_pdf_processing")
os.makedirs(CUSTOM_TEMP_DIR, exist_ok=True)
tempfile.tempdir = CUSTOM_TEMP_DIR

def extract_metadata_from_filename(filename):
    """Extract title and author from filename."""
    name = filename.replace('.pdf', '')

    # Remove common prefixes
    name = re.sub(r'^\[.*?\]\s*', '', name)

    # Remove source suffixes
    name = re.sub(r'\s*--\s*\w+\'s Archive.*', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*-\s*libgen\.li.*', '', name, flags=re.IGNORECASE)

    # Remove hash patterns
    name = re.sub(r'\s*--\s*[0-9a-f]{32}\s*--.*', '', name)
    name = re.sub(r'\s*--\s*\d{10,}.*', '', name)
    name = re.sub(r'\s*--\s*\d{4}\s*--.*', '', name)

    title = None
    author = None

    if '--' in name:
        parts = [p.strip() for p in name.split('--')]
        if len(parts) >= 2:
            title = parts[0]
            author = parts[1]
    elif ' - ' in name and not title:
        parts = [p.strip() for p in name.split(' - ', 1)]
        if len(parts) == 2:
            if len(parts[0]) > 15 or not parts[0].isupper():
                title = parts[0]
                author = parts[1]
            else:
                author = parts[0]
                title = parts[1]

    if not title:
        title = name

    if title:
        title = title.strip()
        title = re.sub(r'[_\s]+$', '', title)
        title = re.sub(r'\s*-\s*Unknown\s*$', '', title, flags=re.IGNORECASE)

    if author:
        author = author.strip()
        if author.lower() == 'unknown':
            author = None
        else:
            author = re.sub(r'\s*\([^)]*\)\s*', '', author)
            author = author.strip()
            if not author:
                author = None

    return title, author

def clean_pdf_metadata(pdf_path, output_path=None):
    """Clean PDF metadata with improved error handling."""
    if output_path is None:
        output_path = pdf_path

    filename = os.path.basename(pdf_path)
    title, author = extract_metadata_from_filename(filename)

    temp_path = None
    try:
        # Read the PDF with strict mode off for corrupted PDFs
        reader = PdfReader(pdf_path, strict=False)
        writer = PdfWriter()

        # Copy all pages
        for page in reader.pages:
            writer.add_page(page)

        # Set clean metadata
        metadata = {}
        if title:
            metadata['/Title'] = title
        if author:
            metadata['/Author'] = author

        writer.add_metadata(metadata)

        # Write to temporary file in our custom temp directory
        temp_path = output_path + '.tmp'
        with open(temp_path, 'wb') as output_file:
            writer.write(output_file)

        # Replace original
        os.replace(temp_path, output_path)
        temp_path = None  # Successfully moved

        return True, title, author

    except Exception as e:
        error_msg = str(e)
        # Clean up temp file if it exists
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except:
                pass
        return False, error_msg, None

def process_directory(directory, max_file_size_mb=50):
    """Process PDFs in batches by size."""
    pdf_dir = Path(directory)

    if not pdf_dir.exists():
        print(f"Error: Directory not found: {directory}")
        return

    # Get all PDFs with sizes
    all_pdfs = []
    for pdf_file in pdf_dir.glob('*.pdf'):
        size_mb = pdf_file.stat().st_size / (1024 * 1024)
        all_pdfs.append((pdf_file, size_mb))

    if not all_pdfs:
        print(f"No PDF files found in {directory}")
        return

    # Sort by size (smaller first)
    all_pdfs.sort(key=lambda x: x[1])

    # Separate into small and large files
    small_files = [(f, s) for f, s in all_pdfs if s <= max_file_size_mb]
    large_files = [(f, s) for f, s in all_pdfs if s > max_file_size_mb]

    print(f"Found {len(all_pdfs)} PDF files:")
    print(f"  Small files (<= {max_file_size_mb}MB): {len(small_files)}")
    print(f"  Large files (> {max_file_size_mb}MB): {len(large_files)}")
    print(f"{'='*70}")

    success_count = 0
    error_count = 0
    skipped_count = 0

    # Process small files first
    if small_files:
        print(f"\n=== PROCESSING SMALL FILES ===\n")
        for pdf_file, size_mb in small_files:
            filename = pdf_file.name
            print(f"Processing: {filename} ({size_mb:.1f} MB)")

            success, result1, result2 = clean_pdf_metadata(str(pdf_file))

            if success:
                title = result1
                author = result2
                success_count += 1
                print(f"  Title:  {title}")
                if author:
                    print(f"  Author: {author}")
                print(f"  Status: ✓ Cleaned")
            else:
                error = result1
                error_count += 1
                print(f"  Status: ✗ ERROR - {error[:100]}")

            # Clean temp directory after each file
            cleanup_temp_dir()

    # Process large files one at a time with more aggressive cleanup
    if large_files:
        print(f"\n=== PROCESSING LARGE FILES ===\n")
        print(f"Note: Large files are processed separately to avoid disk space issues")
        for pdf_file, size_mb in large_files:
            filename = pdf_file.name
            print(f"\nProcessing: {filename} ({size_mb:.1f} MB)")
            print(f"  This may take longer...")

            # Extra cleanup before large files
            cleanup_temp_dir(aggressive=True)

            success, result1, result2 = clean_pdf_metadata(str(pdf_file))

            if success:
                title = result1
                author = result2
                success_count += 1
                print(f"  Title:  {title}")
                if author:
                    print(f"  Author: {author}")
                print(f"  Status: ✓ Cleaned")
            else:
                error = result1
                # For very large files, we might want to skip instead of error
                if 'timeout' in error.lower() or 'space' in error.lower():
                    skipped_count += 1
                    print(f"  Status: ⊘ SKIPPED - File too large or corrupted")
                else:
                    error_count += 1
                    print(f"  Status: ✗ ERROR - {error[:100]}")

            # Aggressive cleanup after large files
            cleanup_temp_dir(aggressive=True)

    print(f"\n{'='*70}")
    print(f"Summary:")
    print(f"  Successfully cleaned: {success_count} files")
    print(f"  Errors: {error_count} files")
    if skipped_count > 0:
        print(f"  Skipped (too large/corrupted): {skipped_count} files")
    print(f"{'='*70}")

def cleanup_temp_dir(aggressive=False):
    """Clean up temporary files."""
    try:
        for item in Path(CUSTOM_TEMP_DIR).glob('*'):
            try:
                if item.is_file():
                    item.unlink()
                elif aggressive and item.is_dir():
                    import shutil
                    shutil.rmtree(item)
            except:
                pass
    except:
        pass

def main():
    parser = argparse.ArgumentParser(description='Clean PDF metadata (v2)')
    parser.add_argument('directory', help='Directory containing PDFs')
    parser.add_argument('--max-size', type=int, default=50,
                        help='Max size (MB) for normal processing (default: 50)')

    args = parser.parse_args()

    # Ensure temp directory exists
    os.makedirs(CUSTOM_TEMP_DIR, exist_ok=True)

    try:
        process_directory(args.directory, args.max_size)
    finally:
        # Final cleanup
        cleanup_temp_dir(aggressive=True)

if __name__ == "__main__":
    main()
