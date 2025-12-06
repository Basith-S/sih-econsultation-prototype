#!/usr/bin/env python3
"""
Auto-Label Dataset with Sentiment Classification

Uses a multilingual transformer model to automatically label comments with:
- Sentiment (positive/neutral/negative)
- Intensity (0-2)
- Needs human review flag

Input:  data/processed/dataset.jsonl
Output: data/processed/labeled_sample.jsonl

Usage:
    python auto_label_dataset.py
    
    # Label only first N comments
    python auto_label_dataset.py --limit 100
    
    # Use different model
    python auto_label_dataset.py --model cardiffnlp/twitter-xlm-roberta-base-sentiment
"""

import json
import sys
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import Counter
import argparse

try:
    from transformers import pipeline
    import torch
except ImportError:
    print("❌ Error: transformers library not installed")
    print("Install with: pip install transformers torch")
    sys.exit(1)


# ============================================================================
# CONFIGURATION
# ============================================================================

INPUT_FILE = 'data/processed/dataset.jsonl'
OUTPUT_FILE = 'data/processed/labeled_sample.jsonl'

# Model configuration
DEFAULT_MODEL = 'cardiffnlp/twitter-xlm-roberta-base-sentiment'
# Alternative models:
# - "xlm-roberta-large" (very large, slow but accurate)
# - "cardiffnlp/twitter-xlm-roberta-base-sentiment" (balanced, multilingual)
# - "nlptown/bert-base-multilingual-uncased-sentiment" (5-star ratings)

# Sentiment thresholds
NEUTRAL_THRESHOLD = 0.25  # If |pos - neg| < this, classify as neutral
HIGH_CONFIDENCE_THRESHOLD = 0.80  # For intensity = 2
MEDIUM_CONFIDENCE_THRESHOLD = 0.55  # For intensity = 1
REVIEW_CONFIDENCE_THRESHOLD = 0.55  # Below this needs human review

# Correction boost
CORRECTION_BOOST = 0.1

# Strong sentiment keywords for correction
POSITIVE_KEYWORDS = [
    'excellent', 'great', 'good', 'beneficial', 'support', 'appreciate',
    'welcome', 'commend', 'perfect', 'outstanding', 'helpful', 'effective',
    'positive', 'strong', 'best', 'wonderful', 'amazing'
]

NEGATIVE_KEYWORDS = [
    'terrible', 'bad', 'worst', 'confusing', 'unfair', 'oppose', 'against',
    'disappointed', 'poor', 'awful', 'horrible', 'useless', 'waste',
    'problem', 'concern', 'difficult', 'impossible', 'reject'
]

# Sarcasm/ambiguity markers
SARCASM_MARKERS = [
    'yeah right', 'as if', 'sure that', 'oh really', 'of course',
    'brilliant idea', 'genius move', 'what a joke'
]

# Annotator ID for auto-labeling
ANNOTATOR_ID = 'auto'


# ============================================================================
# SENTIMENT ANALYSIS MODEL
# ============================================================================

