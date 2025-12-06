#!/usr/bin/env python3
"""
Synthetic Comment Dataset Generator for E-Consultation Platform

Generates realistic public policy feedback comments using a hybrid approach:
1. Template-based draft generation with controlled noise
2. LLM rewriting via LM Studio (OpenAI-compatible API)
3. Post-processing for human realism

Environment Variables:
    LMSTUDIO_API_BASE: LM Studio endpoint (default: http://localhost:1234/v1)
    LMSTUDIO_API_KEY: API key (default: lm-studio)
    MODEL_NAME: Model to use (default: qwen2.5-7b-instruct-uncensored)

Usage:
    # Normal run
    python generate_dataset.py
    
    # Dry run (test 10 samples)
    python generate_dataset.py --dry-run
    
    # Custom count with seed
    python generate_dataset.py --count 100 --seed 42
    
    # Specific language only
    python generate_dataset.py --language english --count 50
"""

import os
import sys
import json
import random
import time
import argparse
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import requests
from tqdm import tqdm


# ============================================================================
# CONFIGURATION - Modify these to adjust generation parameters
# ============================================================================

# Target counts per language
ENGLISH_TARGET = 450
HINDI_TARGET = 250
HINGLISH_TARGET = 250

# Length distribution (must sum to 1.0)
LENGTH_DISTRIBUTION = {
    'short': 0.30,      # 5-12 words, 1 sentence
    'medium': 0.40,     # 13-40 words, 1-2 sentences
    'long': 0.30        # 41-120 words, 3-6 sentences
}

# Sentiment distribution (must sum to 1.0)
SENTIMENT_DISTRIBUTION = {
    'positive': 0.35,
    'neutral': 0.30,
    'negative': 0.35
}

# LM Studio sampling parameters
LLM_TEMPERATURE = 0.75
LLM_TOP_P = 0.9
LLM_MAX_TOKENS = {
    'short': 80,
    'medium': 150,
    'long': 250
}

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds, exponential backoff

# Post-processing noise rates
TYPO_INJECTION_RATE = 0.10  # 10% of comments get extra typos
EMOJI_INJECTION_RATE = 0.08  # 8% get emojis
FILLER_INJECTION_RATE = 0.12  # 12% get filler words


# ============================================================================
# TEMPLATE LIBRARY
# ============================================================================

TOPICS = {
    'fees': [
        'The fees mentioned are too high',
        'Section {sec} regarding fees is unclear',
        'Fee structure needs revision',
        'Charges have increased significantly',
        'Cost implications are concerning'
    ],
    'implementation': [
        'Implementation timeline is unrealistic',
        'How will this be implemented practically',
        'Execution will be challenging',
        'Ground realities are different',
        'Need proper implementation strategy'
    ],
    'timelines': [
        'Timeline is too short for compliance',
        'Extend the deadline please',
        'Transition period inadequate',
        'Need more time for adjustment',
        'Grace period should be longer'
    ],
    'privacy': [
        'Data privacy concerns in clause {sec}',
        'Privacy safeguards are inadequate',
        'Personal data protection needed',
        'Security measures unclear',
        'What about data security'
    ],
    'appeals': [
        'Appeals process is too complicated',
        'Grievance redressal mechanism unclear',
        'Need better complaint system',
        'Appeal timeline too short',
        'Redressal authority not defined'
    ],
    'rural': [
        'Impact on rural areas not considered',
        'Villages lack infrastructure for this',
        'Rural populations will suffer',
        'What about farmers',
        'Ground level implementation difficult'
    ],
    'startups': [
        'This will help startups grow',
        'Small businesses will struggle',
        'Good for entrepreneurship',
        'Startups need more support',
        'Innovation will be stifled'
    ],
    'environment': [
        'Environmental impact not assessed',
        'Good for sustainability',
        'Ecological concerns ignored',
        'Green provisions appreciated',
        'Climate impact missing'
    ],
    'corruption': [
        'Transparency measures needed',
        'Risk of corruption in implementation',
        'Loopholes can be exploited',
        'Monitoring mechanism weak',
        'Accountability provisions good'
    ],
    'digital': [
        'Digital portal always crashes',
        'Online submission difficult',
        'Website not user friendly',
        'Digital divide not considered',
        'Tech infrastructure inadequate'
    ],
    'accessibility': [
        'Document should be in Hindi also',
        'Language too technical',
        'Simplify for common people',
        'Need vernacular versions',
        'Make it more accessible'
    ]
}

