#!/usr/bin/env python3
"""
PDF Metadata Cleaner
====================
Cleans and standardizes metadata for PDF files by:
1. Extracting clean title and author from filename
2. Removing unwanted metadata (creator, producer, etc.)
3. Setting proper title and author metadata
4. Preserving the PDF content while updating only metadata

Usage:
    python3 clean_pdf_metadata.py /path/to/pdf/directory
"""

import os
import sys
import re
from pathlib import Path
from pypdf import PdfReader, PdfWriter
import argparse


def extract_metadata_from_filename(filename):
    """
    Extract title and author from filename.
    Handles various patterns like:
    - "Title - Author.pdf"
    - "Author - Title.pdf"
    - "[Source] Title -- Author.pdf"
    - "Title (Author, Year).pdf"
    """
    # Remove file extension
    name = filename.replace('.pdf', '')

    # Remove common prefixes like [Fortress 32], [Lecture notes], etc.
    name = re.sub(r'^\[.*?\]\s*', '', name)

    # Remove source suffixes like "- libgen.li", "-- Anna's Archive"
    name = re.sub(r'\s*--\s*\w+\'s Archive.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*-\s*libgen\.li.*$', '', name, flags=re.IGNORECASE)

    # Remove hash patterns and metadata IDs
    name = re.sub(r'\s*--\s*[0-9a-f]{32}\s*--.*$', '', name)
    name = re.sub(r'\s*--\s*\d{10,}.*$', '', name)

    # Remove publisher and year patterns at the end
    name = re.sub(r'\s*--\s*\d{4}\s*--.*$', '', name)

    title = None
    author = None

    # Pattern 1: "Title -- Author -- Year -- Publisher" or similar
    if '--' in name:
        parts = [p.strip() for p in name.split('--')]
        if len(parts) >= 2:
            title = parts[0]
            author = parts[1]

    # Pattern 2: "Title - Author" with single dash
    elif ' - ' in name and not title:
        parts = [p.strip() for p in name.split(' - ', 1)]
        if len(parts) == 2:
            # Check if first part looks more like a title (longer, not all caps)
            if len(parts[0]) > 15 or not parts[0].isupper():
                title = parts[0]
                author = parts[1]
            else:
                # Might be "Author - Title" format
                author = parts[0]
                title = parts[1]

    # Pattern 3: Just use the filename as title if no clear pattern
    if not title:
        title = name

    # Clean up title and author
    if title:
        title = title.strip()
        # Remove trailing underscores, dots, etc.
        title = re.sub(r'[_\s]+$', '', title)
        # Remove "Unknown" author indicators from title
        title = re.sub(r'\s*-\s*Unknown\s*$', '', title, flags=re.IGNORECASE)

    if author:
        author = author.strip()
        # Remove "Unknown" authors
        if author.lower() == 'unknown':
            author = None
        else:
            # Remove parenthetical info like "(translator)"
            author = re.sub(r'\s*\([^)]*\)\s*', '', author)
            author = author.strip()
            if not author:  # If author becomes empty after cleaning
                author = None

    return title, author


def clean_pdf_metadata(pdf_path, output_path=None):
    """
    Clean PDF metadata and write to output file.
    If output_path is None, overwrites the original file.
    """
    if output_path is None:
        output_path = pdf_path

    filename = os.path.basename(pdf_path)
    title, author = extract_metadata_from_filename(filename)

    try:
        # Read the PDF
        reader = PdfReader(pdf_path)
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

        # Remove unwanted metadata by only setting what we want
        writer.add_metadata(metadata)

        # Write to temporary file first (to avoid corruption if something goes wrong)
        temp_path = output_path + '.tmp'
        with open(temp_path, 'wb') as output_file:
            writer.write(output_file)

        # Replace original with cleaned version
        os.replace(temp_path, output_path)

        return True, title, author

    except Exception as e:
        # Clean up temp file if it exists
        temp_path = output_path + '.tmp'
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False, str(e), None


def process_directory(directory):
    """Process all PDFs in a directory."""
    pdf_dir = Path(directory)

    if not pdf_dir.exists():
        print(f"Error: Directory not found: {directory}")
        return

    pdf_files = list(pdf_dir.glob('*.pdf'))

    if not pdf_files:
        print(f"No PDF files found in {directory}")
        return

    print(f"Found {len(pdf_files)} PDF files in {directory}")
    print(f"{'='*70}")

    success_count = 0
    error_count = 0

    for pdf_file in pdf_files:
        filename = pdf_file.name
        print(f"\nProcessing: {filename}")

        success, result1, result2 = clean_pdf_metadata(str(pdf_file))

        if success:
            title = result1
            author = result2
            success_count += 1
            print(f"  Title:  {title}")
            if author:
                print(f"  Author: {author}")
            print(f"  Status: Cleaned")
        else:
            error = result1
            error_count += 1
            print(f"  Status: ERROR - {error}")

    print(f"\n{'='*70}")
    print(f"Summary:")
    print(f"  Successfully cleaned: {success_count} files")
    print(f"  Errors: {error_count} files")
    print(f"{'='*70}")


def main():
    parser = argparse.ArgumentParser(
        description='Clean and standardize PDF metadata'
    )
    parser.add_argument(
        'directory',
        help='Directory containing PDF files to clean'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without modifying files'
    )

    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN MODE - No files will be modified")
        print()
        pdf_dir = Path(args.directory)
        pdf_files = list(pdf_dir.glob('*.pdf'))
        for pdf_file in pdf_files:
            title, author = extract_metadata_from_filename(pdf_file.name)
            print(f"File: {pdf_file.name}")
            print(f"  → Title:  {title}")
            if author:
                print(f"  → Author: {author}")
            print()
    else:
        process_directory(args.directory)


if __name__ == "__main__":
    main()