class SentimentLabeler:
    """Handles sentiment classification with correction and review flagging."""
    
    def __init__(self, model_name: str = DEFAULT_MODEL):
        """
        Initialize sentiment classifier.
        
        Args:
            model_name: HuggingFace model identifier
        """
        print(f"🤖 Loading model: {model_name}")
        print("   This may take a moment on first run...")
        
        try:
            # Use GPU if available
            device = 0 if torch.cuda.is_available() else -1
            
            self.classifier = pipeline(
                "text-classification",
                model=model_name,
                return_all_scores=True,
                device=device
            )
            
            device_name = "GPU" if device == 0 else "CPU"
            print(f"✅ Model loaded successfully on {device_name}")
            
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            print("   Trying alternative model: cardiffnlp/twitter-xlm-roberta-base-sentiment")
            
            try:
                self.classifier = pipeline(
                    "text-classification",
                    model="cardiffnlp/twitter-xlm-roberta-base-sentiment",
                    return_all_scores=True,
                    device=-1  # Force CPU as fallback
                )
                print("✅ Alternative model loaded")
            except Exception as e2:
                print(f"❌ Failed to load alternative model: {e2}")
                sys.exit(1)
    
    def _normalize_label(self, label: str) -> str:
        """
        Normalize model label to standard format.
        
        Different models use different label formats:
        - "LABEL_0", "LABEL_1", "LABEL_2"
        - "negative", "neutral", "positive"
        - "0", "1", "2", "3", "4" (5-star ratings)
        """
        label_lower = label.lower()
        
        # Direct matches
        if 'positive' in label_lower or label in ['LABEL_2', '2', '4', '5']:
            return 'positive'
        elif 'negative' in label_lower or label in ['LABEL_0', '0', '1']:
            return 'negative'
        elif 'neutral' in label_lower or label in ['LABEL_1', '1', '2', '3']:
            return 'neutral'
        
        return label_lower
    
    def _get_sentiment_scores(self, text: str) -> Dict[str, float]:
        """
        Get raw sentiment scores from model.
        
        Args:
            text: Comment text to analyze
            
        Returns:
            Dictionary with scores for positive, neutral, negative
        """
        try:
            results = self.classifier(text[:512])  # Truncate to model max length
            
            # Parse scores
            scores = {'positive': 0.0, 'neutral': 0.0, 'negative': 0.0}
            
            for item in results[0]:
                label = self._normalize_label(item['label'])
                score = item['score']
                
                if label in scores:
                    scores[label] = score
            
            # If model only gives pos/neg, infer neutral
            if scores['neutral'] == 0.0 and scores['positive'] > 0 and scores['negative'] > 0:
                diff = abs(scores['positive'] - scores['negative'])
                if diff < NEUTRAL_THRESHOLD:
                    # Redistribute to neutral
                    neutral_score = min(scores['positive'], scores['negative'])
                    scores['neutral'] = neutral_score
                    scores['positive'] -= neutral_score / 2
                    scores['negative'] -= neutral_score / 2
            
            return scores
            
        except Exception as e:
            print(f"⚠️  Error analyzing text: {e}")
            # Return neutral as fallback
            return {'positive': 0.0, 'neutral': 1.0, 'negative': 0.0}
    
    def _apply_correction(self, text: str, scores: Dict[str, float]) -> Dict[str, float]:
        """
        Apply keyword-based correction to scores.
        
        Args:
            text: Comment text
            scores: Current sentiment scores
            
        Returns:
            Corrected scores
        """
        text_lower = text.lower()
        
        # Check for positive keywords
        positive_boost = 0.0
        for keyword in POSITIVE_KEYWORDS:
            if keyword in text_lower:
                positive_boost = CORRECTION_BOOST
                break
        
        # Check for negative keywords
        negative_boost = 0.0
        for keyword in NEGATIVE_KEYWORDS:
            if keyword in text_lower:
                negative_boost = CORRECTION_BOOST
                break
        
        # Apply boosts
        if positive_boost > 0 or negative_boost > 0:
            scores = scores.copy()
            scores['positive'] += positive_boost
            scores['negative'] += negative_boost
            
            # Renormalize
            total = sum(scores.values())
            if total > 0:
                scores = {k: v / total for k, v in scores.items()}
        
        return scores
    
    def _determine_sentiment(self, scores: Dict[str, float]) -> Tuple[str, float]:
        """
        Determine final sentiment and confidence.
        
        Args:
            scores: Sentiment scores
            
        Returns:
            Tuple of (sentiment_class, confidence)
        """
        # Get top sentiment
        sentiment = max(scores, key=scores.get)
        confidence = scores[sentiment]
        
        # Apply neutral threshold for pos/neg competition
        if sentiment in ['positive', 'negative']:
            other = 'negative' if sentiment == 'positive' else 'positive'
            if abs(scores[sentiment] - scores[other]) < NEUTRAL_THRESHOLD:
                sentiment = 'neutral'
                confidence = scores['neutral'] if scores['neutral'] > 0 else 0.5
        
        return sentiment, confidence
    
    def _calculate_intensity(self, sentiment: str, confidence: float) -> int:
        """
        Calculate sentiment intensity (0-2).
        
        Args:
            sentiment: Sentiment class
            confidence: Confidence score
            
        Returns:
            Intensity value (0, 1, or 2)
        """
        if sentiment == 'neutral':
            return 0
        elif confidence >= HIGH_CONFIDENCE_THRESHOLD:
            return 2
        elif confidence >= MEDIUM_CONFIDENCE_THRESHOLD:
            return 1
        else:
            return 0
    
    def _needs_review(self, text: str, sentiment: str, confidence: float, 
                      scores: Dict[str, float]) -> bool:
        """
        Determine if comment needs human review.
        
        Args:
            text: Comment text
            sentiment: Determined sentiment
            confidence: Confidence score
            scores: All sentiment scores
            
        Returns:
            True if needs review
        """
        # Low confidence
        if confidence < REVIEW_CONFIDENCE_THRESHOLD:
            return True
        
        # Very short text
        if len(text.split()) < 4:
            return True
        
        # Mixed sentiment (has both positive and negative keywords)
        text_lower = text.lower()
        has_positive = any(kw in text_lower for kw in POSITIVE_KEYWORDS)
        has_negative = any(kw in text_lower for kw in NEGATIVE_KEYWORDS)
        
        if has_positive and has_negative:
            return True
        
        # Sarcasm markers
        for marker in SARCASM_MARKERS:
            if marker in text_lower:
                return True
        
        # Competing sentiments (close scores)
        sorted_scores = sorted(scores.values(), reverse=True)
        if len(sorted_scores) >= 2:
            if sorted_scores[0] - sorted_scores[1] < 0.15:
                return True
        
        return False
    
    def label_comment(self, comment: Dict) -> Dict:
        """
        Label a single comment with sentiment analysis.
        
        Args:
            comment: Comment dictionary from JSONL
            
        Returns:
            Updated comment with sentiment labels
        """
        text = comment.get('text', '')
        
        if not text:
            # Empty text - mark for review
            comment['sentiment'] = 'neutral'
            comment['sentiment_intensity'] = 0
            comment['needs_human_review'] = True
            comment['annotator_id'] = ANNOTATOR_ID
            return comment
        
        # Get model scores
        scores = self._get_sentiment_scores(text)
        
        # Apply correction
        corrected_scores = self._apply_correction(text, scores)
        
        # Determine sentiment
        sentiment, confidence = self._determine_sentiment(corrected_scores)
        
        # Calculate intensity
        intensity = self._calculate_intensity(sentiment, confidence)
        
        # Check if needs review
        needs_review = self._needs_review(text, sentiment, confidence, corrected_scores)
        
        # Update comment
        comment['sentiment'] = sentiment
        comment['sentiment_intensity'] = intensity
        comment['needs_human_review'] = needs_review
        comment['annotator_id'] = ANNOTATOR_ID
        
        return comment


