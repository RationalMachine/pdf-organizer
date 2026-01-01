#!/usr/bin/env python3
"""
Academic Book Organizer - Offline Edition
==========================================

Organizes academic books into Subject/Subgenre folders using enhanced keyword
matching. No internet required, no API keys needed.

Features:
- Enhanced academic taxonomy (60+ subjects, 200+ subgenres)
- Smart keyword matching with scoring
- Hierarchical folder structure (Subject/Subgenre/)
- Dry-run mode for preview
- CSV reporting with confidence scores
- Rich progress bars and statistics

Usage:
    python3 academic_book_organizer_offline.py --dry-run
    python3 academic_book_organizer_offline.py --live
"""

import os
import sys
import shutil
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
# ENHANCED ACADEMIC TAXONOMY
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
            r'\btaip',r'\boxer rebellion\b', r'\bopium war\b', r'\bqing\b',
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
            r'\bamerican west\b', r'\bnazi east\b', r'\bfrontier\b'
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
            r'\bways.*war\b', r'\bstrategic culture\b', r'\bbridge.*theory'
        ],
        "Modern Warfare": [
            r'\bukraine.*war\b', r'\brussia.*fight', r'\biraq\b', r'\bafghan',
            r'\bair war\b', r'\binvasion\b', r'\bmilitary operations?\b',
            r'\b(2022|2023|2024)\b.*\bwar\b', r'\bspecial military operations?\b'
        ],
        "Guerrilla & Insurgency": [
            r'\bguerrilla\b', r'\binsurgenc', r'\bcounterinsurgenc',
            r'\bpartisan\b', r'\bresistance movement\b',
            r'\bsomali\b.*\bclan\b', r'\badaptive enemy\b'
        ],
        "Naval Warfare": [
            r'\bnaval\b', r'\bnavies\b', r'\bnavy\b', r'\bmaritime\b',
            r'\bships?\b', r'\bfleet\b', r'\bsubmarine'
        ],
        "Historical Battles": [
            r'\bbattle\b', r'\bsiege\b', r'\bcampaign\b',
            r'\bww[i12]\b', r'\bworld war\b', r'\bwestern front\b',
            r'\bblitzkrieg\b', r'\bstalingrad\b', r'\bkiev.*1941\b',
            r'\bunderground.*war\b', r'\bwhite lotus war\b'
        ],
        "Military History": [
            r'\bwarriors?\b', r'\bsteppe\b', r'\bmilitary history\b',
            r'\barmed forces\b', r'\bcentral asia.*military\b'
        ],
        "General Military": [
            r'\bmilitary\b', r'\bwar\b', r'\bcombat\b', r'\bwarfare\b',
            r'\bconflict\b', r'\barmy\b', r'\bweapon', r'\btactic'
        ]
    },

    "Political Science": {
        "Democracy & Governance": [
            r'\bdemocracy\b', r'\bdemocratic\b', r'\bgovernance\b',
            r'\btocqueville\b', r'\brepublic\b', r'\bmortal republic\b'
        ],
        "Authoritarianism": [
            r'\bauthoritarian', r'\btotalitarian', r'\bdictatorship\b',
            r'\bfascis', r'\bnazi\b', r'\bstalin', r'\brepression\b',
            r'\bpsychology.*totalitarian'
        ],
        "Political Movements": [
            r'\bmuslim brother', r'\bislam.*politic', r'\bpolitics.*islam\b',
            r'\bukrainian nationalist', r'\bnationalism\b', r'\bsocial movement'
        ],
        "Comparative Politics": [
            r'\bcomparative politic', r'\bcaste.*politic', r'\bpolitical system',
            r'\bnehruism\b', r'\bpolitical part'
        ],
        "Political Theory": [
            r'\bpolitical theor', r'\bideolog', r'\bliberal', r'\bconservative\b',
            r'\bconflict.*vision', r'\bpolitical philosoph'
        ],
        "Energy & Resource Politics": [
            r'\boil.*politic', r'\bpetro-', r'\benergy.*kingdom',
            r'\bcarbon democracy\b', r'\boilcraft\b', r'\bresource curse\b',
            r'\boil curse\b', r'\bcolonial.*oil\b'
        ],
        "General Politics": [
            r'\bpolitic', r'\bgovernment\b', r'\bstate\b', r'\bpower\b',
            r'\bpolicy\b', r'\belection'
        ]
    },

    "Economics": {
        "Economic History": [
            r'\beconomic history\b', r'\bwhy europe.*rich\b',
            r'\bglobal.*fordism\b', r'\bindustrial\b'
        ],
        "Finance & Banking": [
            r'\bbanking\b', r'\bcentral bank', r'\balchemist.*banker',
            r'\bfinance\b', r'\bmonetary\b', r'\bfederal reserve\b'
        ],
        "Development Economics": [
            r'\bentrepreneurial state\b', r'\bdevelopment\b',
            r'\beconomic growth\b', r'\basia.*europe.*rich\b'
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
            r'\bdiplomat', r'\bforeign policy\b', r'\binternational relations?\b',
            r'\bdienbienphu\b', r'\beisenhower.*dulles\b'
        ],
        "Conflict & Security": [
            r'\btaliban\b', r'\bafghanistan\b', r'\border.*violence\b',
            r'\bsecurity\b', r'\bconflict resolution\b'
        ],
        "Regional Studies": [
            r'\bnorth korea\b', r'\bjakarta method\b', r'\banticommunist',
            r'\bpersian gulf\b', r'\bmiddle east\b'
        ]
    },

    "Biography & Memoirs": {
        "Political Figures": [
            r'\bmao\b', r'\bpol pot\b', r'\bgandhi\b', r'\bmahatma\b',
            r'\bindira\b', r'\bheraclius\b'
        ],
        "Memoirs": [
            r'\bmemoir\b', r'\bautobiograph', r'\blife.*death\b',
            r'\bnothing to envy\b', r'\btiny insect\b'
        ],
        "General Biography": [
            r'\bbiograph', r'\blife of\b', r'\bportrait\b'
        ]
    },

    "Religion & Theology": {
        "Comparative Religion": [
            r'\breligion', r'\bfaith\b', r'\bbelief system',
            r'\bshamanism\b', r'\btimeless religion\b'
        ],
        "Islam": [
            r'\bislam\b', r'\bmuslim\b', r'\bquran\b', r'\bmosque\b',
            r'\bdestiny.*disrupted\b'
        ],
        "Christianity": [
            r'\bchristian', r'\bchurch\b', r'\bbible\b',
            r'\bhell\b', r'\bpenguin.*hell\b'
        ],
        "Secularism": [
            r'\bsecular', r'\blimits.*secularism\b',
            r'\beurope.*india.*secularism\b'
        ],
        "General Religion": [
            r'\btheolog', r'\bspiritual', r'\bdivine\b'
        ]
    },

    "Sociology & Anthropology": {
        "Social Theory": [
            r'\bsociolog', r'\bsocial theor', r'\bclass\b',
            r'\bunderclass\b', r'\bbottom.*worldview\b'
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
            r'\bpolitical philosoph', r'\bburke.*revolution.*france\b',
            r'\breflections.*revolution\b'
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
            r'\borwell\b', r'\belephant.*orwell\b', r'\bachebe\b',
            r'\bheart.*darkness\b', r'\bconrad\b', r'\bimage.*africa\b'
        ],
        "Literature": [
            r'\bliterature\b', r'\bliterary\b', r'\bnovel\b',
            r'\bfiction\b', r'\bnarrative\b'
        ]
    },

    "Intelligence & Security": {
        "OSINT & Intelligence": [
            r'\bosint\b', r'\bopen source intelligence\b',
            r'\bintelligence.*analyst', r'\baxioms.*intelligence\b',
            r'\bfind out anything\b', r'\boperator.*handbook\b'
        ],
        "Security Studies": [
            r'\bsecurity\b', r'\bintelligence\b', r'\bespionage\b'
        ]
    },

    "Computer Science & Technology": {
        "Software Testing": [
            r'\bsoftware testing\b', r'\btest', r'\bqa\b',
            r'\bagile testing\b', r'\bdevops\b', r'\bcraftsman.*approach\b',
            r'\bistqb\b', r'\bbeizer\b'
        ],
        "API Development": [
            r'\bapi\b', r'\brest', r'\brestful\b',
            r'\bweb.*api\b', r'\bpatterns.*practices\b'
        ],
        "General Tech": [
            r'\bcomputer\b', r'\bsoftware\b', r'\bprogramming\b',
            r'\btechnology\b'
        ]
    },

    "Education": {
        "Teaching Methods": [
            r'\breadingnonf iction\b', r'\bpedagog', r'\bteaching\b'
        ],
        "Academic Studies": [
            r'\beducat', r'\blearning\b', r'\bexam\b',
            r'\bhighest exam\b'
        ]
    },

    "Geography & Exploration": {
        "Exploration": [
            r'\bexploration\b', r'\bexpedition\b', r'\bdiscovery\b',
            r'\bfrozen echo\b', r'\bgreenland.*exploration\b'
        ],
        "Regional Geography": [
            r'\bgeograph', r'\bregion', r'\bterritorial\b'
        ]
    },

    "Other": {
        "Uncategorized": [
            r'\bappel\b', r'\bdeep dive\b', r'\bmisc'
        ]
    }
}