SENTIMENT_MODIFIERS = {
    'positive': [
        'Excellent', 'Great', 'Appreciate', 'Good initiative',
        'Well drafted', 'Support this', 'Strong framework',
        'Commendable', 'Welcome step', 'Positive development'
    ],
    'neutral': [
        'Need clarification', 'More details required', 'Suggest',
        'Consider', 'Review', 'Unclear', 'Please explain',
        'What about', 'How will', 'Should include'
    ],
    'negative': [
        'Oppose', 'Terrible', 'Disappointed', 'Concerned',
        'Against this', 'Will hurt', 'Unfair', 'Bad policy',
        'Problematic', 'Waste of', 'Confused'
    ]
}

FILLER_WORDS = {
    'english': ['honestly', 'actually', 'basically', 'literally', 'tbh', 'idk', 'pls'],
    'hindi': ['वास्तव में', 'शायद', 'लगता है', 'सच में'],
    'hinglish': ['yaar', 'bhai', 'actually', 'honestly', 'pls', 'na']
}

EMOJIS = {
    'positive': ['👍', '🙂', '💯', '✅'],
    'neutral': ['🤔', '🤷'],
    'negative': ['😡', '👎', '🤦', '😞']
}

TYPO_PATTERNS = [
    ('government', 'govt'),
    ('please', 'pls'),
    ('because', 'bcoz'),
    ('you', 'u'),
    ('will', 'wil'),
    ('really', 'realy'),
    ('too', 'to'),
    ('their', 'thier')
]


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class CommentDraft:
    """Represents a draft comment before LLM rewriting."""
    text: str
    language: str
    length_class: str
    sentiment: str
    topic: str


@dataclass
class GenerationStats:
    """Statistics for generation process."""
    total_generated: int = 0
    successful: int = 0
    failed: int = 0
    retries: int = 0
    by_language: Dict[str, int] = None
    by_length: Dict[str, int] = None
    by_sentiment: Dict[str, int] = None
    
    def __post_init__(self):
        if self.by_language is None:
            self.by_language = {'english': 0, 'hindi': 0, 'hinglish': 0}
        if self.by_length is None:
            self.by_length = {'short': 0, 'medium': 0, 'long': 0}
        if self.by_sentiment is None:
            self.by_sentiment = {'positive': 0, 'neutral': 0, 'negative': 0}


# ============================================================================
# TEMPLATE GENERATION
# ============================================================================

def select_random_weighted(options: Dict[str, float]) -> str:
    """Select random key based on weighted distribution."""
    items = list(options.items())
    weights = [w for _, w in items]
    selected = random.choices(items, weights=weights, k=1)[0]
    return selected[0]


def inject_draft_noise(text: str, language: str) -> str:
    """Add controlled noise to draft: typos, fillers, etc."""
    # Random typo injection
    if random.random() < 0.3:
        for original, typo in TYPO_PATTERNS:
            if original in text.lower():
                text = text.replace(original, typo)
                break
    
    # Random filler word injection
    if random.random() < 0.25:
        filler = random.choice(FILLER_WORDS.get(language, FILLER_WORDS['english']))
        words = text.split()
        if len(words) > 3:
            insert_pos = random.randint(1, len(words) - 1)
            words.insert(insert_pos, filler)
            text = ' '.join(words)
    
    # Random punctuation removal
    if random.random() < 0.2:
        text = text.replace('.', '')
    
    return text


def generate_draft(language: str, length_class: str, sentiment: str) -> CommentDraft:
    """Generate a draft comment from templates."""
    # Select topic
    topic = random.choice(list(TOPICS.keys()))
    template = random.choice(TOPICS[topic])
    
    # Add section/clause numbers
    section_num = random.randint(1, 95)
    template = template.replace('{sec}', str(section_num))
    
    # Add sentiment modifier
    modifier = random.choice(SENTIMENT_MODIFIERS[sentiment])
    
    # Build draft based on length
    if length_class == 'short':
        text = f"{modifier} {template}"
    elif length_class == 'medium':
        # Add one more fragment
        topic2 = random.choice(list(TOPICS.keys()))
        template2 = random.choice(TOPICS[topic2])
        text = f"{modifier} {template}. {template2}"
    else:  # long
        # Add 2-3 more fragments
        fragments = [template]
        for _ in range(random.randint(2, 3)):
            topic_n = random.choice(list(TOPICS.keys()))
            template_n = random.choice(TOPICS[topic_n])
            fragments.append(template_n)
        text = f"{modifier} " + '. '.join(fragments)
    
    # Inject draft-level noise
    text = inject_draft_noise(text, language)
    
    return CommentDraft(
        text=text,
        language=language,
        length_class=length_class,
        sentiment=sentiment,
        topic=topic
    )