# ============================================================================
# PROCESSING
# ============================================================================

def process_dataset(
    input_file: str,
    output_file: str,
    labeler: SentimentLabeler,
    limit: Optional[int] = None
) -> Dict:
    """
    Process entire dataset and label all comments.
    
    Args:
        input_file: Input JSONL file path
        output_file: Output JSONL file path
        labeler: Sentiment labeler instance
        limit: Optional limit on number of comments to process
        
    Returns:
        Statistics dictionary
    """
    input_path = Path(input_file)
    output_path = Path(output_file)
    
    if not input_path.exists():
        print(f"❌ Error: Input file not found: {input_path}")
        sys.exit(1)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Statistics
    stats = {
        'processed': 0,
        'skipped': 0,
        'sentiment_counts': Counter(),
        'intensity_counts': Counter(),
        'review_flagged': 0
    }
    
    print(f"\n📖 Reading from: {input_path}")
    print(f"📝 Writing to:   {output_path}")
    
    if limit:
        print(f"🔢 Processing limit: {limit} comments")
    
    print("\n🔄 Processing comments...")
    print()
    
    try:
        with open(input_path, 'r', encoding='utf-8') as infile, \
             open(output_path, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                # Check limit
                if limit and stats['processed'] >= limit:
                    break
                
                try:
                    # Parse JSON
                    comment = json.loads(line.strip())
                    
                    # Label comment
                    labeled = labeler.label_comment(comment)
                    
                    # Write output
                    json_line = json.dumps(labeled, ensure_ascii=False)
                    outfile.write(json_line + '\n')
                    
                    # Update statistics
                    stats['processed'] += 1
                    stats['sentiment_counts'][labeled['sentiment']] += 1
                    stats['intensity_counts'][labeled['sentiment_intensity']] += 1
                    
                    if labeled['needs_human_review']:
                        stats['review_flagged'] += 1
                    
                    # Progress indicator
                    if stats['processed'] % 50 == 0:
                        print(f"  ✓ Processed {stats['processed']} comments...")
                    
                except json.JSONDecodeError:
                    print(f"⚠️  Skipping invalid JSON at line {line_num}")
                    stats['skipped'] += 1
                    continue
                except Exception as e:
                    print(f"⚠️  Error processing line {line_num}: {e}")
                    stats['skipped'] += 1
                    continue
        
        print(f"  ✓ Processed {stats['processed']} comments...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    
    return stats


# ============================================================================
# MAIN
# ============================================================================

def print_summary(stats: Dict):
    """Print processing summary."""
    print()
    print("=" * 70)
    print("✅ LABELING COMPLETE")
    print("=" * 70)
    print(f"Processed:           {stats['processed']}")
    print(f"Skipped:             {stats['skipped']}")
    print(f"Flagged for review:  {stats['review_flagged']}")
    print()
    
    print("Sentiment Distribution:")
    for sentiment, count in sorted(stats['sentiment_counts'].items()):
        percentage = (count / stats['processed'] * 100) if stats['processed'] > 0 else 0
        print(f"  {sentiment:10} : {count:4} ({percentage:5.1f}%)")
    print()
    
    print("Intensity Distribution:")
    intensity_labels = {0: 'Low (0)', 1: 'Medium (1)', 2: 'High (2)'}
    for intensity in [0, 1, 2]:
        count = stats['intensity_counts'][intensity]
        percentage = (count / stats['processed'] * 100) if stats['processed'] > 0 else 0
        label = intensity_labels[intensity]
        print(f"  {label:12} : {count:4} ({percentage:5.1f}%)")
    
    print("=" * 70)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Auto-label dataset with sentiment classification',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--input', default=INPUT_FILE,
                        help='Input JSONL file path')
    parser.add_argument('--output', default=OUTPUT_FILE,
                        help='Output JSONL file path')
    parser.add_argument('--model', default=DEFAULT_MODEL,
                        help='HuggingFace model identifier')
    parser.add_argument('--limit', type=int,
                        help='Limit number of comments to process')
    
    args = parser.parse_args()
    
    print()
    print("=" * 70)
    print("🏷️  Auto-Label Dataset with Sentiment Analysis")
    print("=" * 70)
    
    # Initialize labeler
    labeler = SentimentLabeler(model_name=args.model)
    
    # Process dataset
    stats = process_dataset(args.input, args.output, labeler, args.limit)
    
    # Print summary
    print_summary(stats)
    
    print()
    print(f"💾 Labeled dataset saved to: {args.output}")
    print()


if __name__ == '__main__':
    main()
