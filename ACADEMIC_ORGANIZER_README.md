# Academic Book Organizer v2.0

Production-grade Python script that organizes academic books using authoritative taxonomies from **FAST (Faceted Application of Subject Terminology)** and **OpenAlex Concepts**.

## Features

- **Authoritative Taxonomies**: Downloads and merges FAST-Topical (~800 MB RDF) and OpenAlex Concepts (levels 0-2)
- **NLP-Based Classification**: Uses sentence transformers (`all-MiniLM-L6-v2`) for semantic matching
- **Smart Caching**: Downloads datasets once, reuses cached data on subsequent runs
- **Resume-Safe Downloads**: Supports HTTP Range headers for interrupted downloads
- **Hierarchical Organization**: Books organized into `Subject/Subgenre/` folders
- **Dry-Run Mode**: Preview classification without moving files
- **Comprehensive Reporting**: CSV export with confidence scores and destination paths
- **Production-Ready**: Progress bars, logging, error handling, edge-case management

## Architecture

### Data Sources

1. **FAST-Topical** (OCLC)
   - URL: https://experimental.worldcat.org/fast/download/fast-topical.rdf.gz
   - Size: ~800 MB compressed / ~3-4 GB parsed
   - Format: RDF/XML with SKOS labels
   - Purpose: Provides authoritative subject terminology

2. **OpenAlex Concepts** (API)
   - Endpoint: https://api.openalex.org/concepts
   - Filters: `level:0,1,2` (hierarchical levels)
   - Format: JSON paginated API
   - Purpose: Provides hierarchical subject structure and modern academic categories

### Workflow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Check Cache & Download Datasets                         │
│    ├─ FAST-Topical RDF (~800 MB)                           │
│    └─ OpenAlex Concepts (API pagination)                   │
├─────────────────────────────────────────────────────────────┤
│ 2. Parse & Extract                                          │
│    ├─ FAST: Extract SKOS prefLabel/altLabel                │
│    └─ OpenAlex: Extract display_name, level, ancestors     │
├─────────────────────────────────────────────────────────────┤
│ 3. Merge Taxonomies                                         │
│    └─ Create unified_taxonomy.json                         │
│       {Subject → {Subgenre → [related_terms]}}             │
├─────────────────────────────────────────────────────────────┤
│ 4. Compute Embeddings                                       │
│    ├─ Load sentence-transformers model                     │
│    └─ Pre-compute embeddings for all taxonomy terms        │
├─────────────────────────────────────────────────────────────┤
│ 5. Classify Books                                           │
│    ├─ Extract title + metadata from each book              │
│    ├─ Compute similarity vs. taxonomy embeddings           │
│    └─ Assign subject/subgenre with confidence score        │
├─────────────────────────────────────────────────────────────┤
│ 6. Organize Files                                           │
│    ├─ Create Subject/Subgenre/ folders                     │
│    ├─ Move books (or simulate if --dry-run)                │
│    └─ Low confidence (< 0.5) → Unsorted/LowConfidence/     │
├─────────────────────────────────────────────────────────────┤
│ 7. Generate Reports                                         │
│    ├─ classification_report.csv                            │
│    └─ book_sorter.log                                      │
└─────────────────────────────────────────────────────────────┘
```

## Installation

### Prerequisites

- Python 3.9+
- ~5 GB free disk space (for datasets and model)
- Internet connection (first run only)

### Setup

```bash
# 1. Create virtual environment (recommended)
python3 -m venv academic_env
source academic_env/bin/activate

# 2. Install dependencies
pip install -r requirements_academic_organizer.txt

# 3. Make script executable
chmod +x academic_book_organizer.py
```

## Usage

### Basic Usage

```bash
# Dry-run (preview without moving files)
python3 academic_book_organizer.py --dry-run

# Live mode (actually move files)
python3 academic_book_organizer.py

# Custom directory
python3 academic_book_organizer.py --directory /path/to/books/
```

### Advanced Options

```bash
# Limit concepts for testing (faster)
python3 academic_book_organizer.py --dry-run --max-concepts 500

# Use cached data only (skip downloads)
python3 academic_book_organizer.py --skip-download

# Verbose logging
python3 academic_book_organizer.py --verbose

