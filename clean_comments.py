#!/usr/bin/env python3
"""
Data Cleaning Script for E-Consultation Comments

Reads raw comment files from data/raw/, anonymizes PII, normalizes timestamps,
detects language, and outputs cleaned data to data/processed/dataset.jsonl
"""

import os
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from uuid import uuid4
from langdetect import detect, LangDetectException


def anonymize_email(text: str) -> str:
    """
    Anonymize email addresses in text by replacing with [EMAIL_REDACTED].
    
    Args:
        text: Input text potentially containing email addresses
        
    Returns:
        Text with emails replaced
    """
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.sub(email_pattern, '[EMAIL_REDACTED]', text)


def anonymize_user_id(text: str) -> str:
    """
    Anonymize user IDs that look like user123, userid_456, etc.
    
    Args:
        text: Input text potentially containing user IDs
        
    Returns:
        Text with user IDs replaced
    """
    user_id_pattern = r'\buser[_-]?id[_-]?\d+\b|\buser[_-]?\d+\b'
    return re.sub(user_id_pattern, '[USER_ID_REDACTED]', text, flags=re.IGNORECASE)


def anonymize_text(text: str) -> str:
    """
    Apply all anonymization rules to text.
    
    Args:
        text: Input text
        
    Returns:
        Anonymized text
    """
    text = anonymize_email(text)
    text = anonymize_user_id(text)
    return text


def normalize_timestamp(timestamp: Any) -> Optional[str]:
    """
    Normalize various timestamp formats to ISO 8601.
    
    Args:
        timestamp: Timestamp in various formats (string, int, datetime)
        
    Returns:
        ISO 8601 formatted timestamp string or None if parsing fails
    """
    if not timestamp:
        return None
    
    # If already a datetime object
    if isinstance(timestamp, datetime):
        return timestamp.isoformat()
    
    # Try parsing common formats
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d %H:%M:%S.%f',
        '%Y-%m-%dT%H:%M:%S.%f',
        '%Y/%m/%d %H:%M:%S',
        '%d-%m-%Y %H:%M:%S',
        '%d/%m/%Y %H:%M:%S',
        '%Y-%m-%d',
        '%d-%m-%Y',
    ]
    
    timestamp_str = str(timestamp).strip()
    
    # Try parsing with known formats
    for fmt in formats:
        try:
            dt = datetime.strptime(timestamp_str, fmt)
            return dt.isoformat()
        except ValueError:
            continue
    
    # Try parsing ISO format directly
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.isoformat()
    except ValueError:
        pass
    
    # If all else fails, use current timestamp
    return datetime.now().isoformat()


def detect_language_safe(text: str) -> str:
    """
    Detect language of text using langdetect with error handling.
    
    Args:
        text: Text to detect language for
        
    Returns:
        ISO 639-1 language code or 'unknown'
    """
    try:
        if not text or len(text.strip()) < 3:
            return 'unknown'
        return detect(text)
    except LangDetectException:
        return 'unknown'


def read_csv_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    Read records from a CSV file.
    
    Args:
        file_path: Path to CSV file
        
    Returns:
        List of dictionaries representing records
    """
    records = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(dict(row))
    except Exception as e:
        print(f"Error reading CSV {file_path}: {e}")
    return records


def read_json_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    Read records from a JSON file (array or JSONL format).
    
    Args:
        file_path: Path to JSON file
        
    Returns:
        List of dictionaries representing records
    """
    records = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return records
            
            # Try parsing as JSON array
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    records = data
                elif isinstance(data, dict):
                    records = [data]
            except json.JSONDecodeError:
                # Try parsing as JSONL
                for line in content.split('\n'):
                    line = line.strip()
                    if line:
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
    except Exception as e:
        print(f"Error reading JSON {file_path}: {e}")
    return records


