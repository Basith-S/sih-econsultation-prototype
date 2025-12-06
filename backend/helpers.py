# backend/helpers.py

from langdetect import detect, LangDetectException
import re

def detect_language(text):
    """Detect language using langdetect."""
    try:
        return detect(text)
    except LangDetectException:
        return "unknown"

def simple_sentiment(text):
    """Return sentiment based on keyword rules."""
    text_lower = text.lower()
    
    positive_keywords = ["good", "great", "excellent", "support", "agree", "appreciate", "helpful", 
                         "beneficial", "positive", "welcome", "favor", "approve", "like", "love",
                         "अच्छा", "बढ़िया", "सहमत"]
    negative_keywords = ["bad", "poor", "terrible", "oppose", "disagree", "reject", "harmful", 
                        "negative", "against", "concern", "worried", "problem", "issue", "fail",
                        "बुरा", "विरोध", "असहमत"]
    
    positive_count = sum(1 for kw in positive_keywords if kw in text_lower)
    negative_count = sum(1 for kw in negative_keywords if kw in text_lower)
    
    if positive_count > negative_count:
        return "positive"
    elif negative_count > positive_count:
        return "negative"
    else:
        return "neutral"

def priority_score(text):
    """Tag priority based on risk keywords or clause references."""
    text_lower = text.lower()
    
    risk_keywords = ["urgent", "critical", "dangerous", "threat", "illegal", "violation", 
                     "emergency", "serious", "immediate", "safety", "security", "risk"]
    clause_patterns = [r"\bclause\b", r"\bsection\b", r"\brule\s+\d", r"\bpara\s+\d", 
                      r"\bart\.\s*\d", r"\barticle\s+\d"]
    
    if any(kw in text_lower for kw in risk_keywords):
        return "higher_risk"
    
    if any(re.search(pattern, text_lower) for pattern in clause_patterns):
        return "active_clause"
    
    return "normal"

def simple_stance(text):
    """Return stance based on keywords."""
    text_lower = text.lower()
    
    support_keywords = ["support", "agree", "favor", "approve", "endorse", "back", "yes", 
                       "in favor", "pro", "सहमत", "समर्थन"]
    oppose_keywords = ["oppose", "disagree", "against", "reject", "no", "anti", "decline",
                      "विरोध", "असहमत"]
    suggestion_keywords = ["suggest", "propose", "recommend", "should", "could", "consider",
                          "modify", "change", "improve", "add", "remove", "सुझाव", "प्रस्ताव"]
    
    support_count = sum(1 for kw in support_keywords if kw in text_lower)
    oppose_count = sum(1 for kw in oppose_keywords if kw in text_lower)
    suggestion_count = sum(1 for kw in suggestion_keywords if kw in text_lower)
    
    if suggestion_count > 0 and suggestion_count >= max(support_count, oppose_count):
        return "suggestion"
    elif oppose_count > support_count:
        return "oppose"
    elif support_count > oppose_count:
        return "support"
    else:
        return "neutral"
