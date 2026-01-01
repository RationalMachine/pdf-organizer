# Quick Start Guide - Academic Book Organizer

## 5-Minute Setup

### Step 1: Install Dependencies

```bash
cd /Users/aditya

# Create virtual environment
python3 -m venv academic_env
source academic_env/bin/activate

# Install required packages
pip install -r requirements_academic_organizer.txt
```

**Note**: First install will download ~1 GB of packages (PyTorch, transformers, etc.)

### Step 2: Test with Dry Run

```bash
# Preview classification without moving files
python3 academic_book_organizer.py --dry-run --max-concepts 500
```

This will:
- Download FAST dataset (~800 MB) - **one-time only**
- Fetch OpenAlex concepts via API
- Classify your 67 PDFs
- Show preview without moving files
- Generate `classification_report.csv`

**Expected time**: ~15-20 minutes (first run with downloads)

### Step 3: Review Results

```bash
# Check the classification report
open classification_report.csv

# Check logs
tail -50 book_sorter.log
```

### Step 4: Run Live (Move Files)

```bash
# Actually organize the books
python3 academic_book_organizer.py
```

**Expected time**: ~2-3 minutes (uses cached data)

## What Happens?

### Before:
```
/Users/aditya/Downloads/Copy to Goodnotes/
├── Medieval Russia - Martin.pdf
├── War in Ukraine Vol 6 - Cooper.pdf
├── Augustus - Galinsky.pdf
├── Strategy Bridge - Gray.pdf
└── ... (63 more PDFs)
```

### After:
```
/Users/aditya/Downloads/Copy to Goodnotes/
├── History/
│   ├── Medieval History/
│   │   └── Medieval Russia - Martin.pdf
│   └── Ancient History/
│       └── Augustus - Galinsky.pdf
├── Military Studies/
│   ├── Modern Warfare/
│   │   └── War in Ukraine Vol 6 - Cooper.pdf
│   └── Strategy/
│       └── Strategy Bridge - Gray.pdf
├── Political Science/
│   └── ...
└── Unsorted/
    └── LowConfidence/
        └── [low confidence books]
```

## Faster Testing Mode

If you want to test quickly without downloading full datasets:

```bash
# Use limited concepts for faster testing
python3 academic_book_organizer.py --dry-run --max-concepts 100

# After first run, skip downloads and use cache
python3 academic_book_organizer.py --dry-run --skip-download
```

## Common Issues

### "ModuleNotFoundError"
```bash
# Make sure virtual environment is activated
source academic_env/bin/activate
pip install -r requirements_academic_organizer.txt
```

### "Out of memory"
```bash
# Limit dataset size
python3 academic_book_organizer.py --max-concepts 1000 --dry-run
```

### Downloads interrupted
```bash
# Script auto-resumes! Just re-run:
python3 academic_book_organizer.py --dry-run
```

## Next Steps

1. Review `classification_report.csv` to see how books were classified
2. Check `book_sorter.log` for detailed execution logs
3. Adjust `CONFIDENCE_THRESHOLD` in script if needed (default: 0.5)
4. Re-run without `--dry-run` when satisfied with preview

## Pro Tips

- **First time users**: Use `--max-concepts 500` for faster testing
- **Subsequent runs**: Data is cached, runs finish in ~2-3 minutes
- **Low confidence books**: Check `Unsorted/LowConfidence/` folder
- **Custom directory**: Use `--directory /path/to/books/`

## Timeline Summary

| Task | First Run | Subsequent Runs |
|------|-----------|-----------------|
| Download FAST | ~10 min | 0 sec (cached) |
| Parse FAST | ~8 min | 10 sec (cached) |
| Fetch OpenAlex | ~3 min | 0 sec (cached) |
| Load Model | ~30 sec | ~30 sec |
| Classify 67 books | ~2 min | ~2 min |
| **TOTAL** | **~25 min** | **~3 min** |

---

**Ready to start?** Run:
```bash
source academic_env/bin/activate
python3 academic_book_organizer.py --dry-run --max-concepts 500
```
