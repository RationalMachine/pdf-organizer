#!/usr/bin/env python3
"""
Tag Original 67 Books - Add red color tag to the original 67 PDFs from Calibre
"""

import os
import sys
import csv
import subprocess
from pathlib import Path

def add_red_tag(file_path: str):
    """Add a red color tag to a file using osascript."""
    # Red tag in macOS (using the label index)
    script = f'''
    set theFile to POSIX file "{file_path}"
    tell application "Finder"
        set theItem to (theFile as alias)
        set label index of theItem to 2
    end tell
    '''

    try:
        subprocess.run(['osascript', '-e', script], check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error tagging {file_path}: {e}")
        return False

def tag_original_67_books(base_dir: str, report_file: str):
    """Tag the original 67 books with red color tag."""

    base_path = Path(base_dir)
    report_path = Path(report_file)

    if not report_path.exists():
        print(f"Error: Report file not found: {report_file}")
        return

    print(f"Reading original classification report: {report_file}")
    print(f"Tagging original 67 PDFs with RED color tag...")
    print()

    tagged_count = 0
    not_found_count = 0

    with open(report_path, 'r') as f:
        reader = csv.DictReader(f)

        for row in reader:
            file_name = row.get('File Name', '')

            # Find the file in the base directory (it's currently flattened)
            file_path = base_path / file_name

            if not file_path.exists():
                print(f"  Warning: File not found: {file_name}")
                not_found_count += 1
                continue

            # Add red color tag
            if add_red_tag(str(file_path)):
                tagged_count += 1
                print(f"  ✓ Tagged RED: {file_name}")
            else:
                not_found_count += 1

    print(f"\n{'='*60}")
    print(f"Red tagging complete!")
    print(f"{'='*60}")
    print(f"Successfully tagged: {tagged_count} files")
    print(f"Not found/Errors: {not_found_count} files")
    print()
    print("These 67 PDFs are now marked with RED tag (imported to Goodnotes 6)")

if __name__ == "__main__":
    base_dir = "/Users/aditya/Documents/PDF Reading/Non Fiction"
    report_file = "/Users/aditya/Documents/PDF Reading/Non Fiction/classification_report.csv"

    tag_original_67_books(base_dir, report_file)
