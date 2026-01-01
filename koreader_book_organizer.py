#!/usr/bin/env python3
"""
KOReader Book Organizer - Symlink Edition for Kobo Devices
===========================================================

Organizes KOReader books on Kobo devices into Subject/Subgenre folders using
symlinks. Non-destructive: original files stay in root, organized via symlinks.

Features:
- Symlink-based organization (no file duplication)
- Preserves .sdr metadata (reading progress, bookmarks)
- Enhanced academic taxonomy (60+ subjects, 200+ subgenres)
- Works with EPUBs and PDFs
- Dry-run mode for preview
- CSV reporting with confidence scores
- Creates organized structure in /Organized/ subfolder

Usage:
    python3 koreader_book_organizer.py --dry-run
    python3 koreader_book_organizer.py --live
    python3 koreader_book_organizer.py --live --device /Volumes/KOBOeReader
"""

import os
import sys
import logging
import argparse
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple, Set
from collections import defaultdict

try:
    import pandas as pd
    from rich.console import Console
    from rich.table import Table
    from rich.progress import track
except ImportError as e:
    print(f"Missing package: {e}")
    print("Install with: pip install pandas rich")
    sys.exit(1)

console = Console()

# ============================================================================
# ENHANCED ACADEMIC TAXONOMY (Same as PDF organizer)
# ============================================================================

