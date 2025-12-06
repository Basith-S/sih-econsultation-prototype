#!/usr/bin/env python3
"""
Labeled Data Statistics Script

Reads labeled data from data/processed/labeled_sample.jsonl and prints:
- Counts per sentiment label
- Percentage per language
- Top 10 longest comments
- Validation of label values

Exits with non-zero status if invalid labels are found.
"""

import json
import sys
from pathlib import Path
from collections import Counter
from typing import Dict, List, Tuple


# Valid label values
VALID_SENTIMENTS = {'positive', 'neutral', 'negative', None}
VALID_INTENSITIES = {'0', '1', '2', 0, 1, 2, None}
VALID_REVIEW_FLAGS = {True, False, 'true', 'false', None}


def load_data(file_path: str) -> List[Dict]:
    """
    Load JSONL data from file.
    
    Args:
        file_path: Path to JSONL file
        
    Returns:
        List of record dictionaries
    """
    records = []
    path = Path(file_path)
    
    if not path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line:
                    try:
                        record = json.loads(line)
                        records.append(record)
                    except json.JSONDecodeError as e:
                        print(f"Warning: Invalid JSON on line {line_num}: {e}")
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    
    return records


def validate_labels(records: List[Dict]) -> Tuple[List[str], int]:
    """
    Validate that all labels are in allowed sets.
    
    Args:
        records: List of record dictionaries
        
    Returns:
        Tuple of (error messages, count of invalid records)
    """
    errors = []
    invalid_count = 0
    
    for idx, record in enumerate(records, 1):
        record_errors = []
        
        # Validate sentiment
        sentiment = record.get('sentiment')
        if sentiment not in VALID_SENTIMENTS:
            record_errors.append(f"Invalid sentiment: '{sentiment}'")
        
        # Validate sentiment_intensity
        intensity = record.get('sentiment_intensity')
        if intensity not in VALID_INTENSITIES:
            record_errors.append(f"Invalid sentiment_intensity: '{intensity}'")
        
        # Validate needs_human_review
        review_flag = record.get('needs_human_review')
        if review_flag not in VALID_REVIEW_FLAGS:
            record_errors.append(f"Invalid needs_human_review: '{review_flag}'")
        
        if record_errors:
            invalid_count += 1
            comment_preview = record.get('text', '')[:50]
            errors.append(f"Record {idx} ('{comment_preview}...'): {', '.join(record_errors)}")
    
    return errors, invalid_count


def analyze_sentiment(records: List[Dict]) -> Counter:
    """
    Count records by sentiment label.
    
    Args:
        records: List of record dictionaries
        
    Returns:
        Counter object with sentiment counts
    """
    sentiments = [r.get('sentiment', 'missing') for r in records]
    return Counter(sentiments)


def analyze_language(records: List[Dict]) -> Dict[str, float]:
    """
    Calculate percentage distribution by language.
    
    Args:
        records: List of record dictionaries
        
    Returns:
        Dictionary mapping language to percentage
    """
    languages = [r.get('language', 'unknown') for r in records]
    lang_counts = Counter(languages)
    total = len(records)
    
    if total == 0:
        return {}
    
    return {lang: (count / total) * 100 for lang, count in lang_counts.items()}


def get_longest_comments(records: List[Dict], n: int = 10) -> List[Tuple[int, str]]:
    """
    Get the n longest comments by character count.
    
    Args:
        records: List of record dictionaries
        n: Number of top comments to return
        
    Returns:
        List of tuples (length, text)
    """
    comments = [(len(r.get('text', '')), r.get('text', '')) for r in records]
    comments.sort(reverse=True, key=lambda x: x[0])
    return comments[:n]


