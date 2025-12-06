#!/usr/bin/env python3
"""
Label Studio Sample Preparation Script

Reads dataset.jsonl, samples comments by language, and creates a Label Studio
import file with balanced language representation.
"""

import json
import random
from pathlib import Path
from collections import Counter
from typing import List, Dict


def load_dataset(file_path: str) -> List[Dict]:
    """
    Load JSONL dataset.
    
    Args:
        file_path: Path to JSONL file
        
    Returns:
        List of record dictionaries
    """
    records = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def categorize_language(lang_code: str) -> str:
    """
    Categorize language code into English, Hindi, or mixed.
    
    Args:
        lang_code: ISO 639-1 language code
        
    Returns:
        Category: 'en', 'hi', or 'mixed'
    """
    if not lang_code or lang_code == 'unknown':
        return 'unknown'
    
    lang_code = lang_code.lower()
    
    if lang_code == 'en':
        return 'en'
    elif lang_code == 'hi':
        return 'hi'
    else:
        # Other languages might be detected as mixed or misclassified
        return 'mixed'


def group_by_language(records: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Group records by language category.
    
    Args:
        records: List of comment records
        
    Returns:
        Dictionary mapping language category to list of records
    """
    grouped = {'en': [], 'hi': [], 'mixed': [], 'unknown': []}
    
    for record in records:
        lang_code = record.get('language', 'unknown')
        category = categorize_language(lang_code)
        grouped[category].append(record)
    
    return grouped


def sample_records(grouped: Dict[str, List[Dict]], 
                   en_count: int = 200, 
                   hi_count: int = 100, 
                   mixed_count: int = 100) -> List[Dict]:
    """
    Sample records from each language group.
    
    Args:
        grouped: Dictionary of records grouped by language
        en_count: Number of English comments to sample
        hi_count: Number of Hindi comments to sample
        mixed_count: Number of mixed/Hinglish comments to sample
        
    Returns:
        List of sampled records
    """
    sampled = []
    
    # Sample English
    en_available = len(grouped['en'])
    en_sample_size = min(en_count, en_available)
    if en_sample_size > 0:
        sampled.extend(random.sample(grouped['en'], en_sample_size))
        print(f"  English: sampled {en_sample_size} of {en_available} available")
    else:
        print(f"  English: no records available")
    
    # Sample Hindi
    hi_available = len(grouped['hi'])
    hi_sample_size = min(hi_count, hi_available)
    if hi_sample_size > 0:
        sampled.extend(random.sample(grouped['hi'], hi_sample_size))
        print(f"  Hindi: sampled {hi_sample_size} of {hi_available} available")
    else:
        print(f"  Hindi: no records available")
    
    # Sample mixed/Hinglish - try mixed first, then unknown
    mixed_pool = grouped['mixed'] + grouped['unknown']
    mixed_available = len(mixed_pool)
    mixed_sample_size = min(mixed_count, mixed_available)
    if mixed_sample_size > 0:
        sampled.extend(random.sample(mixed_pool, mixed_sample_size))
        print(f"  Mixed/Hinglish: sampled {mixed_sample_size} of {mixed_available} available")
    else:
        print(f"  Mixed/Hinglish: no records available")
    
    return sampled


def create_label_studio_tasks(records: List[Dict]) -> List[Dict]:
    """
    Convert records to Label Studio task format.
    
    Args:
        records: List of comment records
        
    Returns:
        List of Label Studio task objects
    """
    tasks = []
    for record in records:
        task = {
            "data": {
                "text": record.get('text', '')
            },
            "meta": {
                "id": str(record.get('id', '')),
                "language": record.get('language', 'unknown')
            }
        }
        tasks.append(task)
    
    return tasks


def save_sample_ids(records: List[Dict], output_path: str) -> None:
    """
    Save the IDs of sampled records to a text file.
    
    Args:
        records: List of sampled records
        output_path: Path to output file
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        for record in records:
            f.write(f"{record.get('id', '')}\n")


def print_language_distribution(records: List[Dict]) -> None:
    """
    Print language distribution statistics.
    
    Args:
        records: List of records
    """
    languages = [record.get('language', 'unknown') for record in records]
    lang_counts = Counter(languages)
    
    print("\nLanguage Distribution in Sample:")
    print("-" * 40)
    for lang, count in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / len(records)) * 100
        print(f"  {lang:10} : {count:3} ({percentage:5.1f}%)")
    print("-" * 40)
    print(f"  Total      : {len(records)}")


def main():
    """Main entry point."""
    # Set random seed for reproducibility
    random.seed(42)
    
    # Paths
    input_path = 'data/processed/dataset.jsonl'
    output_json = 'label_tasks.json'
    output_ids = 'data/processed/labeling_sample_ids.txt'
    
    print("Label Studio Sample Preparation")
    print("=" * 60)
    print()
    
    # Load dataset
    print(f"Loading dataset from: {input_path}")
    records = load_dataset(input_path)
    print(f"  Loaded {len(records)} records")
    print()
    
    # Group by language
    print("Grouping by language...")
    grouped = group_by_language(records)
    print(f"  English: {len(grouped['en'])} records")
    print(f"  Hindi: {len(grouped['hi'])} records")
    print(f"  Mixed/Other: {len(grouped['mixed']) + len(grouped['unknown'])} records")
    print()
    
    # Sample records
    print("Sampling records...")
    sampled = sample_records(grouped, en_count=200, hi_count=100, mixed_count=100)
    print()
    
    # Create Label Studio tasks
    print("Creating Label Studio tasks...")
    tasks = create_label_studio_tasks(sampled)
    print(f"  Created {len(tasks)} tasks")
    print()
    
    # Save Label Studio JSON
    print(f"Saving Label Studio tasks to: {output_json}")
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)
    print("  ✓ Saved")
    print()
    
    # Save sample IDs
    print(f"Saving sample IDs to: {output_ids}")
    save_sample_ids(sampled, output_ids)
    print("  ✓ Saved")
    print()
    
    # Print statistics
    print_language_distribution(sampled)
    print()
    print("=" * 60)
    print("✓ Preparation complete!")
    print()
    print("Next steps:")
    print("  1. Import label_tasks.json into Label Studio")
    print("  2. Configure the labeling interface")
    print("  3. Start annotating!")


if __name__ == '__main__':
    main()