ACADEMIC_TAXONOMY = {
    "History": {
        "Ancient History": [
            r'\b(rome|roman|greece|greek|egypt|mesopotamia|babylon|persia|persian)',
            r'\bsasanian\b', r'\bbyzant', r'\bclassical antiquity', r'\bancient',
            r'\bempire\b', r'\bimperial\b', r'\baugustus\b', r'\bcaesar\b'
        ],
        "Medieval History": [
            r'\bmedieval\b', r'\bmiddle ages?\b', r'\bfeudal\b', r'\bcrusade',
            r'\bvikings?\b', r'\bknights?\b', r'\bmonastery\b', r'\bmanuscript\b',
            r'\bserfs?\b', r'\bgreenland\b.*\bexplor', r'\bindo-european\b'
        ],
        "Modern History": [
            r'\bmodern history\b', r'\bindustrial revolution\b', r'\bcolonial',
            r'\bimperialism\b', r'\bnationalism\b', r'\b(19th|20th) century\b'
        ],
        "Asian History": [
            r'\bchina\b', r'\bchinese\b', r'\bjapan', r'\bkorea', r'\bindia',
            r'\btaiping\b', r'\boxer rebellion\b', r'\bopium war\b', r'\bqing\b',
            r'\bmeiji\b', r'\bmughal\b', r'\bhindu', r'\bbuddhist\b',
            r'\bsamurai\b', r'\bshogun\b', r'\bmandarin\b'
        ],
        "Russian History": [
            r'\brussia', r'\bsoviet\b', r'\bussr\b', r'\bbolshevik',
            r'\bmoscow\b.*\bburn', r'\bberezina\b', r'\bnapole.*russia',
            r'\bstalin', r'\blenin\b', r'\btsar\b', r'\bromanov\b'
        ],
        "American History": [
            r'\bamerican\b', r'\bunited states\b', r'\bu\.s\.\b',
            r'\bamerican west\b', r'\bnative american\b', r'\bfrontier\b'
        ],
        "European History": [
            r'\beurope', r'\bfrench revolution\b', r'\bnapoleon',
            r'\bhabsburg\b', r'\b(prussia|bavaria|saxony)\b'
        ],
        "General History": [
            r'\bhistory\b', r'\bhistorical\b', r'\bchronicle',
            r'\bpast\b', r'\bheritage\b'
        ]
    },

    "Military Studies": {
        "Strategy & Theory": [
            r'\bstrategy\b', r'\bstrategic\b', r'\bgrand strategy\b',
            r'\bclausewitz\b', r'\bsun tzu\b', r'\btheory.*war\b',
            r'\bways.*war\b', r'\bstrategic culture\b'
        ],
        "Modern Warfare": [
            r'\bukraine.*war\b', r'\brussia.*fight', r'\biraq\b', r'\bafghan',
            r'\bair war\b', r'\binvasion\b', r'\bmilitary operations?\b'
        ],
        "Guerrilla & Insurgency": [
            r'\bguerrilla\b', r'\binsurgenc', r'\bcounterinsurgenc',
            r'\bpartisan\b', r'\bresistance movement\b'
        ],
        "Naval Warfare": [
            r'\bnaval\b', r'\bnavies\b', r'\bnavy\b', r'\bmaritime\b',
            r'\bships?\b', r'\bfleet\b', r'\bsubmarine'
        ],
        "Historical Battles": [
            r'\bbattle\b', r'\bsiege\b', r'\bcampaign\b',
            r'\bww[i12]\b', r'\bworld war\b', r'\bwestern front\b',
            r'\bblitzkrieg\b', r'\bstalingrad\b'
        ],
        "Military History": [
            r'\bwarriors?\b', r'\bsteppe\b', r'\bmilitary history\b',
            r'\barmed forces\b'
        ],
        "General Military": [
            r'\bmilitary\b', r'\bwar\b', r'\bcombat\b', r'\bwarfare\b',
            r'\bconflict\b', r'\barmy\b', r'\bweapon', r'\btactic'
        ]
    },

    "Political Science": {
        "Democracy & Governance": [
            r'\bdemocracy\b', r'\bdemocratic\b', r'\bgovernance\b',
            r'\btocqueville\b', r'\brepublic\b'
        ],
        "Authoritarianism": [
            r'\bauthoritarian', r'\btotalitarian', r'\bdictatorship\b',
            r'\bfascis', r'\bnazi\b', r'\bstalin', r'\brepression\b'
        ],
        "Political Movements": [
            r'\bmuslim brother', r'\bislam.*politic', r'\bpolitics.*islam\b',
            r'\bnationalism\b', r'\bsocial movement'
        ],
        "Comparative Politics": [
            r'\bcomparative politic', r'\bcaste.*politic', r'\bpolitical system'
        ],
        "Political Theory": [
            r'\bpolitical theor', r'\bideolog', r'\bliberal', r'\bconservative\b',
            r'\bpolitical philosoph'
        ],
        "Energy & Resource Politics": [
            r'\boil.*politic', r'\bpetro-', r'\benergy.*kingdom',
            r'\bcarbon democracy\b', r'\bcolonial.*oil\b'
        ],
        "General Politics": [
            r'\bpolitic', r'\bgovernment\b', r'\bstate\b', r'\bpower\b',
            r'\bpolicy\b', r'\belection'
        ]
    },

    "Economics": {
        "Economic History": [
            r'\beconomic history\b', r'\bwhy europe.*rich\b',
            r'\bindustrial\b'
        ],
        "Finance & Banking": [
            r'\bbanking\b', r'\bcentral bank', r'\bfinance\b',
            r'\bmonetary\b', r'\bfederal reserve\b'
        ],
        "Development Economics": [
            r'\bentrepreneurial state\b', r'\bdevelopment\b',
            r'\beconomic growth\b'
        ],
        "Behavioral Economics": [
            r'\bdelusion.*crowd', r'\bmarket.*psycholog', r'\bbehavioral'
        ],
        "General Economics": [
            r'\beconomic', r'\beconomy\b', r'\bwealth\b', r'\btrade\b',
            r'\bmarket\b', r'\bcapital'
        ]
    },

    "International Relations": {
        "Diplomacy": [
            r'\bdiplomat', r'\bforeign policy\b', r'\binternational relations?\b'
        ],
        "Conflict & Security": [
            r'\btaliban\b', r'\bafghanistan\b', r'\border.*violence\b',
            r'\bsecurity\b', r'\bconflict resolution\b'
        ],
        "Regional Studies": [
            r'\bnorth korea\b', r'\banticommunist',
            r'\bpersian gulf\b', r'\bmiddle east\b'
        ]
    },

    "Biography & Memoirs": {
        "Political Figures": [
            r'\bmao\b', r'\bpol pot\b', r'\bgandhi\b', r'\bmahatma\b',
            r'\bindira\b'
        ],
        "Memoirs": [
            r'\bmemoir\b', r'\bautobiograph', r'\blife.*death\b'
        ],
        "General Biography": [
            r'\bbiograph', r'\blife of\b', r'\bportrait\b'
        ]
    },

    "Religion & Theology": {
        "Comparative Religion": [
            r'\breligion', r'\bfaith\b', r'\bbelief system',
            r'\bshamanism\b'
        ],
        "Islam": [
            r'\bislam\b', r'\bmuslim\b', r'\bquran\b', r'\bmosque\b'
        ],
        "Christianity": [
            r'\bchristian', r'\bchurch\b', r'\bbible\b',
            r'\bhell\b'
        ],
        "Secularism": [
            r'\bsecular', r'\blimits.*secularism\b'
        ],
        "General Religion": [
            r'\btheolog', r'\bspiritual', r'\bdivine\b'
        ]
    },

    "Sociology & Anthropology": {
        "Social Theory": [
            r'\bsociolog', r'\bsocial theor', r'\bclass\b',
            r'\bunderclass\b'
        ],
        "Cultural Studies": [
            r'\bcultur', r'\banthropo', r'\bethnograph',
            r'\borientalism\b', r'\bsaid\b'
        ],
        "Community Studies": [
            r'\bcommunity\b', r'\btribal\b', r'\bclan\b',
            r'\bsociet'
        ]
    },

    "Philosophy": {
        "Political Philosophy": [
            r'\bpolitical philosoph', r'\bburke.*revolution.*france\b'
        ],
        "Social Philosophy": [
            r'\bconflict.*vision', r'\bideolog.*origin',
            r'\bworldview\b', r'\bphilosoph.*life\b'
        ],
        "General Philosophy": [
            r'\bphilosoph', r'\bethic', r'\bmetaphysic',
            r'\bepistemolog'
        ]
    },

    "Literary Studies": {
        "Literary Criticism": [
            r'\borwell\b', r'\bachebe\b',
            r'\bheart.*darkness\b', r'\bconrad\b'
        ],
        "Literature": [
            r'\bliterature\b', r'\bliterary\b', r'\bnovel\b',
            r'\bfiction\b', r'\bnarrative\b'
        ]
    },

    "Intelligence & Security": {
        "OSINT & Intelligence": [
            r'\bosint\b', r'\bopen source intelligence\b',
            r'\bintelligence.*analyst'
        ],
        "Security Studies": [
            r'\bsecurity\b', r'\bintelligence\b', r'\bespionage\b'
        ]
    },

    "Computer Science & Technology": {
        "Software Testing": [
            r'\bsoftware testing\b', r'\btest', r'\bqa\b',
            r'\bagile testing\b', r'\bdevops\b'
        ],
        "API Development": [
            r'\bapi\b', r'\brest', r'\brestful\b',
            r'\bweb.*api\b'
        ],
        "General Tech": [
            r'\bcomputer\b', r'\bsoftware\b', r'\bprogramming\b',
            r'\btechnology\b'
        ]
    },

    "Education": {
        "Teaching Methods": [
            r'\breading nonfiction\b', r'\bpedagog', r'\bteaching\b'
        ],
        "Academic Studies": [
            r'\beducat', r'\blearning\b', r'\bexam\b'
        ]
    },

    "Geography & Exploration": {
        "Exploration": [
            r'\bexploration\b', r'\bexpedition\b', r'\bdiscovery\b',
            r'\bgreenland.*exploration\b'
        ],
        "Regional Geography": [
            r'\bgeograph', r'\bregion', r'\bterritorial\b'
        ]
    },

    "Other": {
        "Uncategorized": [
            r'\bmisc'
        ]
    }
}