# Full help
python3 academic_book_organizer.py --help
```

## Output

### Directory Structure (After Organization)

```
/Users/aditya/Downloads/Copy to Goodnotes/
├── History/
│   ├── Ancient History/
│   │   ├── Rome's Revolution - Alston.pdf
│   │   └── Augustus - Galinsky.pdf
│   ├── Medieval History/
│   │   └── Medieval Russia - Martin.pdf
│   └── General/
│       └── ...
├── Military Studies/
│   ├── Modern Warfare/
│   │   ├── War in Ukraine Vol 6 - Cooper.pdf
│   │   └── How Russia Fights.pdf
│   ├── Strategy/
│   │   └── Strategy Bridge - Gray.pdf
│   └── General/
│       └── ...
├── Political Science/
│   ├── Democracy/
│   ├── Authoritarianism/
│   └── General/
├── Unsorted/
│   └── LowConfidence/
│       └── [books with confidence < 0.5]
└── ...
```

### Generated Files

1. **`classification_report.csv`** - Complete classification results
   ```csv
   File Name,Subject,Subgenre,Confidence,Destination Path,Status
   Medieval Russia - Martin.pdf,History,Medieval History,0.782,/Users/.../History/Medieval History/Medieval Russia - Martin.pdf,Success
   ```

2. **`book_sorter.log`** - Detailed execution logs
   ```
   2025-01-15 10:30:22 - INFO - Downloading FAST-Topical dataset...
   2025-01-15 10:35:45 - INFO - Parsed 125,432 FAST concepts
   2025-01-15 10:38:12 - INFO - Fetched 3,542 OpenAlex concepts
   ```

3. **`taxonomy_cache/`** - Cached datasets (reused on subsequent runs)
   - `fast-topical.rdf.gz` (~800 MB)
   - `fast_labels.json` (parsed FAST labels)
   - `openalex_concepts.json` (fetched OpenAlex data)
   - `unified_taxonomy.json` (merged taxonomy)

## Configuration

### Confidence Threshold

Edit `CONFIDENCE_THRESHOLD` in script (default: `0.5`)

```python
CONFIDENCE_THRESHOLD = 0.5  # Books below this go to Unsorted/
```

### Text Extraction Length

Edit `MAX_TEXT_LENGTH` (default: `2000` characters)

```python
MAX_TEXT_LENGTH = 2000  # Characters to extract for classification
```

### Cache Directory

Edit `CACHE_DIR` (default: `taxonomy_cache/`)

```python
CACHE_DIR = Path("taxonomy_cache")
```

## Performance

### First Run (Cold Cache)
- FAST download: ~5-10 minutes (800 MB)
- FAST parsing: ~5-10 minutes (RDF → labels)
- OpenAlex fetch: ~2-5 minutes (API pagination)
- Taxonomy merge: ~1 minute
- Model loading: ~30 seconds
- **Total: ~15-30 minutes** (one-time cost)

### Subsequent Runs (Warm Cache)
- Load cached datasets: ~10 seconds
- Model loading: ~30 seconds
- Classification: ~1-2 seconds per book
- **Example: 67 books in ~2-3 minutes**

## Edge Cases Handled

1. **Scanned PDFs with no text**: Falls back to filename parsing
2. **Titles with Unicode/emojis**: Properly handled by UTF-8 encoding
3. **Books already in target folder**: Skips move, logs warning
4. **Network interruptions**: Resume downloads via HTTP Range headers
5. **Low confidence classifications**: Automatically moved to `Unsorted/LowConfidence/`
6. **Missing metadata**: Uses filename as fallback
7. **Duplicate filenames**: Prevents overwrites, logs errors

## Troubleshooting

### Issue: Out of Memory During FAST Parsing

**Solution**: Use `--max-concepts` to limit dataset size
```bash
python3 academic_book_organizer.py --max-concepts 2000 --dry-run
```

### Issue: Slow Classification

**Solution**: Reduce `MAX_TEXT_LENGTH` or use smaller embedding model

### Issue: Downloaded Files Corrupted

**Solution**: Delete cache and re-download
```bash
rm -rf taxonomy_cache/
python3 academic_book_organizer.py --dry-run
```

### Issue: Import Errors

**Solution**: Ensure all dependencies installed
```bash
pip install --upgrade -r requirements_academic_organizer.txt
```

## Technical Details

### NLP Classification Algorithm

1. **Text Extraction**: Extract title + metadata (EPUB) or filename (PDF)
2. **Embedding**: Encode text using `all-MiniLM-L6-v2` sentence transformer
3. **Subject Matching**: Compute cosine similarity vs. all subject embeddings
4. **Subgenre Matching**: Within best subject, find best subgenre
5. **Confidence Scoring**: Weighted average (60% subject + 40% subgenre)
6. **Threshold Filter**: If confidence < 0.5, assign to `Unsorted/`

### Taxonomy Structure

```json
{
  "History": {
    "Ancient History": ["rome", "greece", "egypt", "antiquity", ...],
    "Medieval History": ["medieval", "middle ages", "feudal", ...],
    "_general": ["history", "historical", "chronicle", ...]
  },
  "Military Studies": {
    "Modern Warfare": ["ukraine", "iraq", "afghanistan", ...],
    "Strategy": ["clausewitz", "sun tzu", "grand strategy", ...],
    "_general": ["military", "war", "combat", "battle", ...]
  }
}
```

## Limitations

- **FAST Download Size**: Initial download is ~800 MB (cached for reuse)
- **API Rate Limits**: OpenAlex API has rate limits (~10 req/sec)
- **PDF Text Extraction**: Basic filename parsing only (no OCR)
- **Language Support**: Optimized for English-language books
- **Embedding Model**: Requires ~400 MB download for sentence-transformers model

## Future Enhancements

- [ ] Add PyPDF2/pdfplumber for full-text PDF extraction
- [ ] Support for custom taxonomy files (JSON import)
- [ ] Multi-language support (multilingual embeddings)
- [ ] Web UI for classification review
- [ ] Batch processing of multiple directories
- [ ] Integration with Calibre database
- [ ] OCR support for scanned PDFs

## License

MIT License - Free to use and modify

## Credits

- **FAST**: Faceted Application of Subject Terminology (OCLC)
- **OpenAlex**: Open catalog of scholarly works (OurResearch)
- **Sentence Transformers**: Hugging Face / UKPLab
- **Libraries**: rdflib, pandas, requests, tqdm, rich

## Support

For issues or questions:
1. Check `book_sorter.log` for error details
2. Review `classification_report.csv` for classification results
3. Test with `--dry-run --verbose` for debugging
4. Verify dependencies: `pip list | grep -E 'requests|rdflib|sentence-transformers'`

---

**Version**: 2.0
**Last Updated**: 2025-01-15
**Python**: 3.9+
**Status**: Production-Ready
