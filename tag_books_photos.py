#!/usr/bin/env python3
"""
Script to tag photos containing books or bookshelves in macOS Photos library
Uses Claude AI for image analysis and macOS Finder tags
"""

import os
import sys
import subprocess
import glob
from pathlib import Path
import anthropic
import base64
from typing import List, Tuple

# Configuration
PHOTOS_LIBRARY = "/Users/aditya/Pictures/Photos Library.photoslibrary"
TAG_NAME = "books"
API_KEY = os.environ.get("ANTHROPIC_API_KEY")

def get_photo_files(library_path: str) -> List[str]:
    """Get all photo files from the Photos library"""
    # Photos are stored in the Masters or Originals directory
    search_paths = [
        os.path.join(library_path, "Masters", "**", "*"),
        os.path.join(library_path, "Originals", "**", "*"),
    ]

    photo_extensions = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.tiff', '.tif'}
    photo_files = []

    for search_path in search_paths:
        if os.path.exists(os.path.dirname(search_path.replace("**/*", ""))):
            for file_path in glob.glob(search_path, recursive=True):
                if os.path.isfile(file_path):
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in photo_extensions:
                        photo_files.append(file_path)

    return photo_files

def encode_image(image_path: str) -> Tuple[str, str]:
    """Encode image to base64 and determine media type"""
    ext = os.path.splitext(image_path)[1].lower()

    # Map extensions to media types
    media_type_map = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }

    media_type = media_type_map.get(ext, 'image/jpeg')

    with open(image_path, 'rb') as f:
        image_data = base64.standard_b64encode(f.read()).decode('utf-8')

    return image_data, media_type

def analyze_image_for_books(image_path: str, client: anthropic.Anthropic) -> bool:
    """Use Claude to analyze if image contains books or bookshelves"""
    try:
        # Skip HEIC files for now (need conversion)
        ext = os.path.splitext(image_path)[1].lower()
        if ext in {'.heic', '.heif'}:
            print(f"  Skipping HEIC file (conversion needed): {os.path.basename(image_path)}")
            return False

        image_data, media_type = encode_image(image_path)

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": "Does this image contain books or bookshelves with visible books? Answer with only 'yes' or 'no'."
                        }
                    ],
                }
            ],
        )

        response = message.content[0].text.strip().lower()
        return 'yes' in response

    except Exception as e:
        print(f"  Error analyzing {os.path.basename(image_path)}: {e}")
        return False

def add_finder_tag(file_path: str, tag: str) -> bool:
    """Add a Finder tag to a file using macOS tagging"""
    try:
        # Use the 'tag' command (might need to install via brew install tag)
        # Or use osascript/AppleScript
        script = f'''
        use framework "Foundation"
        use scripting additions

        set posixPath to "{file_path}"
        set theFile to POSIX file posixPath
        set theURL to current application's NSURL's fileURLWithPath:posixPath
        set tagArray to current application's NSArray's arrayWithObject:"{tag}"

        set currentTags to theURL's getResourceValue:(reference) forKey:(current application's NSURLTagNamesKey) |error|:(missing value)
        if currentTags is not missing value then
            set currentTagList to item 2 of currentTags
            if currentTagList is not missing value then
                set combinedTags to (currentTagList's arrayByAddingObjectsFromArray:tagArray)
                set tagArray to combinedTags
            end if
        end if

        theURL's setResourceValue:tagArray forKey:(current application's NSURLTagNamesKey) |error|:(missing value)
        '''

        result = subprocess.run(
            ['osascript', '-l', 'JavaScript', '-e', script],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            # Fallback to simpler AppleScript
            simple_script = f'''
            tell application "Finder"
                set theFile to POSIX file "{file_path}" as alias
                set tags of theFile to (get tags of theFile) & "{tag}"
            end tell
            '''
            result = subprocess.run(
                ['osascript', '-e', simple_script],
                capture_output=True,
                text=True
            )

        return result.returncode == 0

    except Exception as e:
        print(f"  Error tagging file: {e}")
        return False

def main():
    if not API_KEY:
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        print("Please set it with: export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    print(f"Searching for photos in: {PHOTOS_LIBRARY}")
    photo_files = get_photo_files(PHOTOS_LIBRARY)

    if not photo_files:
        print("No photos found in the library")
        sys.exit(1)

    print(f"Found {len(photo_files)} photos to analyze\n")

    client = anthropic.Anthropic(api_key=API_KEY)

    tagged_count = 0

    for i, photo_path in enumerate(photo_files, 1):
        print(f"[{i}/{len(photo_files)}] Analyzing: {os.path.basename(photo_path)}")

        if analyze_image_for_books(photo_path, client):
            print(f"  ✓ Contains books! Adding tag...")
            if add_finder_tag(photo_path, TAG_NAME):
                print(f"  ✓ Tagged successfully")
                tagged_count += 1
            else:
                print(f"  ✗ Failed to add tag")
        else:
            print(f"  - No books detected")

        print()

    print(f"\nComplete! Tagged {tagged_count} photos with '{TAG_NAME}'")

if __name__ == "__main__":
    main()