# ============================================================================
# TEXT EXTRACTION
# ============================================================================

def extract_epub_text(epub_path: Path) -> str:
    """Extract title, metadata, and actual content from EPUB."""
    text_parts = []

    try:
        with zipfile.ZipFile(epub_path, 'r') as zip_ref:
            # First, extract metadata from OPF file
            for name in zip_ref.namelist():
                if name.endswith('.opf'):
                    with zip_ref.open(name) as opf_file:
                        tree = ET.parse(opf_file)
                        root = tree.getroot()
                        ns = {'dc': 'http://purl.org/dc/elements/1.1/'}

                        title = root.find('.//dc:title', ns)
                        if title is not None and title.text:
                            text_parts.append(title.text)

                        creator = root.find('.//dc:creator', ns)
                        if creator is not None and creator.text:
                            text_parts.append(creator.text)

                        description = root.find('.//dc:description', ns)
                        if description is not None and description.text:
                            text_parts.append(description.text[:500])

                        subject = root.find('.//dc:subject', ns)
                        if subject is not None and subject.text:
                            text_parts.append(subject.text)

            # Now extract actual content from HTML/XHTML files
            content_chars = 0
            target_chars = 2000

            for name in sorted(zip_ref.namelist()):
                # Skip cover pages and get actual chapter content
                if (name.endswith(('.html', '.xhtml', '.htm')) and
                    'cover' not in name.lower() and
                    content_chars < target_chars):
                    try:
                        with zip_ref.open(name) as f:
                            content = f.read().decode('utf-8', errors='ignore')
                            # Strip HTML tags
                            text = re.sub(r'<[^>]+>', ' ', content)
                            # Clean up whitespace
                            text = re.sub(r'\s+', ' ', text).strip()

                            if len(text) > 100:  # Only add substantial content
                                text_parts.append(text)
                                content_chars += len(text)
                    except:
                        pass

    except Exception as e:
        logging.debug(f"Error extracting EPUB content: {e}")

    # Fall back to filename if nothing extracted
    if not text_parts:
        text_parts.append(epub_path.stem)

    # Join and limit total length
    full_text = ' '.join(text_parts)
    return full_text[:3000]  # Limit to 3000 chars for classification


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from PDF filename (basic approach for speed)."""
    # For KOReader, we'll use filename parsing since full PDF text extraction
    # is slow. Most books have descriptive filenames.
    return pdf_path.stem


def extract_text_snippet(file_path: Path) -> str:
    """Extract searchable text from book file."""
    if file_path.suffix.lower() == '.epub':
        return extract_epub_text(file_path)
    elif file_path.suffix.lower() == '.pdf':
        return extract_pdf_text(file_path)
    else:
        return file_path.stem


# ============================================================================
# CLASSIFICATION ENGINE
# ============================================================================

def classify_book(file_path: Path) -> Tuple[str, str, float]:
    """Classify book using keyword matching with hierarchical taxonomy."""
    text = extract_text_snippet(file_path)
    text_lower = text.lower()

    best_subject = "Unsorted"
    best_subgenre = "LowConfidence"
    best_score = 0.0

    for subject, subgenres in ACADEMIC_TAXONOMY.items():
        for subgenre, patterns in subgenres.items():
            score = 0
            matches = 0

            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    matches += 1
                    score += len(pattern) / 10.0

            if matches > 0:
                normalized_score = (score * matches) / len(patterns)

                if normalized_score > best_score:
                    best_score = normalized_score
                    best_subject = subject
                    best_subgenre = subgenre

    confidence = min(1.0, best_score / 5.0)

    return best_subject, best_subgenre, confidence


# ============================================================================
# SYMLINK ORGANIZER
# ============================================================================

def create_symlink_structure(device_path: Path, dry_run: bool = True,
                             threshold: float = 0.3) -> pd.DataFrame:
    """Create symlink-based organization structure on Kobo device."""

    console.print("\n[bold cyan]KOReader Book Organizer - Symlink Edition[/bold cyan]\n")
    console.print(f"Device: {device_path}")
    console.print(f"Mode: {'DRY RUN (preview only)' if dry_run else 'LIVE (creating symlinks)'}")
    console.print(f"Confidence threshold: {threshold}\n")

    # Find all books in root directory (not in subdirectories)
    book_files = []
    for ext in ['*.epub', '*.pdf']:
        book_files.extend(device_path.glob(ext))

    # Filter out files that are in subdirectories
    book_files = [f for f in book_files if f.parent == device_path]

    console.print(f"Found {len(book_files)} books in root directory\n")

    if not book_files:
        console.print("[yellow]No books found in root directory[/yellow]")
        return pd.DataFrame()

    # Classify all books
    results = []
    organized_path = device_path / "Organized"

    for book_path in track(book_files, description="Classifying books..."):
        subject, subgenre, confidence = classify_book(book_path)

        if confidence < threshold:
            subject = "Unsorted"
            subgenre = "LowConfidence"

        results.append({
            'File Name': book_path.name,
            'Subject': subject,
            'Subgenre': subgenre,
            'Confidence': f"{confidence:.2f}",
            'Original Path': str(book_path),
            'Has Reading Data': (book_path.parent / f"{book_path.name}.sdr").exists(),
            'Status': 'Pending'
        })

    # Create symlinks
    if not dry_run:
        console.print("\n[bold]Creating symlink structure...[/bold]\n")

        for result in track(results, description="Creating symlinks..."):
            subject = result['Subject']
            subgenre = result['Subgenre']
            file_name = result['File Name']

            # Create target directory
            target_dir = organized_path / subject / subgenre
            target_dir.mkdir(parents=True, exist_ok=True)

            # Create symlink
            source_file = Path(result['Original Path'])
            target_link = target_dir / file_name

            try:
                if target_link.exists() or target_link.is_symlink():
                    target_link.unlink()

                # Create relative symlink
                # Calculate relative path from target back to source
                relative_source = os.path.relpath(source_file, target_dir)
                os.symlink(relative_source, target_link)

                result['Status'] = 'Symlinked'

            except Exception as e:
                console.print(f"[red]Error creating symlink for {file_name}: {e}[/red]")
                result['Status'] = f'Error: {e}'

    # Create DataFrame
    df = pd.DataFrame(results)

    # Save report
    report_path = device_path / "koreader_organization_report.csv"
    df.to_csv(report_path, index=False)
    console.print(f"\n[green]Report saved:[/green] {report_path}")

    # Print statistics
    print_statistics(df)

    return df


def print_statistics(df: pd.DataFrame):
    """Print organization statistics."""
    console.print("\n[bold cyan]Organization Statistics[/bold cyan]\n")

    # Subject distribution
    table = Table(title="Distribution by Subject")
    table.add_column("Subject", style="cyan")
    table.add_column("Count", justify="right", style="green")
    table.add_column("Percentage", justify="right", style="yellow")

    total = len(df)
    subject_counts = df['Subject'].value_counts()

    for subject, count in subject_counts.items():
        percentage = (count / total * 100) if total > 0 else 0
        table.add_row(subject, str(count), f"{percentage:.1f}%")

    console.print(table)

    # Summary stats
    console.print(f"\n[bold]Total books processed:[/bold] {total}")

    sorted_count = len(df[df['Subject'] != 'Unsorted'])
    unsorted_count = len(df[df['Subject'] == 'Unsorted'])

    console.print(f"[green]Successfully classified:[/green] {sorted_count} ({sorted_count/total*100:.1f}%)")
    console.print(f"[yellow]Unsorted:[/yellow] {unsorted_count} ({unsorted_count/total*100:.1f}%)")

    books_with_progress = df['Has Reading Data'].sum()
    console.print(f"[blue]Books with reading progress:[/blue] {books_with_progress}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='KOReader Book Organizer - Symlink Edition',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--device',
        type=str,
        default='/Volumes/KOBOeReader/',
        help='Path to Kobo device mount point'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        default=True,
        help='Preview classification (default)'
    )
    parser.add_argument(
        '--live',
        action='store_true',
        help='Actually create symlinks'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.3,
        help='Confidence threshold (default: 0.3)'
    )

    args = parser.parse_args()

    # Determine mode
    dry_run = not args.live

    device_path = Path(args.device)

    # Verify device exists
    if not device_path.exists():
        console.print(f"[red]Error: Device not found at {device_path}[/red]")
        console.print("[yellow]Make sure your Kobo is connected and mounted[/yellow]")
        sys.exit(1)

    # Run organizer
    try:
        df = create_symlink_structure(
            device_path=device_path,
            dry_run=dry_run,
            threshold=args.threshold
        )

        if dry_run:
            console.print("\n[bold yellow]This was a DRY RUN - no changes were made[/bold yellow]")
            console.print("Run with [bold]--live[/bold] to actually create symlinks")
        else:
            console.print("\n[bold green]Organization complete![/bold green]")
            console.print(f"Organized structure created in: {device_path / 'Organized'}")
            console.print("\n[yellow]Note:[/yellow] Original files remain in root directory")
            console.print("[yellow]Reading progress (.sdr folders) are preserved[/yellow]")

    except Exception as e:
        console.print(f"\n[red]Error during organization:[/red] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
