#!/usr/bin/env python3
"""
Academic Book Organizer using FAST-Topical and OpenAlex Concepts
=================================================================

Downloads authoritative academic taxonomies (FAST + OpenAlex), merges them,
and organizes books into Subject/Subgenre folders using NLP-based classification.

Author: Claude Code
Python: 3.9+
License: MIT
"""

import os
import sys
import json
import gzip
import shutil
import logging
import argparse
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set
from datetime import datetime
from collections import defaultdict
import time

# Third-party imports
try:
    import requests
    from rdflib import Graph, Namespace
    from rdflib.namespace import SKOS
    import pandas as pd
    from tqdm import tqdm
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from sentence_transformers import SentenceTransformer, util
    import torch
except ImportError as e:
    print(f"Missing required package: {e}")
    print("\nInstall dependencies with:")
    print("pip install requests rdflib pandas tqdm rich sentence-transformers torch")
    sys.exit(1)

# ============================================================================
# CONFIGURATION
# ============================================================================

CACHE_DIR = Path("taxonomy_cache")
FAST_RDF_URL = "https://experimental.worldcat.org/fast/download/fast-topical.rdf.gz"
FAST_CACHE_PATH = CACHE_DIR / "fast-topical.rdf.gz"
FAST_LABELS_CACHE = CACHE_DIR / "fast_labels.json"

OPENALEX_API = "https://api.openalex.org/concepts"
OPENALEX_CACHE = CACHE_DIR / "openalex_concepts.json"

UNIFIED_TAXONOMY_PATH = CACHE_DIR / "unified_taxonomy.json"

LOG_FILE = "book_sorter.log"
REPORT_FILE = "classification_report.csv"

CONFIDENCE_THRESHOLD = 0.5
CHUNK_SIZE = 8192  # For downloads
MAX_TEXT_LENGTH = 2000  # Characters to extract from books

console = Console()

# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(verbose: bool = False):
    """Configure logging to file and console."""
    level = logging.DEBUG if verbose else logging.INFO

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE, mode='a'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

# ============================================================================
# DATASET DOWNLOADERS
# ============================================================================

def download_with_resume(url: str, dest_path: Path, desc: str = "Downloading") -> Path:
    """
    Download file with resume capability and progress bar.

    Args:
        url: Source URL
        dest_path: Destination file path
        desc: Progress bar description

    Returns:
        Path to downloaded file
    """
    logger = logging.getLogger(__name__)

    dest_path.parent.mkdir(parents=True, exist_ok=True)

    # Check if file already exists
    if dest_path.exists():
        logger.info(f"Found existing file: {dest_path}")
        return dest_path

    # Support resume
    headers = {}
    mode = 'wb'
    initial_pos = 0

    temp_path = dest_path.with_suffix(dest_path.suffix + '.tmp')
    if temp_path.exists():
        initial_pos = temp_path.stat().st_size
        headers['Range'] = f'bytes={initial_pos}-'
        mode = 'ab'
        logger.info(f"Resuming download from byte {initial_pos}")

    try:
        response = requests.get(url, headers=headers, stream=True, timeout=30)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0)) + initial_pos

        with open(temp_path, mode) as f, tqdm(
            total=total_size,
            initial=initial_pos,
            unit='B',
            unit_scale=True,
            unit_divisor=1024,
            desc=desc
        ) as pbar:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if chunk:
                    f.write(chunk)
                    pbar.update(len(chunk))

        # Move temp to final location
        temp_path.rename(dest_path)
        logger.info(f"Download complete: {dest_path}")
        return dest_path

    except Exception as e:
        logger.error(f"Download failed: {e}")
        raise

def download_fast_topical(logger) -> Path:
    """
    Download FAST-Topical RDF dataset from OCLC.

    Returns:
        Path to downloaded .rdf.gz file
    """
    logger.info("Downloading FAST-Topical dataset (~800 MB)...")
    console.print("[cyan]Downloading FAST-Topical RDF (this may take several minutes)...[/cyan]")

    return download_with_resume(
        FAST_RDF_URL,
        FAST_CACHE_PATH,
        desc="FAST-Topical RDF"
    )