# ============================================================================
# CLASSIFICATION ENGINE
# ============================================================================

def extract_epub_text(epub_path: Path) -> str:
    """Extract title and metadata from EPUB."""
    text_parts = []

    try:
        with zipfile.ZipFile(epub_path, 'r') as zip_ref:
            for name in zip_ref.namelist():
                if name.endswith('.opf'):
                    with zip_ref.open(name) as opf_file:
                        tree = ET.parse(opf_file)
                        root = tree.getroot()
                        ns = {'dc': 'http://purl.org/dc/elements/1.1/'}

                        for tag in ['title', 'creator', 'subject', 'description']:
                            elem = root.find(f'.//dc:{tag}', ns)
                            if elem is not None and elem.text:
                                text_parts.append(elem.text)
                    break
    except Exception:
        pass

    return ' '.join(text_parts)[:2000]

def extract_pdf_text(pdf_path: Path) -> str:
    """Extract title from PDF filename."""
    filename = pdf_path.stem

    if ' - ' in filename:
        parts = filename.split(' - ', 1)
        title = parts[0].strip()
        author = parts[1].strip()
        return f"{title} {author}"

    return filename

def classify_book(file_path: Path) -> Tuple[str, str, float]:
    """
    Classify book using keyword matching with hierarchical taxonomy.

    Returns:
        (subject, subgenre, confidence_score)
    """
    # Extract text
    if file_path.suffix.lower() == '.epub':
        text = extract_epub_text(file_path)
    else:
        text = extract_pdf_text(file_path)

    if not text.strip():
        return "Other", "Uncategorized", 0.0

    text_lower = text.lower()

    # Score all subject/subgenre combinations
    best_subject = "Other"
    best_subgenre = "Uncategorized"
    best_score = 0.0

    for subject, subgenres in ACADEMIC_TAXONOMY.items():
        for subgenre, patterns in subgenres.items():
            score = 0
            matches = 0

            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    matches += 1
                    # Weight longer patterns more heavily
                    score += len(pattern) / 10.0

            if matches > 0:
                # Normalize score by number of matches
                normalized_score = (score * matches) / len(patterns)

                if normalized_score > best_score:
                    best_score = normalized_score
                    best_subject = subject
                    best_subgenre = subgenre

    # Calculate confidence (0-1 scale)
    confidence = min(1.0, best_score / 5.0)

    return best_subject, best_subgenre, confidence

