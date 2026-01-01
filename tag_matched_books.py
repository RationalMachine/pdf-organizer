#!/usr/bin/env python3
"""
Tag Matched Books - Add macOS Finder 'matched' tag to successfully classified PDFs
"""

import os
import sys
import csv
import subprocess
from pathlib import Path
from typing import List

def add_finder_tag(file_path: str, tag: str):
    """Add a Finder tag to a file using osascript."""
    script = f'''
    set theFile to POSIX file "{file_path}"
    set theTag to "{tag}"
    tell application "Finder"
        set theItem to (theFile as alias)
        set theTags to value of attribute "com.apple.metadata:_kMDItemUserTags" of theItem
        if theTags is missing value then
            set theTags to {{}}
        end if
        if theTags does not contain theTag then
            set end of theTags to theTag
            set value of attribute "com.apple.metadata:_kMDItemUserTags" of theItem to theTags
        end if
    end tell
    '''

    try:
        subprocess.run(['osascript', '-e', script], check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error tagging {file_path}: {e}")
        return False

def tag_matched_books(base_dir: str, report_file: str):
    """Tag all successfully classified books from the classification report."""

    base_path = Path(base_dir)
    report_path = Path(report_file)

    if not report_path.exists():
        print(f"Error: Report file not found: {report_file}")
        return

    print(f"Reading classification report: {report_file}")

    tagged_count = 0
    skipped_count = 0
    error_count = 0

    with open(report_path, 'r') as f:
        reader = csv.DictReader(f)

        for row in reader:
            subject = row.get('Subject', '')
            subgenre = row.get('Subgenre', '')
            status = row.get('Status', '')
            file_name = row.get('File Name', '')

            # Skip unsorted/low confidence books
            if subject == 'Unsorted' or subgenre == 'LowConfidence':
                skipped_count += 1
                continue

            # Skip if not successfully moved
            if status != 'Moved':
                skipped_count += 1
                continue

            # Find the file
            file_path = base_path / subject / subgenre / file_name

            if not file_path.exists():
                print(f"  Warning: File not found: {file_path}")
                error_count += 1
                continue

            # Add the 'matched' tag
            if add_finder_tag(str(file_path), 'matched'):
                tagged_count += 1
                print(f"  ✓ Tagged: {file_name}")
            else:
                error_count += 1

    print(f"\n{'='*60}")
    print(f"Tagging complete!")
    print(f"{'='*60}")
    print(f"Successfully tagged: {tagged_count} files")
    print(f"Skipped (unsorted): {skipped_count} files")
    print(f"Errors: {error_count} files")

if __name__ == "__main__":
    base_dir = "/Users/aditya/Documents/PDF Reading/Non Fiction"
    report_file = "/Users/aditya/Documents/PDF Reading/Non Fiction/classification_report.csv"

    tag_matched_books(base_dir, report_file)
