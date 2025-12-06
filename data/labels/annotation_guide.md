# Annotation Guide for E-Consultation Comments

## Overview
This guide provides instructions for labeling public consultation comments with sentiment, intensity, topic, and review flags.

## Annotation Fields

### 1. Sentiment (Required)
Classify the overall emotional tone and position of the comment.

**Options:**
- **Positive**: Expresses support, agreement, appreciation, or favorable view
- **Neutral**: Factual, informational, balanced, or no clear emotional tone
- **Negative**: Expresses opposition, disagreement, concern, or criticism

**Examples:**

| Comment | Sentiment | Reasoning |
|---------|-----------|-----------|
| "This initiative will create jobs and boost the economy." | Positive | Supportive of the initiative |
| "Please provide more details on the implementation timeline." | Neutral | Request for information, no emotional tone |
| "This policy will harm small businesses and should be rejected." | Negative | Opposes policy with criticism |

**Edge Cases:**
- Mixed sentiment: Choose the dominant tone
- Sarcasm: Label based on underlying meaning
- Questions with implied criticism: Usually negative or neutral

---

### 2. Sentiment Intensity (Required)
Rate the strength or emphasis of the expressed sentiment.

**Options:**
- **0 (Low/Weak)**: Subtle, mild, understated emotional tone
- **1 (Medium/Moderate)**: Clear but measured, moderate emotional expression
- **2 (High/Strong)**: Very emphatic, strong language, intense emotion

**Examples:**

| Comment | Intensity | Reasoning |
|---------|-----------|-----------|
| "I think this might be beneficial." | 0 | Tentative, mild support |
| "I support this policy." | 1 | Clear but measured support |
| "I strongly support this excellent initiative!" | 2 | Emphatic language, strong emotion |
| "I have concerns about this approach." | 0 | Mild, understated concern |
| "This policy is problematic and needs revision." | 1 | Clear but professional criticism |
| "This is completely unacceptable and dangerous!" | 2 | Very strong, emphatic opposition |

**Intensity Indicators:**
- **High (2)**: Exclamation marks, ALL CAPS, words like "strongly," "absolutely," "completely," "extremely," "urgent," "critical"
- **Medium (1)**: Clear position statements without strong modifiers
- **Low (0)**: Hedging language ("might," "perhaps," "somewhat"), subtle hints

---

### 3. Topic Tag (Required)
Enter the primary subject or theme of the comment. Use concise, consistent terminology.

**Common Topics:**
- healthcare
- education
- infrastructure
- environment
- economy
- taxation
- public safety
- housing
- transportation
- employment
- policy_implementation
- legal_concerns
- timeline
- budget

**Guidelines:**
- Use lowercase
- Use underscores for multi-word topics (e.g., `public_safety`)
- Be specific but not overly detailed
- If multiple topics, choose the primary one
- Enter "general" if no specific topic is identifiable

**Examples:**

| Comment | Topic | Reasoning |
|---------|-------|-----------|
| "The proposed healthcare expansion will benefit rural areas." | healthcare | Primary focus is healthcare policy |
| "This will increase taxes without improving services." | taxation | Main concern is about taxes |
| "Section 4.2 regarding timelines needs clarification." | timeline | Focus on implementation schedule |

---

### 4. Needs Human Review (Required)
Flag comments that require additional expert review or special attention.

**Select "Yes/True" if the comment contains:**

1. **Risk Keywords**
   - urgent, critical, emergency, dangerous, threat
   - illegal, violation, unlawful
   - safety, security concerns

2. **Legal/Policy References**
   - Specific clause, section, article, or rule numbers
   - Citations to existing laws or regulations
   - Legal terminology requiring expert interpretation

3. **Complex or Ambiguous Sentiment**
   - Mixed positive and negative elements that are hard to classify
   - Sarcasm or irony
   - Conditional statements that depend on context

4. **Multilingual or Code-Switching Content**
   - Comments mixing multiple languages
   - Hindi-English or other language combinations
   - May require translation or multilingual expertise

5. **Sensitive Content**
   - Personal attacks or inflammatory language
   - Potential harassment or threats
   - Content requiring moderation

**Examples:**

| Comment | Flag? | Reasoning |
|---------|-------|-----------|
| "This is a good policy." | No | Straightforward, clear sentiment |
| "URGENT: This poses immediate safety risks to children." | Yes | Contains risk keyword "URGENT" and safety concern |
| "Please clarify clause 4.2 regarding enforcement." | Yes | References specific clause number |
| "This is great... if you ignore all the problems it creates." | Yes | Sarcastic, complex sentiment |
| "मुझे लगता है this policy बहुत अच्छा है" | Yes | Code-switching (Hindi-English) |
| "I support this but have concerns about the timeline and budget." | Maybe | Mixed sentiment, moderately complex |

---

## Quality Guidelines

### Consistency
- Use the same topic names throughout your annotation session
- Apply the same intensity standards to all comments
- When in doubt about review flag, err on the side of flagging

### Speed vs. Accuracy
- Read each comment fully before labeling
- Don't spend more than 30-60 seconds per comment
- If a comment is genuinely ambiguous, flag for review and move on

### Common Mistakes to Avoid
- Don't let personal opinions influence sentiment labels
- Don't confuse topic with sentiment (criticism of healthcare policy → sentiment: negative, topic: healthcare)
- Don't skip the intensity rating—it's required
- Don't forget to check for legal references or risk keywords

---

## Workflow Tips

1. **First Pass**: Read the comment and identify sentiment
2. **Second Pass**: Determine intensity based on language strength
3. **Third Pass**: Extract the primary topic
4. **Final Check**: Scan for review flag triggers (risk, legal, complexity)

---

## Getting Help

If you encounter:
- Comments in unfamiliar languages: Flag for review
- Highly technical or domain-specific content: Flag for review  
- Offensive or abusive content: Flag for review and notify supervisor
- System/technical issues: Contact technical support

---

## Example Annotation Session

| Comment | Sentiment | Intensity | Topic | Review? |
|---------|-----------|-----------|-------|---------|
| "Excellent initiative that will create jobs!" | positive | 2 | employment | No |
| "The timeline in section 3.1 is unrealistic." | negative | 1 | timeline | Yes (legal ref) |
| "मुझे support है but need more details" | positive | 1 | general | Yes (code-switch) |
| "This might help some people." | positive | 0 | general | No |
| "CRITICAL: This violates safety regulations!" | negative | 2 | public_safety | Yes (risk keyword) |

---

**Version:** 1.0  
**Last Updated:** November 2025  
**Contact:** annotation-support@project.org