def parse_fast_rdf(rdf_path: Path, logger, max_concepts: Optional[int] = None) -> Dict[str, Set[str]]:
    """
    Parse FAST RDF file to extract topical subject labels.

    Args:
        rdf_path: Path to .rdf.gz file
        logger: Logger instance
        max_concepts: Optional limit on number of concepts to parse

    Returns:
        Dict mapping subject IDs to sets of labels/alternative labels
    """
    if FAST_LABELS_CACHE.exists():
        logger.info(f"Loading cached FAST labels from {FAST_LABELS_CACHE}")
        with open(FAST_LABELS_CACHE, 'r') as f:
            # Convert lists back to sets
            cached = json.load(f)
            return {k: set(v) for k, v in cached.items()}

    logger.info(f"Parsing FAST RDF from {rdf_path}...")
    console.print("[yellow]Parsing FAST RDF (this may take 5-10 minutes)...[/yellow]")

    g = Graph()

    # Decompress and parse
    with gzip.open(rdf_path, 'rb') as f_in:
        logger.info("Decompressing and loading RDF graph...")
        g.parse(f_in, format='xml')

    logger.info(f"Loaded {len(g)} triples from FAST RDF")

    # Extract SKOS labels
    subject_labels = defaultdict(set)
    count = 0

    for subj, pred, obj in tqdm(g, desc="Extracting FAST labels"):
        if pred == SKOS.prefLabel or pred == SKOS.altLabel:
            label = str(obj).strip()
            if label:
                subject_labels[str(subj)].add(label)
                count += 1

                if max_concepts and len(subject_labels) >= max_concepts:
                    logger.info(f"Reached max concepts limit: {max_concepts}")
                    break

    logger.info(f"Extracted {count} labels for {len(subject_labels)} FAST concepts")

    # Cache results
    logger.info(f"Caching FAST labels to {FAST_LABELS_CACHE}")
    with open(FAST_LABELS_CACHE, 'w') as f:
        # Convert sets to lists for JSON serialization
        json.dump({k: list(v) for k, v in subject_labels.items()}, f, indent=2)

    return dict(subject_labels)

