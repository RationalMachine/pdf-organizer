#!/bin/bash
# Monitor PDF move and automatically run organizer when complete

GOODNOTES_DIR="/Users/aditya/Documents/PDF Reading/Non Fiction"
EXPECTED_TOTAL=1161  # Actual count (67 original + 1094 from Books, 5 duplicates skipped)

echo "Monitoring PDF move progress..."
echo "Target: $EXPECTED_TOTAL PDFs"
echo ""

while true; do
    current_count=$(find "$GOODNOTES_DIR" -name "*.pdf" -type f | wc -l | tr -d ' ')
    echo "[$(date '+%H:%M:%S')] Current: $current_count / $EXPECTED_TOTAL PDFs"

    if [ "$current_count" -ge "$EXPECTED_TOTAL" ]; then
        echo ""
        echo "✓ Move complete! Found $current_count PDFs"
        echo "Starting academic organizer..."
        echo ""

        cd "/Users/aditya/Documents/Scripts/PDF Organizer"
        source academic_env/bin/activate
        python3 academic_book_organizer_offline.py --live --threshold 0.01

        echo ""
        echo "✓ Organization complete!"
        echo ""
        echo "Tagging matched books with 'matched' Finder tag..."
        python3 tag_matched_books.py

        echo ""
        echo "✓ All tasks complete!"

        # Kill caffeinate to restore normal sleep behavior
        echo "Restoring normal sleep settings..."
        pkill -f "caffeinate -d -i -m -u"

        echo "✓ Sleep settings restored. MacBook can sleep normally now."
        break
    fi

    sleep 60  # Check every minute
done