def extract_text_field(record: Dict[str, Any]) -> Optional[str]:
    """
    Extract text field from record, trying common field names.
    
    Args:
        record: Dictionary containing record data
        
    Returns:
        Extracted text or None
    """
    text_fields = ['text', 'comment', 'raw_text', 'content', 'message', 'body']
    for field in text_fields:
        if field in record and record[field]:
            return str(record[field]).strip()
    return None


def extract_timestamp_field(record: Dict[str, Any]) -> Optional[str]:
    """
    Extract timestamp field from record, trying common field names.
    
    Args:
        record: Dictionary containing record data
        
    Returns:
        Extracted timestamp or None
    """
    timestamp_fields = ['timestamp', 'created_at', 'date', 'time', 'datetime', 'created']
    for field in timestamp_fields:
        if field in record and record[field]:
            return record[field]
    return None


def process_record(record: Dict[str, Any], source: str) -> Optional[Dict[str, Any]]:
    """
    Process a single record: anonymize, normalize, and format.
    
    Args:
        record: Raw record dictionary
        source: Source file name
        
    Returns:
        Cleaned record or None if text is empty
    """
    # Extract text
    text = extract_text_field(record)
    if not text or len(text.strip()) == 0:
        return None
    
    # Anonymize text
    text = anonymize_text(text)
    
    # Extract and normalize timestamp
    timestamp_raw = extract_timestamp_field(record)
    created_at = normalize_timestamp(timestamp_raw)
    
    # Detect language
    language = detect_language_safe(text)
    
    # Generate ID if not present
    record_id = record.get('id') or record.get('comment_id') or str(uuid4())
    
    # Build cleaned record
    cleaned = {
        'id': str(record_id),
        'text': text,
        'language': language,
        'created_at': created_at,
        'source': source,
        'sentiment': None,
        'sentiment_intensity': None,
        'topic': None,
        'needs_human_review': False,
        'annotator_id': None
    }
    
    return cleaned


def process_all_files(input_dir: str, output_file: str) -> None:
    """
    Process all CSV and JSON files from input directory and write to output JSONL.
    
    Args:
        input_dir: Directory containing raw data files
        output_file: Output JSONL file path
    """
    input_path = Path(input_dir)
    output_path = Path(output_file)
    
    # Create output directory if it doesn't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Counters
    total_processed = 0
    total_skipped = 0
    files_processed = 0
    
    print(f"Starting data cleaning process...")
    print(f"Input directory: {input_path}")
    print(f"Output file: {output_path}")
    print()
    
    # Collect all input files
    csv_files = list(input_path.glob('*.csv'))
    json_files = list(input_path.glob('*.json'))
    all_files = csv_files + json_files
    
    if not all_files:
        print(f"No CSV or JSON files found in {input_dir}")
        return
    
    # Open output file for writing
    with open(output_path, 'w', encoding='utf-8') as out_f:
        # Process each file
        for file_path in all_files:
            print(f"Processing: {file_path.name}")
            
            # Read records based on file type
            if file_path.suffix == '.csv':
                records = read_csv_file(file_path)
            else:
                records = read_json_file(file_path)
            
            if not records:
                print(f"  No records found in {file_path.name}")
                continue
            
            files_processed += 1
            file_processed = 0
            file_skipped = 0
            
            # Process each record
            for record in records:
                cleaned = process_record(record, file_path.name)
                if cleaned:
                    out_f.write(json.dumps(cleaned, ensure_ascii=False) + '\n')
                    file_processed += 1
                    total_processed += 1
                else:
                    file_skipped += 1
                    total_skipped += 1
            
            print(f"  Processed: {file_processed}, Skipped: {file_skipped}")
    
    # Print summary
    print()
    print("=" * 60)
    print("PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Files processed: {files_processed}")
    print(f"Total records processed: {total_processed}")
    print(f"Total records skipped (empty text): {total_skipped}")
    print(f"Output written to: {output_path}")
    print("=" * 60)


def main():
    """Main entry point for the script."""
    input_directory = 'data/raw'
    output_file = 'data/processed/dataset.jsonl'
    
    process_all_files(input_directory, output_file)


if __name__ == '__main__':
    main()