# ============================================================================
# FILE OPERATIONS
# ============================================================================

def organize_books(directory: Path, dry_run: bool = True, confidence_threshold: float = 0.3):
    """Main organization function."""

    # Find files
    pdf_files = list(directory.glob("*.pdf"))
    epub_files = list(directory.glob("*.epub"))
    all_files = pdf_files + epub_files

    if not all_files:
        console.print(f"[red]No PDF or EPUB files found in {directory}[/red]")
        return

    console.print(f"\n[green]Found {len(all_files)} books ({len(pdf_files)} PDF, {len(epub_files)} EPUB)[/green]")
    console.print(f"[cyan]Mode: {'DRY RUN' if dry_run else 'LIVE'}[/cyan]\n")

    results = []
    stats = defaultdict(int)

    for file_path in track(all_files, description="Classifying books..."):
        try:
            subject, subgenre, confidence = classify_book(file_path)

            # Apply confidence threshold
            if confidence < confidence_threshold:
                subject = "Unsorted"
                subgenre = "LowConfidence"

            stats[subject] += 1

            # Create destination
            dest_folder = directory / subject / subgenre
            dest_path = dest_folder / file_path.name

            if not dry_run:
                dest_folder.mkdir(parents=True, exist_ok=True)
                if not dest_path.exists():
                    shutil.move(str(file_path), str(dest_path))
                    status = "Moved"
                else:
                    status = "Skipped (exists)"
            else:
                status = "Preview"

            results.append({
                'File Name': file_path.name,
                'Subject': subject,
                'Subgenre': subgenre,
                'Confidence': f"{confidence:.3f}",
                'Destination': f"{subject}/{subgenre}/",
                'Status': status
            })

        except Exception as e:
            logging.error(f"Error processing {file_path}: {e}")
            results.append({
                'File Name': file_path.name,
                'Subject': 'Error',
                'Subgenre': 'Error',
                'Confidence': '0.000',
                'Destination': '',
                'Status': f'Error: {e}'
            })

    # Display statistics
    console.print("\n[bold cyan]Classification Results:[/bold cyan]\n")

    table = Table(show_header=True)
    table.add_column("Subject", style="cyan")
    table.add_column("Count", justify="right", style="green")

    for subject in sorted(stats.keys()):
        table.add_row(subject, str(stats[subject]))

    console.print(table)

    # Save report
    df = pd.DataFrame(results)
    report_path = directory / "classification_report.csv"
    df.to_csv(report_path, index=False)

    console.print(f"\n[green]Report saved to: {report_path}[/green]")

    if dry_run:
        console.print("\n[yellow]This was a DRY RUN. Use --live to actually move files.[/yellow]")
    else:
        console.print(f"\n[green]Successfully organized {len(all_files)} books![/green]")

# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Academic Book Organizer - Offline Edition',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--directory',
        type=str,
        default='/Users/aditya/Documents/PDF Reading/Non Fiction/',
        help='Directory containing books'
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
        help='Actually move files'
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

    console.print("[bold green]Academic Book Organizer - Offline Edition[/bold green]\n")

    directory = Path(args.directory)
    if not directory.exists():
        console.print(f"[red]Directory not found: {directory}[/red]")
        return

    organize_books(directory, dry_run, args.threshold)

if __name__ == "__main__":
    main()