# ============================================================================
# LLM REWRITING
# ============================================================================

def get_system_prompt(language: str, length_class: str, sentiment: str) -> str:
    """Generate system prompt for LLM rewriting."""
    language_instructions = {
        'english': 'Write in natural English with occasional informal language and minor grammar variations.',
        'hindi': 'Write in natural Hindi using Devanagari script (देवनागरी). Use colloquial expressions.',
        'hinglish': 'Write mixing Hindi and English naturally in Roman script. Code-switch casually between both languages.'
    }
    
    length_instructions = {
        'short': 'Keep it brief: 5-12 words, one sentence maximum.',
        'medium': 'Make it moderate length: 1-2 sentences, around 13-40 words.',
        'long': 'Expand to 3-6 sentences, around 41-120 words with detailed explanation.'
    }
    
    return f"""You are helping generate realistic public policy feedback comments for a government e-consultation platform.

Rewrite the following draft comment to sound natural and human-written.

Requirements:
- Language: {language_instructions[language]}
- Length: {length_instructions[length_class]}
- Sentiment: Maintain {sentiment} tone
- Include natural imperfections: minor typos, informal expressions, conversational style
- Avoid personal data (names, emails, phone numbers)
- Make it sound like a real citizen writing online feedback
- Don't add quotes around the text
- Return ONLY the rewritten comment, nothing else

Be creative but stay on topic. Use realistic policy feedback language."""


def call_lm_studio(
    draft: CommentDraft,
    api_base: str,
    api_key: str,
    model_name: str,
    temperature: float = LLM_TEMPERATURE,
    top_p: float = LLM_TOP_P
) -> Optional[str]:
    """Call LM Studio API to rewrite comment."""
    url = f"{api_base}/chat/completions"
    
    system_prompt = get_system_prompt(draft.language, draft.length_class, draft.sentiment)
    user_prompt = f"Draft comment to rewrite:\n\n{draft.text}"
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': model_name,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt}
        ],
        'temperature': temperature,
        'top_p': top_p,
        'max_tokens': LLM_MAX_TOKENS[draft.length_class],
        'stream': False
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if 'choices' in data and len(data['choices']) > 0:
            content = data['choices'][0]['message']['content'].strip()
            return content
        else:
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"\n⚠️  API call failed: {e}")
        return None
    except Exception as e:
        print(f"\n⚠️  Unexpected error: {e}")
        return None


def rewrite_with_retries(
    draft: CommentDraft,
    api_base: str,
    api_key: str,
    model_name: str,
    stats: GenerationStats
) -> Optional[str]:
    """Rewrite comment with retry logic."""
    for attempt in range(MAX_RETRIES):
        result = call_lm_studio(draft, api_base, api_key, model_name)
        
        if result:
            return result
        
        if attempt < MAX_RETRIES - 1:
            stats.retries += 1
            delay = RETRY_DELAY * (2 ** attempt)  # Exponential backoff
            time.sleep(delay)
    
    return None


# ============================================================================
# POST-PROCESSING
# ============================================================================

def inject_post_typos(text: str) -> str:
    """Inject additional typos for realism."""
    words = text.split()
    if len(words) > 5 and random.random() < 0.5:
        # Pick random word and double a letter
        idx = random.randint(0, len(words) - 1)
        word = words[idx]
        if len(word) > 3:
            char_idx = random.randint(1, len(word) - 2)
            words[idx] = word[:char_idx] + word[char_idx] + word[char_idx:]
    
    return ' '.join(words)


def inject_emoji(text: str, sentiment: str) -> str:
    """Add emoji based on sentiment."""
    emoji = random.choice(EMOJIS.get(sentiment, ['']))
    if emoji and not text.endswith(emoji):
        text = f"{text} {emoji}"
    return text


