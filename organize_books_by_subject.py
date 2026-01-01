#!/usr/bin/env python3
"""
Script to organize books by subject using AI classification
Extracts metadata from epub/PDF files and uses Claude AI to classify subjects
"""

import os
import sys
import shutil
import json
from pathlib import Path
import anthropic
from typing import Dict, List, Optional
import zipfile
import xml.etree.ElementTree as ET

# Configuration
API_KEY = os.environ.get("ANTHROPIC_API_KEY")

# Common subject categories
SUBJECTS = [
    "Military Studies",
    "History",
    "Political Science",
    "Economics",
    "Philosophy",
    "Religion & Theology",
    "Biography",
    "Science & Technology",
    "Sociology & Anthropology",
    "Literature & Fiction",
    "Psychology",
    "Geography & Exploration",
    "Art & Architecture",
    "Education",
    "Reference",
    "Other"
]

def extract_epub_metadata(epub_path: str) -> Dict[str, str]:
    """Extract metadata from EPUB file"""
    metadata = {
        'title': '',
        'author': '',
        'subject': '',
        'description': ''
    }

    try:
        with zipfile.ZipFile(epub_path, 'r') as zip_ref:
            # Try to find and read content.opf or metadata.opf
            for name in zip_ref.namelist():
                if name.endswith('.opf'):
                    with zip_ref.open(name) as opf_file:
                        tree = ET.parse(opf_file)
                        root = tree.getroot()

                        # Define namespaces
                        ns = {
                            'dc': 'http://purl.org/dc/elements/1.1/',
                            'opf': 'http://www.idpf.org/2007/opf'
                        }

                        # Extract title
                        title_elem = root.find('.//dc:title', ns)
                        if title_elem is not None:
                            metadata['title'] = title_elem.text or ''

                        # Extract author
                        author_elem = root.find('.//dc:creator', ns)
                        if author_elem is not None:
                            metadata['author'] = author_elem.text or ''

                        # Extract subject
                        subject_elem = root.find('.//dc:subject', ns)
                        if subject_elem is not None:
                            metadata['subject'] = subject_elem.text or ''

                        # Extract description
                        desc_elem = root.find('.//dc:description', ns)
                        if desc_elem is not None:
                            metadata['description'] = desc_elem.text or ''

                        break
    except Exception as e:
        print(f"  Warning: Could not extract metadata from {os.path.basename(epub_path)}: {e}")

    return metadata

def extract_pdf_metadata(pdf_path: str) -> Dict[str, str]:
    """Extract metadata from PDF filename (basic extraction)"""
    # For PDFs, we'll primarily rely on the filename
    # More advanced PDF metadata extraction would require PyPDF2 or similar
    filename = os.path.basename(pdf_path)
    name_without_ext = os.path.splitext(filename)[0]

    # Try to parse author and title from filename
    # Common pattern: "Title - Author.pdf"
    if ' - ' in name_without_ext:
        parts = name_without_ext.split(' - ', 1)
        title = parts[0].strip()
        author = parts[1].strip()
    else:
        title = name_without_ext
        author = ''

    return {
        'title': title,
        'author': author,
        'subject': '',
        'description': ''
    }

def classify_book_subject(metadata: Dict[str, str], client: anthropic.Anthropic) -> str:
    """Use Claude AI to classify the book's subject"""

    # Build prompt with available metadata
    prompt_parts = []
    if metadata.get('title'):
        prompt_parts.append(f"Title: {metadata['title']}")
    if metadata.get('author'):
        prompt_parts.append(f"Author: {metadata['author']}")
    if metadata.get('subject'):
        prompt_parts.append(f"Subject tags: {metadata['subject']}")
    if metadata.get('description'):
        prompt_parts.append(f"Description: {metadata['description'][:500]}")  # Limit description length

    if not prompt_parts:
        return "Other"

    metadata_text = "\n".join(prompt_parts)

    subjects_list = "\n".join([f"- {s}" for s in SUBJECTS])

    try:
        message = client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=50,
            messages=[
                {
                    "role": "user",
                    "content": f"""Based on the following book metadata, classify it into ONE of these subject categories:

{subjects_list}

Book metadata:
{metadata_text}

Respond with ONLY the subject category name, nothing else."""
                }
            ],
        )

        response = message.content[0].text.strip()

        # Validate response is in our list of subjects
        if response in SUBJECTS:
            return response
        else:
            # Try to find a close match
            for subject in SUBJECTS:
                if subject.lower() in response.lower():
                    return subject
            return "Other"

    except Exception as e:
        print(f"  Error classifying book: {e}")
        return "Other"

def organize_books(directory: str, dry_run: bool = False):
    """Main function to organize books in a directory"""

    if not API_KEY:
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        print("Please set it with: export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=API_KEY)

    # Get all epub and PDF files
    epub_files = list(Path(directory).glob("*.epub"))
    pdf_files = list(Path(directory).glob("*.pdf"))
    all_files = epub_files + pdf_files

    if not all_files:
        print(f"No epub or PDF files found in {directory}")
        return

    print(f"Found {len(all_files)} books to organize ({len(epub_files)} epub, {len(pdf_files)} PDF)")
    print(f"Mode: {'DRY RUN (no files will be moved)' if dry_run else 'LIVE (files will be moved)'}")
    print()

    # Track statistics
    stats = {}

    for i, file_path in enumerate(all_files, 1):
        filename = file_path.name
        print(f"[{i}/{len(all_files)}] Processing: {filename}")

        # Extract metadata
        if file_path.suffix.lower() == '.epub':
            metadata = extract_epub_metadata(str(file_path))
        else:
            metadata = extract_pdf_metadata(str(file_path))

        print(f"  Title: {metadata.get('title', 'N/A')}")
        print(f"  Author: {metadata.get('author', 'N/A')}")

        # Classify subject
        subject = classify_book_subject(metadata, client)
        print(f"  Subject: {subject}")

        # Track stats
        stats[subject] = stats.get(subject, 0) + 1

        # Create subject folder and move file
        subject_folder = Path(directory) / subject
        if not dry_run:
            subject_folder.mkdir(exist_ok=True)
            destination = subject_folder / filename
            shutil.move(str(file_path), str(destination))
            print(f"  ✓ Moved to: {subject}/{filename}")
        else:
            print(f"  Would move to: {subject}/{filename}")

        print()

    # Print summary
    print("=" * 60)
    print("ORGANIZATION COMPLETE")
    print("=" * 60)
    print("\nBooks by subject:")
    for subject in sorted(stats.keys()):
        print(f"  {subject}: {stats[subject]} books")
    print(f"\nTotal: {len(all_files)} books")

    if dry_run:
        print("\nThis was a DRY RUN. Run with --live to actually move files.")

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Organize books by subject using AI classification')
    parser.add_argument('directory', nargs='?', default='.', help='Directory containing books (default: current directory)')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without moving files')
    parser.add_argument('--live', action='store_true', help='Actually move the files')

    args = parser.parse_args()

    # Default to dry run if neither flag is specified
    if not args.live:
        dry_run = True
    else:
        dry_run = args.dry_run

    organize_books(args.directory, dry_run=dry_run)

if __name__ == "__main__":
    main()