def fetch_openalex_concepts(logger, max_concepts: Optional[int] = None) -> List[Dict]:
    """
    Fetch OpenAlex concepts (levels 0-2) via paginated API.

    Args:
        logger: Logger instance
        max_concepts: Optional limit on total concepts

    Returns:
        List of concept dictionaries
    """
    if OPENALEX_CACHE.exists():
        logger.info(f"Loading cached OpenAlex concepts from {OPENALEX_CACHE}")
        with open(OPENALEX_CACHE, 'r') as f:
            return json.load(f)

    logger.info("Fetching OpenAlex concepts (levels 0-2)...")
    console.print("[cyan]Fetching OpenAlex concepts via API...[/cyan]")

    concepts = []
    cursor = '*'
    page_size = 200

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Fetching OpenAlex...", total=None)

        while True:
            params = {
                'filter': 'level:0|level:1|level:2',
                'per-page': page_size,
                'cursor': cursor
            }

            try:
                response = requests.get(OPENALEX_API, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()

                results = data.get('results', [])
                if not results:
                    break

                concepts.extend(results)
                progress.update(task, description=f"Fetched {len(concepts)} concepts...")

                # Check for next page
                meta = data.get('meta', {})
                next_cursor = meta.get('next_cursor')

                if not next_cursor or (max_concepts and len(concepts) >= max_concepts):
                    break

                cursor = next_cursor
                time.sleep(0.1)  # Rate limiting

            except Exception as e:
                logger.error(f"Error fetching OpenAlex: {e}")
                break

    if max_concepts:
        concepts = concepts[:max_concepts]

    logger.info(f"Fetched {len(concepts)} OpenAlex concepts")

    # Cache results
    logger.info(f"Caching OpenAlex concepts to {OPENALEX_CACHE}")
    with open(OPENALEX_CACHE, 'w') as f:
        json.dump(concepts, f, indent=2)

    return concepts

# ============================================================================
# TAXONOMY MERGING
# ============================================================================

def merge_taxonomies(fast_labels: Dict[str, Set[str]],
                     openalex_concepts: List[Dict],
                     logger) -> Dict[str, Dict[str, List[str]]]:
    """
    Merge FAST and OpenAlex into unified taxonomy: {Subject → {Subgenre → [terms]}}.

    Args:
        fast_labels: FAST concept labels
        openalex_concepts: OpenAlex concept data
        logger: Logger instance

    Returns:
        Unified taxonomy dictionary
    """
    if UNIFIED_TAXONOMY_PATH.exists():
        logger.info(f"Loading cached unified taxonomy from {UNIFIED_TAXONOMY_PATH}")
        with open(UNIFIED_TAXONOMY_PATH, 'r') as f:
            return json.load(f)

    logger.info("Merging FAST and OpenAlex taxonomies...")

    taxonomy = defaultdict(lambda: defaultdict(list))

    # Process OpenAlex concepts (these provide hierarchical structure)
    for concept in tqdm(openalex_concepts, desc="Processing OpenAlex"):
        display_name = concept.get('display_name', '').strip()
        level = concept.get('level', 0)
        description = concept.get('description', '')

        if not display_name:
            continue

        # Level 0 = top-level subjects
        if level == 0:
            subject = display_name
            taxonomy[subject]['_general'].append(display_name.lower())
            if description:
                taxonomy[subject]['_general'].append(description.lower())

        # Level 1-2 = subgenres
        elif level in [1, 2]:
            # Try to find parent subject
            ancestors = concept.get('ancestors', [])
            if ancestors:
                # Get level-0 ancestor as subject
                level_0_ancestors = [a for a in ancestors if a.get('level') == 0]
                if level_0_ancestors:
                    subject = level_0_ancestors[0].get('display_name', 'Other')
                else:
                    subject = 'Other'
            else:
                subject = 'Other'

            subgenre = display_name
            taxonomy[subject][subgenre].append(display_name.lower())
            if description:
                taxonomy[subject][subgenre].append(description.lower())

    # Add FAST labels as additional terms
    fast_count = 0
    for concept_id, labels in tqdm(list(fast_labels.items())[:1000], desc="Adding FAST labels"):
        # Use simple keyword matching to assign to subjects
        label_text = ' '.join(labels).lower()

        # Simple heuristic assignment to subjects
        assigned = False
        for subject in taxonomy.keys():
            if subject.lower() in label_text:
                taxonomy[subject]['_general'].extend([l.lower() for l in labels])
                assigned = True
                fast_count += 1
                break

        if not assigned and fast_count < 500:  # Add some to Other
            taxonomy['Other']['_general'].extend([l.lower() for l in labels][:3])
            fast_count += 1

    logger.info(f"Added {fast_count} FAST label groups to taxonomy")

    # Convert to regular dict and deduplicate terms
    final_taxonomy = {}
    for subject, subgenres in taxonomy.items():
        final_taxonomy[subject] = {}
        for subgenre, terms in subgenres.items():
            final_taxonomy[subject][subgenre] = list(set(terms))

    logger.info(f"Created unified taxonomy with {len(final_taxonomy)} subjects")

    # Cache results
    logger.info(f"Caching unified taxonomy to {UNIFIED_TAXONOMY_PATH}")
    with open(UNIFIED_TAXONOMY_PATH, 'w') as f:
        json.dump(final_taxonomy, f, indent=2)

    return final_taxonomy

# ============================================================================
# TEXT EXTRACTION
# ============================================================================

def extract_epub_text(epub_path: Path, max_length: int = MAX_TEXT_LENGTH) -> str:
    """Extract title and first-page text from EPUB."""
    text_parts = []

    try:
        with zipfile.ZipFile(epub_path, 'r') as zip_ref:
            # Get metadata
            for name in zip_ref.namelist():
                if name.endswith('.opf'):
                    with zip_ref.open(name) as opf_file:
                        tree = ET.parse(opf_file)
                        root = tree.getroot()
                        ns = {'dc': 'http://purl.org/dc/elements/1.1/'}

                        title_elem = root.find('.//dc:title', ns)
                        if title_elem is not None and title_elem.text:
                            text_parts.append(title_elem.text)

                        desc_elem = root.find('.//dc:description', ns)
                        if desc_elem is not None and desc_elem.text:
                            text_parts.append(desc_elem.text[:500])

                        subject_elem = root.find('.//dc:subject', ns)
                        if subject_elem is not None and subject_elem.text:
                            text_parts.append(subject_elem.text)
                    break
    except Exception as e:
        logging.getLogger(__name__).warning(f"Could not extract EPUB text: {e}")

    return ' '.join(text_parts)[:max_length]

def extract_pdf_text(pdf_path: Path, max_length: int = MAX_TEXT_LENGTH) -> str:
    """Extract title from PDF filename (basic extraction)."""
    filename = pdf_path.stem

    # Try to parse title from filename
    if ' - ' in filename:
        parts = filename.split(' - ', 1)
        title = parts[0].strip()
    else:
        title = filename

    return title[:max_length]

def extract_text_snippet(file_path: Path) -> str:
    """
    Extract title and first-page text from book file.

    Args:
        file_path: Path to .pdf or .epub file

    Returns:
        Extracted text snippet
    """
    suffix = file_path.suffix.lower()

    if suffix == '.epub':
        return extract_epub_text(file_path)
    elif suffix == '.pdf':
        return extract_pdf_text(file_path)
    else:
        return file_path.stem

# ============================================================================
# CLASSIFICATION
# ============================================================================

class BookClassifier:
    """NLP-based book classifier using sentence transformers."""

    def __init__(self, taxonomy: Dict[str, Dict[str, List[str]]], logger):
        """
        Initialize classifier with taxonomy and embedding model.

        Args:
            taxonomy: Unified subject taxonomy
            logger: Logger instance
        """
        self.taxonomy = taxonomy
        self.logger = logger

        console.print("[cyan]Loading sentence transformer model...[/cyan]")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

        # Pre-compute embeddings for taxonomy terms
        self.subject_embeddings = {}
        self.subgenre_embeddings = {}

        self._prepare_embeddings()

    def _prepare_embeddings(self):
        """Pre-compute embeddings for all taxonomy terms."""
        self.logger.info("Computing taxonomy embeddings...")

        with Progress(console=console) as progress:
            task = progress.add_task(
                "Computing embeddings...",
                total=len(self.taxonomy)
            )

            for subject, subgenres in self.taxonomy.items():
                # Combine all terms for subject
                all_terms = []
                for subgenre, terms in subgenres.items():
                    all_terms.extend(terms)

                if all_terms:
                    subject_text = ' '.join(all_terms[:50])  # Limit terms
                    self.subject_embeddings[subject] = self.model.encode(
                        subject_text,
                        convert_to_tensor=True
                    )

                # Compute subgenre embeddings
                for subgenre, terms in subgenres.items():
                    if terms and subgenre != '_general':
                        subgenre_text = ' '.join(terms[:30])
                        key = f"{subject}::{subgenre}"
                        self.subgenre_embeddings[key] = self.model.encode(
                            subgenre_text,
                            convert_to_tensor=True
                        )

                progress.update(task, advance=1)

        self.logger.info(
            f"Computed {len(self.subject_embeddings)} subject embeddings, "
            f"{len(self.subgenre_embeddings)} subgenre embeddings"
        )

    def classify(self, text: str) -> Tuple[str, str, float]:
        """
        Classify book text into subject/subgenre.

        Args:
            text: Book text snippet

        Returns:
            Tuple of (subject, subgenre, confidence_score)
        """
        if not text.strip():
            return "Unsorted", "Unknown", 0.0

        # Encode book text
        text_embedding = self.model.encode(text, convert_to_tensor=True)

        # Find best matching subject
        best_subject = "Unsorted"
        best_subject_score = 0.0

        for subject, subject_emb in self.subject_embeddings.items():
            similarity = util.cos_sim(text_embedding, subject_emb).item()
            if similarity > best_subject_score:
                best_subject_score = similarity
                best_subject = subject

        # Find best matching subgenre within subject
        best_subgenre = "General"
        best_subgenre_score = 0.0

        for key, subgenre_emb in self.subgenre_embeddings.items():
            if key.startswith(f"{best_subject}::"):
                similarity = util.cos_sim(text_embedding, subgenre_emb).item()
                if similarity > best_subgenre_score:
                    best_subgenre_score = similarity
                    best_subgenre = key.split('::', 1)[1]

        # Combine scores (weighted average)
        confidence = (best_subject_score * 0.6 + best_subgenre_score * 0.4)

        return best_subject, best_subgenre, confidence

# ============================================================================
# FILE OPERATIONS
# ============================================================================

def move_or_simulate(file_path: Path,
                     subject: str,
                     subgenre: str,
                     base_dir: Path,
                     dry_run: bool,
                     logger) -> Tuple[bool, str]:
    """
    Move file to subject/subgenre folder or simulate move.

    Args:
        file_path: Source file path
        subject: Target subject
        subgenre: Target subgenre
        base_dir: Base directory for organization
        dry_run: If True, only simulate
        logger: Logger instance

    Returns:
        Tuple of (success, destination_path)
    """
    # Create destination path
    dest_folder = base_dir / subject / subgenre
    dest_path = dest_folder / file_path.name

    if dry_run:
        logger.info(f"[DRY RUN] Would move: {file_path.name} → {dest_folder}")
        return True, str(dest_path)

    try:
        # Create folders
        dest_folder.mkdir(parents=True, exist_ok=True)

        # Check if file already exists
        if dest_path.exists():
            logger.warning(f"File already exists: {dest_path}")
            return False, str(dest_path)

        # Move file
        shutil.move(str(file_path), str(dest_path))
        logger.info(f"Moved: {file_path.name} → {dest_folder}")
        return True, str(dest_path)

    except Exception as e:
        logger.error(f"Failed to move {file_path}: {e}")
        return False, str(dest_path)

# ============================================================================
# MAIN ORCHESTRATION
# ============================================================================

def process_books(base_dir: Path,
                  classifier: BookClassifier,
                  dry_run: bool,
                  logger) -> pd.DataFrame:
    """
    Process all books in directory.

    Args:
        base_dir: Directory containing books
        classifier: BookClassifier instance
        dry_run: If True, only simulate
        logger: Logger instance

    Returns:
        DataFrame with classification results
    """
    # Find all books
    pdf_files = list(base_dir.glob("*.pdf"))
    epub_files = list(base_dir.glob("*.epub"))
    all_files = pdf_files + epub_files

    if not all_files:
        console.print(f"[red]No PDF or EPUB files found in {base_dir}[/red]")
        return pd.DataFrame()

    console.print(f"\n[green]Found {len(all_files)} books ({len(pdf_files)} PDF, {len(epub_files)} EPUB)[/green]\n")

    results = []
    stats = {
        'total': len(all_files),
        'classified': 0,
        'unsorted': 0,
        'errors': 0
    }

    with Progress(console=console) as progress:
        task = progress.add_task("Classifying books...", total=len(all_files))

        for file_path in all_files:
            try:
                # Extract text
                text = extract_text_snippet(file_path)

                # Classify
                subject, subgenre, confidence = classifier.classify(text)

                # Apply confidence threshold
                if confidence < CONFIDENCE_THRESHOLD:
                    subject = "Unsorted"
                    subgenre = "LowConfidence"
                    stats['unsorted'] += 1
                else:
                    stats['classified'] += 1

                # Move or simulate
                success, dest_path = move_or_simulate(
                    file_path, subject, subgenre, base_dir, dry_run, logger
                )

                if not success:
                    stats['errors'] += 1

                # Record result
                results.append({
                    'File Name': file_path.name,
                    'Subject': subject,
                    'Subgenre': subgenre,
                    'Confidence': f"{confidence:.3f}",
                    'Destination Path': dest_path,
                    'Status': 'Success' if success else 'Error'
                })

            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                stats['errors'] += 1
                results.append({
                    'File Name': file_path.name,
                    'Subject': 'Error',
                    'Subgenre': 'Error',
                    'Confidence': '0.000',
                    'Destination Path': str(file_path),
                    'Status': f'Error: {e}'
                })

            progress.update(task, advance=1)

    # Print statistics
    console.print("\n[bold cyan]Classification Statistics:[/bold cyan]")
    table = Table(show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green")

    table.add_row("Total Files", str(stats['total']))
    table.add_row("Successfully Classified", str(stats['classified']))
    table.add_row("Low Confidence (Unsorted)", str(stats['unsorted']))
    table.add_row("Errors", str(stats['errors']))

    console.print(table)

    return pd.DataFrame(results)

def main():
    """Main execution flow."""
    parser = argparse.ArgumentParser(
        description='Academic Book Organizer using FAST + OpenAlex',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--directory',
        type=str,
        default='/Users/aditya/Downloads/Copy to Goodnotes/',
        help='Directory containing books to organize'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Simulate without moving files'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--max-concepts',
        type=int,
        help='Limit number of concepts to download (for testing)'
    )
    parser.add_argument(
        '--skip-download',
        action='store_true',
        help='Skip downloading datasets (use cached only)'
    )

    args = parser.parse_args()

    # Setup
    logger = setup_logging(args.verbose)
    console.print("[bold green]Academic Book Organizer v2.0[/bold green]")
    console.print(f"[cyan]Directory: {args.directory}[/cyan]")
    console.print(f"[cyan]Mode: {'DRY RUN' if args.dry_run else 'LIVE'}[/cyan]\n")

    start_time = time.time()

    try:
        # Create cache directory
        CACHE_DIR.mkdir(exist_ok=True)

        # Step 1: Download/Load FAST
        if not args.skip_download:
            fast_rdf_path = download_fast_topical(logger)
            fast_labels = parse_fast_rdf(fast_rdf_path, logger, args.max_concepts)
        else:
            if FAST_LABELS_CACHE.exists():
                logger.info("Using cached FAST labels")
                with open(FAST_LABELS_CACHE, 'r') as f:
                    cached = json.load(f)
                    fast_labels = {k: set(v) for k, v in cached.items()}
            else:
                console.print("[red]No cached FAST data found. Remove --skip-download.[/red]")
                return

        # Step 2: Fetch OpenAlex
        if not args.skip_download:
            openalex_concepts = fetch_openalex_concepts(logger, args.max_concepts)
        else:
            if OPENALEX_CACHE.exists():
                logger.info("Using cached OpenAlex concepts")
                with open(OPENALEX_CACHE, 'r') as f:
                    openalex_concepts = json.load(f)
            else:
                console.print("[red]No cached OpenAlex data found. Remove --skip-download.[/red]")
                return

        # Step 3: Merge taxonomies
        unified_taxonomy = merge_taxonomies(fast_labels, openalex_concepts, logger)

        # Step 4: Initialize classifier
        classifier = BookClassifier(unified_taxonomy, logger)

        # Step 5: Process books
        base_dir = Path(args.directory)
        if not base_dir.exists():
            console.print(f"[red]Directory not found: {base_dir}[/red]")
            return

        results_df = process_books(base_dir, classifier, args.dry_run, logger)

        # Step 6: Save report
        if not results_df.empty:
            results_df.to_csv(REPORT_FILE, index=False)
            console.print(f"\n[green]Classification report saved to: {REPORT_FILE}[/green]")

        # Final statistics
        elapsed = time.time() - start_time
        console.print(f"\n[bold green]Completed in {elapsed:.1f} seconds[/bold green]")

        if args.dry_run:
            console.print("\n[yellow]This was a DRY RUN. Re-run without --dry-run to move files.[/yellow]")

    except KeyboardInterrupt:
        console.print("\n[red]Interrupted by user[/red]")
        sys.exit(1)
    except Exception as e:
        logger.exception("Fatal error in main()")
        console.print(f"\n[red]Fatal error: {e}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    main()