def inject_filler(text: str, language: str) -> str:
    """Inject filler word."""
    filler = random.choice(FILLER_WORDS.get(language, FILLER_WORDS['english']))
    # Add at beginning or middle
    if random.random() < 0.5:
        text = f"{filler} {text}"
    else:
        words = text.split()
        if len(words) > 2:
            insert_pos = random.randint(1, len(words) - 1)
            words.insert(insert_pos, filler)
            text = ' '.join(words)
    return text


def remove_personal_data(text: str) -> str:
    """Remove potential personal data."""
    # Remove email patterns
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED]', text)
    # Remove phone patterns
    text = re.sub(r'\b\d{10,}\b', '[REDACTED]', text)
    text = re.sub(r'\b\+\d{1,3}[\s-]?\d{3,}\b', '[REDACTED]', text)
    return text


def post_process(text: str, draft: CommentDraft) -> str:
    """Apply post-processing for human realism."""
    # Remove leading/trailing quotes
    text = text.strip().strip('"').strip("'").strip()
    
    # Remove personal data
    text = remove_personal_data(text)
    
    # Inject additional typos
    if random.random() < TYPO_INJECTION_RATE:
        text = inject_post_typos(text)
    
    # Inject emoji
    if random.random() < EMOJI_INJECTION_RATE:
        text = inject_emoji(text, draft.sentiment)
    
    # Inject filler
    if random.random() < FILLER_INJECTION_RATE:
        text = inject_filler(text, draft.language)
    
    # Normalize whitespace
    text = ' '.join(text.split())
    
    return text


def validate_comment(text: str) -> bool:
    """Validate that comment meets quality criteria."""
    if not text or len(text.strip()) < 10:
        return False
    
    # Check token count
    tokens = text.split()
    if len(tokens) < 3:
        return False
    
    # Check for URLs
    if 'http://' in text or 'https://' in text or 'www.' in text:
        return False
    
    # Check for common name patterns (very basic)
    if re.search(r'\b[A-Z][a-z]+ [A-Z][a-z]+\b', text) and '@' not in text:
        # Might be a name, but could also be legitimate text
        pass
    
    return True


# ============================================================================
# GENERATION ORCHESTRATION
# ============================================================================

def generate_comment(
    language: str,
    length_class: str,
    sentiment: str,
    api_base: str,
    api_key: str,
    model_name: str,
    stats: GenerationStats
) -> Optional[str]:
    """Generate one complete comment."""
    # Generate draft
    draft = generate_draft(language, length_class, sentiment)
    
    # Rewrite with LLM
    rewritten = rewrite_with_retries(draft, api_base, api_key, model_name, stats)
    
    if not rewritten:
        stats.failed += 1
        return None
    
    # Post-process
    final = post_process(rewritten, draft)
    
    # Validate
    if not validate_comment(final):
        stats.failed += 1
        return None
    
    # Update stats
    stats.successful += 1
    stats.by_language[language] += 1
    stats.by_length[length_class] += 1
    stats.by_sentiment[sentiment] += 1
    
    return final


