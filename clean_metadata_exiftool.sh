#!/bin/bash
# PDF Metadata Cleaner using exiftool
# Cleans metadata for all PDFs in specified directory

STAGING_DIR="/Users/aditya/Desktop/Staging"
SUCCESS=0
ERRORS=0

echo "========================================================================"
echo "PDF Metadata Cleaner (exiftool version)"
echo "========================================================================"
echo ""

cd "$STAGING_DIR" || exit 1

# Count total PDFs
TOTAL=$(find . -maxdepth 1 -name "*.pdf" | wc -l | xargs)
echo "Found $TOTAL PDF files in $STAGING_DIR"
echo ""

# Process each PDF
for pdf in *.pdf; do
    [ -e "$pdf" ] || continue

    echo "Processing: $pdf"

    # Extract title and author from filename
    filename="${pdf%.pdf}"

    # Remove common prefixes like [Fortress 32], [Lecture notes], etc.
    filename=$(echo "$filename" | sed -E 's/^\[.*?\] *//')

    # Remove source suffixes like "- libgen.li", "-- Anna's Archive"
    filename=$(echo "$filename" | sed -E "s/ *-- *[Aa]nna'?s Archive.*//" | sed -E 's/ *- *libgen\.li.*//')

    # Remove hash patterns
    filename=$(echo "$filename" | sed -E 's/ *-- *[0-9a-f]{32} *--.*//')
    filename=$(echo "$filename" | sed -E 's/ *-- *[0-9]{10,}.*//')
    filename=$(echo "$filename" | sed -E 's/ *-- *[0-9]{4} *--.*//')

    # Extract title and author
    if echo "$filename" | grep -q ' -- '; then
        # Pattern: "Title -- Author -- ..."
        TITLE=$(echo "$filename" | cut -d '-' -f 1 | sed 's/ *$//')
        AUTHOR=$(echo "$filename" | cut -d '-' -f 3 | sed 's/^ *//' | sed 's/ *$//')
    elif echo "$filename" | grep -q ' - '; then
        # Pattern: "Title - Author" or "Author - Title"
        PART1=$(echo "$filename" | cut -d '-' -f 1 | sed 's/ *$//')
        PART2=$(echo "$filename" | cut -d '-' -f 2 | sed 's/^ *//' | sed 's/ *$//')

        # Assume first part is title if it's longer or not all caps
        if [ ${#PART1} -gt 15 ]; then
            TITLE="$PART1"
            AUTHOR="$PART2"
        else
            TITLE="$PART2"
            AUTHOR="$PART1"
        fi
    else
        # Just use filename as title
        TITLE="$filename"
        AUTHOR=""
    fi

    # Clean up author (remove "Unknown")
    if [ "$AUTHOR" = "Unknown" ] || [ "$AUTHOR" = "unknown" ]; then
        AUTHOR=""
    fi

    # Remove "Unknown" from title
    TITLE=$(echo "$TITLE" | sed -E 's/ *- *[Uu]nknown *$//')

    # Build exiftool command
    CMD="exiftool -overwrite_original -Title=\"$TITLE\""

    if [ -n "$AUTHOR" ]; then
        CMD="$CMD -Author=\"$AUTHOR\""
    fi

    # Clear unwanted metadata
    CMD="$CMD -Creator= -Producer= -Subject= -Keywords= \"$pdf\""

    # Execute
    if eval $CMD > /dev/null 2>&1; then
        echo "  Title:  $TITLE"
        [ -n "$AUTHOR" ] && echo "  Author: $AUTHOR"
        echo "  Status: ✓ Cleaned"
        ((SUCCESS++))
    else
        echo "  Status: ✗ ERROR"
        ((ERRORS++))
    fi
    echo ""
done

echo "========================================================================"
echo "Summary:"
echo "  Successfully cleaned: $SUCCESS files"
echo "  Errors: $ERRORS files"
echo "  Total: $TOTAL files"
echo "========================================================================"
