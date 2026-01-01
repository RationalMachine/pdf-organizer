#!/usr/bin/env python3
"""
Script to organize books by subject using keyword-based classification
No API key required - uses pattern matching on titles, authors, and metadata
"""

import os
import shutil
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional
import re

# Keyword-based classification rules
CLASSIFICATION_RULES = {
    "Military Studies": [
        r'\bwar\b', r'\bmilitary\b', r'\barmy\b', r'\bnavy\b', r'\bair force\b',
        r'\bcombat\b', r'\bbattle\b', r'\bstrateg', r'\bweapon', r'\bsoldier',
        r'\bwarfare\b', r'\btactic', r'\bcampaign\b', r'\bsiege\b', r'\bberezina\b',
        r'\bunderground\b.*\bwar\b', r'\bukraine\b.*\bwar\b', r'\brussia\b.*\bfight',
        r'\bsomali\b.*\bclan\b', r'\badaptive enemy\b'
    ],
    "History": [
        r'\bhistory\b', r'\bhistorical\b', r'\bchronicle', r'\bempire\b',
        r'\brome\b', r'\broman\b', r'\bbyzantium\b', r'\bcrusade', r'\bmedieval\b',
        r'\bancient\b', r'\bcivilization\b', r'\bcentur', r'\bdynast', r'\bepoch\b',
        r'\bmoscow\b.*\bburn', r'\bgreenland\b.*\bexplor', r'\bindo-european',
        r'\bukrainian nationalist', r'\b1971\b', r'\bemergency\b.*\bindira\b',
        r'\bfrozen echo\b', r'\bprovince.*roman empire\b'
    ],
    "Political Science": [
        r'\bpolitic', r'\bgovernment\b', r'\bdemocrac', r'\btotalitarian',
        r'\bauthoritarian\b', r'\bstate\b', r'\bpower\b', r'\belection',
        r'\bpolicy\b', r'\bideolog', r'\bliberal\b', r'\bconservative\b',
        r'\bmuslim brother', r'\bislam\b.*\bpolitic', r'\bcaste\b.*\bpolitic',
        r'\bnehruism\b', r'\bdemonic\b.*\bmob\b', r'\btocqueville\b'
    ],
    "Biography": [
        r'\bmao\b', r'\bpol pot\b', r'\bgandhi\b', r'\blife and death\b',
        r'\bnothing to envy\b', r'\bbiograph', r'\bmemoir\b', r'\blife of\b'
    ],
    "Economics": [
        r'\beconomic', r'\bwealth\b', r'\btrade\b', r'\bmarket\b', r'\bbanker',
        r'\beurope.*rich.*asia\b', r'\bentrepreneurial state\b', r'\bfordism\b',
        r'\balchemist.*central banker', r'\bdelusion.*crowd', r'\bexam\b'
    ],
    "Philosophy": [
        r'\bphilosoph', r'\bethic', r'\bmetaphysic', r'\bepistemolog',
        r'\bconflict.*vision', r'\bworldview\b', r'\bbottom.*underclass\b'
    ],
    "Religion & Theology": [
        r'\breligion', r'\btheolog', r'\bchurch\b', r'\bbuddhism\b', r'\bbuddha\b',
        r'\bhell\b', r'\bsecularism\b', r'\bislam\b', r'\bmuslim\b',
        r'\bshamanism\b', r'\bburke\b.*\brevolution\b.*\bfrance\b'
    ],
    "Sociology & Anthropology": [
        r'\bsociolog', r'\banthropolog', r'\bsociet', r'\bcultur',
        r'\bcommunity\b', r'\btribal\b', r'\bpsychology.*totalitarian\b'
    ],
    "Psychology": [
        r'\bpsycholog', r'\bmind\b', r'\bbehavior', r'\bcognitive\b',
        r'\bmental\b', r'\bpsyche\b'
    ],
    "Geography & Exploration": [
        r'\bgeograph', r'\bexploration\b', r'\btravel\b', r'\bjourney\b',
        r'\bcontinent\b', r'\blocale\b', r'\bregion'
    ],
    "Literature & Fiction": [
        r'\bnovel\b', r'\bfiction\b', r'\bstory\b', r'\bstories\b',
        r'\bnarrative\b', r'\btale\b', r'\bappel\b'
    ],
    "Education": [
        r'\beducat', r'\bteaching\b', r'\blearning\b', r'\bpedagog',
        r'\breading nonfiction\b', r'\btextbook\b', r'\bcurriculum\b'
    ],
    "International Relations": [
        r'\btaliban\b', r'\bnorth korea\b', r'\bforeign\b', r'\bdiplomat',
        r'\binternational\b', r'\bjakarta method\b', r'\bdestiny disrupted\b'
    ]
}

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
            for name in zip_ref.namelist():
                if name.endswith('.opf'):
                    with zip_ref.open(name) as opf_file:
                        tree = ET.parse(opf_file)
                        root = tree.getroot()

                        ns = {
                            'dc': 'http://purl.org/dc/elements/1.1/',
                            'opf': 'http://www.idpf.org/2007/opf'
                        }

                        title_elem = root.find('.//dc:title', ns)
                        if title_elem is not None:
                            metadata['title'] = title_elem.text or ''

                        author_elem = root.find('.//dc:creator', ns)
                        if author_elem is not None:
                            metadata['author'] = author_elem.text or ''

                        subject_elem = root.find('.//dc:subject', ns)
                        if subject_elem is not None:
                            metadata['subject'] = subject_elem.text or ''

                        desc_elem = root.find('.//dc:description', ns)
                        if desc_elem is not None:
                            metadata['description'] = desc_elem.text or ''

                        break
    except Exception as e:
        print(f"  Warning: Could not extract metadata from {os.path.basename(epub_path)}: {e}")

    return metadata

def extract_pdf_metadata(pdf_path: str) -> Dict[str, str]:
    """Extract metadata from PDF filename"""
    filename = os.path.basename(pdf_path)
    name_without_ext = os.path.splitext(filename)[0]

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

def classify_book_by_keywords(metadata: Dict[str, str]) -> str:
    """Classify book using keyword matching"""

    # Combine all text for searching
    search_text = ' '.join([
        metadata.get('title', ''),
        metadata.get('author', ''),
        metadata.get('subject', ''),
        metadata.get('description', '')[:500]
    ]).lower()

    if not search_text.strip():
        return "Other"

    # Track scores for each subject
    scores = {}

    for subject, keywords in CLASSIFICATION_RULES.items():
        score = 0
        for pattern in keywords:
            if re.search(pattern, search_text, re.IGNORECASE):
                score += 1
        if score > 0:
            scores[subject] = score

    # Return subject with highest score
    if scores:
        best_subject = max(scores.items(), key=lambda x: x[1])
        return best_subject[0]

    return "Other"

def organize_books(directory: str, dry_run: bool = False):
    """Main function to organize books in a directory"""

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
        subject = classify_book_by_keywords(metadata)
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

    parser = argparse.ArgumentParser(description='Organize books by subject using keyword classification (offline)')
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
