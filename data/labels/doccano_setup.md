# Doccano Project Setup Instructions

## Project Configuration

### Step 1: Create Project
1. Log into Doccano
2. Click "Create Project"
3. Select project type: **Text Classification**
4. Project name: `E-Consultation Comment Annotation`
5. Description: `Sentiment and stance classification for public comments`

### Step 2: Configure Labels

#### Sentiment Labels (Single-label classification)
Create a label set named "Sentiment" with these options:
- `positive` (Background color: #4caf50 / Green)
- `neutral` (Background color: #9e9e9e / Gray)
- `negative` (Background color: #f44336 / Red)

**Configuration:**
- Label type: Single-label (radio buttons)
- Required: Yes

#### Sentiment Intensity (Single-label classification)
Create a label set named "Sentiment Intensity" with these options:
- `0 - Low/Weak` (Background color: #e3f2fd / Light blue)
- `1 - Medium/Moderate` (Background color: #2196f3 / Blue)
- `2 - High/Strong` (Background color: #0d47a1 / Dark blue)

**Configuration:**
- Label type: Single-label (radio buttons)
- Required: Yes

### Step 3: Custom Fields (Metadata)

Since Doccano has limited native support for custom fields, you can use these approaches:

#### Option A: Use Span Annotation for Topic
1. Enable span annotation alongside classification
2. Create a label called "Topic"
3. Annotators highlight key phrases and tag with topic names

#### Option B: Use Comments Field
1. Instruct annotators to enter topic in the comment field
2. Format: `TOPIC: healthcare` or `TOPIC: education`

#### Option C: Export and Post-process
1. Complete sentiment labeling in Doccano
2. Export annotations
3. Use a separate tool or spreadsheet for topic and review flag

### Step 4: Data Import

#### Format your data as JSONL:
```jsonl
{"text": "This policy will greatly benefit rural communities."}
{"text": "I strongly oppose this regulation due to safety concerns."}
{"text": "Please clarify section 4.2 regarding implementation timeline."}
```

#### Import steps:
1. Go to "Dataset" tab
2. Click "Import Data"
3. Select "Plain text" or "JSONL" format
4. Upload your `dataset.jsonl` file

### Step 5: Annotation Guidelines

Add these instructions to your project guidelines:

**Sentiment Classification:**
- **Positive**: Supportive, appreciative, favorable comments
- **Neutral**: Factual, informational, balanced statements
- **Negative**: Critical, concerned, opposed positions

**Sentiment Intensity:**
- **0 (Low/Weak)**: Subtle emotional tone, mild language
- **1 (Medium/Moderate)**: Clear but measured emotion
- **2 (High/Strong)**: Very emphatic, strong emotional language

**Topic Annotation:**
- Enter the main subject (healthcare, education, infrastructure, policy, etc.)
- Use consistent naming (lowercase, single words or phrases)

**Needs Human Review Flag:**
- Mark comments containing:
  - Risk keywords (urgent, critical, dangerous)
  - Legal/policy references (clause, section, rule)
  - Ambiguous or complex sentiment
  - Code-switching or multilingual content

### Step 6: Assign Annotators
1. Go to "Members" tab
2. Add team members with "Annotator" role
3. Optionally add "Approver" role for quality review

### Step 7: Export Annotations

When annotation is complete:
1. Go to "Dataset" tab
2. Click "Export"
3. Choose format: JSONL or CSV
4. Download annotations

**Expected export format:**
```json
{
  "id": 1,
  "text": "This policy will greatly benefit rural communities.",
  "labels": ["positive"],
  "meta": {
    "sentiment_intensity": "2",
    "topic": "policy",
    "needs_human_review": false
  }
}
```

## Alternative: Hybrid Approach

For maximum flexibility, use Doccano for sentiment labeling only, then:
1. Export labeled data
2. Use a simple web form or spreadsheet for topic and review flags
3. Merge the annotations programmatically

This approach gives you the best UI for classification while maintaining all required fields.
