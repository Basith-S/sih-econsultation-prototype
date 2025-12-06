#!/usr/bin/env python3
"""
Normalize Raw Comments Script

Reads raw comments from data/raw/synthetic_comments_seed.txt and converts
them into structured JSONL format at data/processed/dataset.jsonl.
"""

import json
from pathlib import Path
from typing import Dict, Optional
from langdetect import detect, LangDetectException


def detect_language(text: str) -> str:
    """
    Detect language of text using langdetect.
    
    Args:
        text: Input text
        
    Returns:
        ISO 639-1 language code or 'unknown'
    """
    try:
        if not text or len(text.strip()) < 3:
            return 'unknown'
        return detect(text)
    except LangDetectException:
        return 'unknown'


def create_record(comment_id: int, text: str) -> Dict:
    """
    Create a structured record from raw comment text.
    
    Args:
        comment_id: Unique identifier for the comment
        text: Raw comment text
        
    Returns:
        Dictionary with structured comment data
    """
    language = detect_language(text)
    
    return {
        'id': comment_id,
        'text': text,
        'language': language,
        'created_at': None,
        'source': 'synthetic',
        'sentiment': None,
        'sentiment_intensity': None,
        'topic': None,
        'needs_human_review': False,
        'annotator_id': None
    }


def process_file(input_path: str, output_path: str) -> None:
    """
    Process raw comments file and output structured JSONL.
    
    Args:
        input_path: Path to input text file (one comment per line)
        output_path: Path to output JSONL file
    """
    input_file = Path(input_path)
    output_file = Path(output_path)
    
    # Create output directory if needed
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Check input file exists
    if not input_file.exists():
        print(f"Error: Input file not found: {input_path}")
        return
    
    # Counters
    total_lines = 0
    processed_count = 0
    skipped_count = 0
    
    print(f"Processing: {input_path}")
    print(f"Output to: {output_path}")
    print()
    
    # Read input and write output
    with open(input_file, 'r', encoding='utf-8') as in_f:
        with open(output_file, 'w', encoding='utf-8') as out_f:
            for line_num, line in enumerate(in_f, 1):
                total_lines += 1
                
                # Strip whitespace
                text = line.strip()
                
                # Skip empty lines
                if not text:
                    skipped_count += 1
                    continue
                
                # Create structured record
                record = create_record(line_num, text)
                
                # Write as JSONL
                out_f.write(json.dumps(record, ensure_ascii=False) + '\n')
                processed_count += 1
                
                # Progress indicator every 100 lines
                if processed_count % 100 == 0:
                    print(f"  Processed {processed_count} comments...")
    
    # Print summary
    print()
    print("=" * 60)
    print("PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Total lines read:       {total_lines}")
    print(f"Comments processed:     {processed_count}")
    print(f"Empty lines skipped:    {skipped_count}")
    print(f"Output file:            {output_path}")
    print("=" * 60)


def main():
    """Main entry point."""
    input_path = 'data/raw/synthetic_comments_seed.txt'
    output_path = 'data/processed/dataset.jsonl'
    
    process_file(input_path, output_path)


if __name__ == '__main__':
    main()