def generate_dataset(
    english_count: int,
    hindi_count: int,
    hinglish_count: int,
    api_base: str,
    api_key: str,
    model_name: str,
    output_file: str,
    dry_run: bool = False
) -> GenerationStats:
    """Generate complete dataset."""
    stats = GenerationStats()
    
    # Build generation plan
    plan = []
    
    for language, count in [('english', english_count), ('hindi', hindi_count), ('hinglish', hinglish_count)]:
        for _ in range(count):
            length_class = select_random_weighted(LENGTH_DISTRIBUTION)
            sentiment = select_random_weighted(SENTIMENT_DISTRIBUTION)
            plan.append((language, length_class, sentiment))
    
    # Shuffle for variety
    random.shuffle(plan)
    
    # Prepare output
    output_path = Path(output_file)
    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        f = open(output_path, 'w', encoding='utf-8')
    
    # Generate
    print(f"\n🚀 Generating {len(plan)} comments...")
    if dry_run:
        print("🧪 DRY RUN MODE - No files will be saved\n")
        plan = plan[:10]  # Only 10 for dry run
    
    try:
        for language, length_class, sentiment in tqdm(plan, desc="Generating"):
            comment = generate_comment(
                language, length_class, sentiment,
                api_base, api_key, model_name, stats
            )
            
            if comment:
                if dry_run:
                    print(f"\n[{language}/{length_class}/{sentiment}] {comment}\n")
                else:
                    f.write(comment + '\n')
            
            stats.total_generated += 1
    
    finally:
        if not dry_run:
            f.close()
    
    return stats


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Generate synthetic e-consultation comments using LM Studio',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--dry-run', action='store_true',
                        help='Test mode: generate 10 samples without saving')
    parser.add_argument('--count', type=int,
                        help='Override total count (distributes proportionally)')
    parser.add_argument('--language', choices=['english', 'hindi', 'hinglish'],
                        help='Generate only specified language')
    parser.add_argument('--seed', type=int,
                        help='Random seed for reproducibility')
    parser.add_argument('--output', default='data/raw/synthetic_comments_realistic.txt',
                        help='Output file path')
    
    args = parser.parse_args()
    
    # Set seed
    if args.seed is not None:
        random.seed(args.seed)
        print(f"🎲 Random seed set to: {args.seed}")
    
    # Get configuration from environment
    api_base = os.getenv('LMSTUDIO_API_BASE', 'http://localhost:1234/v1')
    api_key = os.getenv('LMSTUDIO_API_KEY', 'lm-studio')
    model_name = os.getenv('MODEL_NAME', 'qwen2.5-7b-instruct-uncensored')
    
    print("=" * 70)
    print("📝 Synthetic Comment Dataset Generator")
    print("=" * 70)
    print(f"API Base: {api_base}")
    print(f"Model: {model_name}")
    print(f"Output: {args.output}")
    print("=" * 70)
    
    # Calculate counts
    if args.count:
        total = args.count
        english_count = int(total * 0.45)
        hindi_count = int(total * 0.25)
        hinglish_count = total - english_count - hindi_count
    else:
        english_count = ENGLISH_TARGET
        hindi_count = HINDI_TARGET
        hinglish_count = HINGLISH_TARGET
    
    # Override for single language
    if args.language:
        if args.language == 'english':
            hindi_count = hinglish_count = 0
            english_count = args.count or english_count
        elif args.language == 'hindi':
            english_count = hinglish_count = 0
            hindi_count = args.count or hindi_count
        else:
            english_count = hindi_count = 0
            hinglish_count = args.count or hinglish_count
    
    print(f"\n📊 Target counts:")
    print(f"  English:  {english_count}")
    print(f"  Hindi:    {hindi_count}")
    print(f"  Hinglish: {hinglish_count}")
    print(f"  Total:    {english_count + hindi_count + hinglish_count}")
    
    # Generate
    stats = generate_dataset(
        english_count, hindi_count, hinglish_count,
        api_base, api_key, model_name,
        args.output, args.dry_run
    )
    
    # Save metadata
    if not args.dry_run:
        meta_file = args.output.replace('.txt', '_meta.json')
        meta = {
            'total_generated': stats.total_generated,
            'successful': stats.successful,
            'failed': stats.failed,
            'retries': stats.retries,
            'by_language': stats.by_language,
            'by_length': stats.by_length,
            'by_sentiment': stats.by_sentiment,
            'config': {
                'model': model_name,
                'temperature': LLM_TEMPERATURE,
                'top_p': LLM_TOP_P,
                'seed': args.seed
            }
        }
        
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "=" * 70)
    print("✅ GENERATION COMPLETE")
    print("=" * 70)
    print(f"Total attempts:  {stats.total_generated}")
    print(f"Successful:      {stats.successful}")
    print(f"Failed:          {stats.failed}")
    print(f"Retries:         {stats.retries}")
    print()
    print("By Language:")
    for lang, count in stats.by_language.items():
        print(f"  {lang:10} : {count}")
    print()
    print("By Length:")
    for length, count in stats.by_length.items():
        print(f"  {length:10} : {count}")
    print()
    print("By Sentiment:")
    for sentiment, count in stats.by_sentiment.items():
        print(f"  {sentiment:10} : {count}")
    print("=" * 70)
    
    if not args.dry_run:
        print(f"\n💾 Saved to: {args.output}")
        print(f"📋 Metadata: {meta_file}")


if __name__ == '__main__':
    main()
