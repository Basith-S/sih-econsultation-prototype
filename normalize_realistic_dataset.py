#!/usr/bin/env python3
"""
Normalize Realistic Synthetic Dataset to JSONL Format

Converts the hybrid-generated synthetic comments from plain text format
(one comment per line) into structured JSONL format for downstream processing.

Input:  data/raw/synthetic_comments_realistic.txt
Output: data/processed/dataset.jsonl

Usage:
    python normalize_realistic_dataset.py
"""

import json
import sys
import uuid
import re
from pathlib import Path
from typing import Dict, Optional
from collections import Counter


# ============================================================================
# CONFIGURATION
# ============================================================================

INPUT_FILE = 'data/raw/synthetic_comments_realistic.txt'
OUTPUT_FILE = 'data/processed/dataset.jsonl'

# Source identifier for this dataset
SOURCE_TAG = 'synthetic_hybrid_v1'


# ============================================================================
# LANGUAGE DETECTION
# ============================================================================

def has_devanagari(text: str) -> bool:
    """Check if text contains Devanagari script characters."""
    # Devanagari Unicode range: U+0900 to U+097F
    devanagari_pattern = re.compile(r'[\u0900-\u097F]')
    return bool(devanagari_pattern.search(text))


def has_english_chars(text: str) -> bool:
    """Check if text contains English alphabet characters."""
    return bool(re.search(r'[a-zA-Z]', text))


def detect_language(text: str) -> str:
    """
    Detect language of comment text.
    
    Returns:
        "hi" - Hindi (Devanagari script)
        "mixed" - Hinglish (Roman script with mixed Hindi/English)
        "en" - English
    
    Logic:
        - If contains Devanagari → Hindi
        - If Roman script and looks mixed (common Hindi words in Roman) → mixed
        - Otherwise → English
    """
    if has_devanagari(text):
        return "hi"
    
    # Check for common Hinglish markers (Roman transliteration)
    hinglish_markers = [
        'hai', 'hain', 'nahi', 'kya', 'yaar', 'bhai', 'nahin',
        'aur', 'kaise', 'kab', 'kahan', 'kyun', 'kyunki',
        'accha', 'theek', 'abhi', 'bahut', 'bohot'
    ]
    
    text_lower = text.lower()
    
    # Count Hinglish markers
    hinglish_count = sum(1 for marker in hinglish_markers if marker in text_lower.split())
    
    # If has English chars and 2+ Hinglish markers, consider it mixed
    if has_english_chars(text) and hinglish_count >= 2:
        return "mixed"
    
    # Check for transliterated patterns (simple heuristic)
    # Look for common Hindi words written in Roman script
    transliteration_patterns = [
        r'\bji\b', r'\bna\b', r'\bka\b', r'\bke\b', r'\bko\b',
        r'\bmein\b', r'\bse\b', r'\bpe\b'
    ]
    
    pattern_matches = sum(1 for pattern in transliteration_patterns 
                          if re.search(pattern, text_lower))
    
    if has_english_chars(text) and pattern_matches >= 1 and hinglish_count >= 1:
        return "mixed"
    
    # Default to English
    return "en"


# ============================================================================
# NORMALIZATION
# ============================================================================

def normalize_comment(text: str) -> Optional[Dict]:
    """
    Convert raw comment text to structured JSON object.
    
    Args:
        text: Raw comment string
    
    Returns:
        Dictionary with structured fields, or None if text is empty/invalid
    """
    # Strip whitespace
    text = text.strip()
    
    # Skip empty lines
    if not text:
        return None
    
    # Generate unique ID
    comment_id = str(uuid.uuid4())
    
    # Detect language
    language = detect_language(text)
    
    # Build structured record
    record = {
        "id": comment_id,
        "text": text,
        "language": language,
        "created_at": None,
        "source": SOURCE_TAG,
        "sentiment": None,
        "sentiment_intensity": None,
        "topic": None,
        "needs_human_review": False,
        "annotator_id": None
    }
    
    return record


# ============================================================================
# PROCESSING
# ============================================================================

def process_dataset(input_file: str, output_file: str) -> Dict[str, int]:
    """
    Process entire dataset from text to JSONL.
    
    Args:
        input_file: Path to input text file (one comment per line)
        output_file: Path to output JSONL file
    
    Returns:
        Statistics dictionary with counts and distributions
    """
    input_path = Path(input_file)
    output_path = Path(output_file)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Statistics
    stats = {
        'total_lines': 0,
        'empty_lines': 0,
        'processed': 0,
        'failed': 0
    }
    language_counts = Counter()
    
    print(f"📖 Reading from: {input_path}")
    print(f"📝 Writing to:   {output_path}")
    print()
    
    try:
        with open(input_path, 'r', encoding='utf-8') as infile, \
             open(output_path, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                stats['total_lines'] += 1
                
                # Normalize comment
                record = normalize_comment(line)
                
                if record is None:
                    stats['empty_lines'] += 1
                    continue
                
                try:
                    # Write JSONL (one JSON object per line)
                    json_line = json.dumps(record, ensure_ascii=False)
                    outfile.write(json_line + '\n')
                    
                    # Update statistics
                    stats['processed'] += 1
                    language_counts[record['language']] += 1
                    
                except Exception as e:
                    print(f"⚠️  Error processing line {line_num}: {e}")
                    stats['failed'] += 1
                    continue
    
    except FileNotFoundError:
        print(f"❌ Error: Input file not found: {input_path}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    
    # Add language distribution to stats
    stats['language_distribution'] = dict(language_counts)
    
    return stats


# ============================================================================
# MAIN
# ============================================================================

def print_summary(stats: Dict):
    """Print processing summary."""
    print("=" * 70)
    print("✅ PROCESSING COMPLETE")
    print("=" * 70)
    print(f"Total lines read:    {stats['total_lines']}")
    print(f"Empty lines skipped: {stats['empty_lines']}")
    print(f"Comments processed:  {stats['processed']}")
    print(f"Failed:              {stats['failed']}")
    print()
    print("Language Distribution:")
    
    lang_dist = stats.get('language_distribution', {})
    lang_names = {
        'en': 'English',
        'hi': 'Hindi (Devanagari)',
        'mixed': 'Hinglish (Mixed)'
    }
    
    for lang_code, count in sorted(lang_dist.items()):
        lang_name = lang_names.get(lang_code, lang_code)
        percentage = (count / stats['processed'] * 100) if stats['processed'] > 0 else 0
        print(f"  {lang_name:20} : {count:4} ({percentage:5.1f}%)")
    
    print("=" * 70)


def main():
    """Main entry point."""
    print()
    print("=" * 70)
    print("📊 Normalize Realistic Dataset to JSONL")
    print("=" * 70)
    print()
    
    # Process dataset
    stats = process_dataset(INPUT_FILE, OUTPUT_FILE)
    
    # Print summary
    print()
    print_summary(stats)
    print()
    print(f"💾 Output saved to: {OUTPUT_FILE}")
    print()


if __name__ == '__main__':
    main()