def print_report(records: List[Dict]) -> None:
    """
    Print comprehensive statistics report.
    
    Args:
        records: List of record dictionaries
    """
    total = len(records)
    
    print("=" * 70)
    print("LABELED DATA STATISTICS REPORT")
    print("=" * 70)
    print(f"\nTotal Records: {total}")
    
    if total == 0:
        print("\nNo records found in file.")
        return
    
    # Sentiment distribution
    print("\n" + "-" * 70)
    print("SENTIMENT DISTRIBUTION")
    print("-" * 70)
    sentiment_counts = analyze_sentiment(records)
    for sentiment in ['positive', 'neutral', 'negative', 'missing', None]:
        count = sentiment_counts.get(sentiment, 0)
        percentage = (count / total) * 100 if total > 0 else 0
        label = sentiment if sentiment else '(null)'
        print(f"  {label:12} : {count:5} ({percentage:5.1f}%)")
    
    # Check for unexpected sentiments
    unexpected = set(sentiment_counts.keys()) - {'positive', 'neutral', 'negative', 'missing', None}
    if unexpected:
        print(f"\n  Unexpected values: {unexpected}")
    
    # Language distribution
    print("\n" + "-" * 70)
    print("LANGUAGE DISTRIBUTION")
    print("-" * 70)
    lang_percentages = analyze_language(records)
    for lang, percentage in sorted(lang_percentages.items(), key=lambda x: x[1], reverse=True):
        count = sum(1 for r in records if r.get('language') == lang)
        print(f"  {lang:12} : {count:5} ({percentage:5.1f}%)")
    
    # Longest comments
    print("\n" + "-" * 70)
    print("TOP 10 LONGEST COMMENTS")
    print("-" * 70)
    longest = get_longest_comments(records, 10)
    for idx, (length, text) in enumerate(longest, 1):
        preview = text[:80].replace('\n', ' ')
        if len(text) > 80:
            preview += "..."
        print(f"  {idx:2}. Length {length:4} chars: {preview}")
    
    # Additional statistics
    print("\n" + "-" * 70)
    print("ADDITIONAL STATISTICS")
    print("-" * 70)
    
    # Intensity distribution
    intensities = [r.get('sentiment_intensity') for r in records]
    intensity_counts = Counter(intensities)
    print("\nSentiment Intensity:")
    for intensity in [0, '0', 1, '1', 2, '2', None]:
        count = intensity_counts.get(intensity, 0)
        if count > 0:
            label = str(intensity) if intensity is not None else '(null)'
            percentage = (count / total) * 100
            print(f"  Level {label:5} : {count:5} ({percentage:5.1f}%)")
    
    # Review flag distribution
    review_flags = [r.get('needs_human_review') for r in records]
    review_counts = Counter(review_flags)
    print("\nNeeds Human Review:")
    for flag, count in review_counts.items():
        percentage = (count / total) * 100
        label = str(flag)
        print(f"  {label:10} : {count:5} ({percentage:5.1f}%)")
    
    # Topic distribution (top 10)
    topics = [r.get('topic') for r in records if r.get('topic')]
    if topics:
        topic_counts = Counter(topics)
        print("\nTop 10 Topics:")
        for topic, count in topic_counts.most_common(10):
            percentage = (count / total) * 100
            print(f"  {topic:20} : {count:5} ({percentage:5.1f}%)")
    
    print("\n" + "=" * 70)


def main():
    """Main entry point."""
    file_path = 'data/processed/labeled_sample.jsonl'
    
    print(f"Loading data from: {file_path}\n")
    records = load_data(file_path)
    
    # Validate labels
    print("Validating label values...")
    errors, invalid_count = validate_labels(records)
    
    if errors:
        print(f"\n⚠️  VALIDATION ERRORS FOUND: {invalid_count} invalid record(s)\n")
        for error in errors[:20]:  # Show first 20 errors
            print(f"  • {error}")
        if len(errors) > 20:
            print(f"  ... and {len(errors) - 20} more errors")
        print("\n" + "=" * 70)
    else:
        print("✓ All labels are valid\n")
    
    # Print statistics report
    print_report(records)
    
    # Exit with error code if validation failed
    if invalid_count > 0:
        print(f"\n❌ Exiting with error: {invalid_count} invalid record(s) found")
        sys.exit(1)
    else:
        print("\n✓ All validations passed")
        sys.exit(0)


if __name__ == '__main__':
    main()
