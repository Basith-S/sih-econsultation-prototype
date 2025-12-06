# Development Log

## 🎯 Project Overview

This document tracks the development process for the SIH E-Consultation Prototype, including key decisions, challenges, and solutions encountered during development.

## 📅 Timeline

### Phase 1: Project Setup
- Initialized project structure
- Set up PostgreSQL database with schema
- Created FastAPI backend with core endpoints
- Implemented basic CRUD operations

### Phase 2: Data Processing Pipeline
- **normalize_realistic_dataset.py**: Converts raw text to structured JSONL
  - Language detection (Devanagari → Hindi, Hinglish markers, default English)
  - UUID generation for unique comment IDs
  - Handles 943 comments: 651 EN, 250 HI, 42 mixed

- **auto_label_dataset.py**: Automated sentiment labeling
  - Uses `cardiffnlp/twitter-xlm-roberta-base-sentiment`
  - Keyword-based correction pass
  - Flags uncertain samples with `needs_human_review`
  
- **generate_dataset.py**: Synthetic data generation
  - LM Studio integration for realistic comments
  - Template-based drafts with LLM rewriting
  - Noise injection for robustness

### Phase 3: Model Training
- **finetune_transformer.py**: Fine-tuning pipeline
  - Model: distilbert-base-multilingual-cased
  - 80/10/10 stratified train/val/test split
  - Comprehensive evaluation metrics
  - GPU/CPU fallback support

## 🔑 Key Technical Decisions

### 1. Model Selection: DistilBERT Multilingual
**Rationale:**
- Lightweight: 135M params vs 270M (mBERT)
- Fast inference: <200ms per prediction
- Good multilingual support (104 languages)
- Fits in 8GB VRAM during training

**Alternatives Considered:**
- mBERT: Too large for 8GB constraint
- XLM-RoBERTa: Excellent quality but 3x slower
- Language-specific models: Doesn't handle code-switching

### 2. Database: PostgreSQL
**Rationale:**
- JSONB support for flexible metadata
- Strong ACID guarantees
- Full-text search capabilities
- Industry standard for production

**Alternatives Considered:**
- MongoDB: Less mature transaction support
- SQLite: Not suitable for concurrent access
- MySQL: Weaker JSON support

### 3. Hybrid Classification Approach
**Strategy:**
- Transformer model for base sentiment
- Keyword rules for stance detection
- Confidence thresholds for review flagging

**Rationale:**
- Transformers excel at sentiment nuance
- Stance often keyword-driven ("support", "oppose")
- Hybrid approach balances accuracy and interpretability

### 4. Data Format: JSONL
**Rationale:**
- Streamable for large datasets
- One record per line (easy to append)
- Compatible with HuggingFace datasets
- Human-readable for debugging

## 🚧 Challenges & Solutions

### Challenge 1: GPU Compatibility (RTX 5050)
**Problem:**
- RTX 5050 has sm_120 compute capability (Blackwell architecture)
- PyTorch stable releases only support up to sm_90
- PyTorch nightly detects GPU but crashes during kernel execution

**Solution:**
- Implemented CPU fallback training
- Optimized batch sizes for CPU (batch_size=2)
- Training time: ~20 minutes (acceptable for hackathon)

**Future:**
- PyTorch 2.8+ will add official Blackwell support (Q1 2025)
- Can switch to GPU training once stable release available

### Challenge 2: Class Imbalance
**Problem:**
- Dataset heavily skewed: 78.5% negative, 16.4% positive, 5.1% neutral
- Model would bias toward negative predictions

**Solutions Attempted:**
1. ✅ Stratified splitting (ensures balanced val/test sets)
2. ⚠️ Class weights (improved recall on minorities)
3. 🔄 Generate synthetic positive/neutral samples (future work)

**Current Strategy:**
- Use stratified split + macro F1 as optimization metric
- Flag low-confidence predictions for human review

### Challenge 3: Multilingual Text Normalization
**Problem:**
- Mixed scripts (Latin + Devanagari)
- Code-switching within sentences
- Inconsistent language labels

**Solution:**
- Detect Devanagari script → Hindi
- Check for Hinglish markers (Latin + "hai", "ka", etc.)
- Use langdetect as fallback for pure English/Hindi
- Store language tag for per-language evaluation

### Challenge 4: PyTorch Installation Issues
**Problem:**
- Multiple corrupted installations
- Nightly builds unstable on Windows
- Missing protobuf dependency

**Solution:**
1. Clean uninstall: `Remove-Item -Recurse training_env`
2. Fresh environment with stable CPU PyTorch
3. Added protobuf to requirements
4. Documented GPU incompatibility clearly

## 📊 Performance Analysis

### Dataset Statistics (After Filtering)
```
Total samples: 591 (filtered from 943)
Removed: 352 samples with needs_human_review=True

Sentiment Distribution:
- Negative: 464 (78.5%)
- Positive: 97 (16.4%)
- Neutral: 30 (5.1%)

Language Distribution:
- English: 472 (79.9%)
- Hindi: 108 (18.3%)
- Mixed: 11 (1.9%)

Train/Val/Test Split:
- Train: 471 samples
- Validation: 60 samples
- Test: 60 samples
```

### Training Configuration
```python
Model: distilbert-base-multilingual-cased
Batch size: 4 (GPU) / 2 (CPU)
Gradient accumulation: 2
Effective batch size: 8 / 4
Learning rate: 2e-5
Epochs: 2-3
Max length: 256 tokens
Mixed precision: fp16 (GPU only)
```

## 🔮 Future Improvements

### Short-term (Pre-hackathon)
- [ ] Generate more balanced synthetic data
- [ ] Add confusion matrix visualization
- [ ] Implement batch prediction API endpoint
- [ ] Create simple frontend demo

### Medium-term (Post-hackathon)
- [ ] Add explainability (LIME/SHAP)
- [ ] Implement stance classification model
- [ ] Build summarization module
- [ ] Add real-time dashboard
- [ ] Docker deployment

### Long-term (Production)
- [ ] Active learning loop for continuous improvement
- [ ] Multi-model ensemble
- [ ] Support for more Indian languages (Tamil, Telugu, Bengali)
- [ ] Semantic search over comments
- [ ] Admin moderation interface

## 🛠️ Development Environment

### Setup Used
```
OS: Windows 11
Python: 3.11.9
PyTorch: 2.9.1+cpu (stable)
Transformers: 4.46.3
CUDA: 13.0 (system), but using CPU training
IDE: VS Code with GitHub Copilot
```

### Hardware
```
CPU: Intel/AMD (standard laptop)
RAM: 16GB+
GPU: RTX 5050 (8GB VRAM, sm_120 - not compatible yet)
Storage: SSD recommended for dataset I/O
```

## 📝 Lessons Learned

1. **Start with CPU fallback**: Don't assume GPU compatibility, especially with new hardware
2. **Stratified splits are crucial**: Random splits fail with imbalanced datasets
3. **Log everything**: Comprehensive logging saved hours of debugging
4. **Modular design pays off**: Separate scripts for each pipeline stage enabled rapid iteration
5. **Document as you go**: This log was invaluable for troubleshooting and context recovery

## 🤝 Collaboration Notes

### For Team Members
- All scripts have `--help` flag for usage
- Use `--seed 42` for reproducibility
- Test on small subset first (`head -n 100 dataset.jsonl`)
- Check `outputs/` folder for metrics after training

### Code Review Checklist
- [ ] Parameterized SQL queries (no string concat)
- [ ] Error handling with try/except
- [ ] Type hints for function signatures
- [ ] Docstrings for public functions
- [ ] GPU/CPU fallback logic

## 📞 Contact & Support

For questions about specific components:
- **Backend API**: Check FastAPI docs at `/docs`
- **Data processing**: See script docstrings
- **Model training**: Review `finetune_transformer.py` comments
- **Database**: Refer to `schema.sql`

---

**Last Updated**: December 6, 2025  
**Version**: 1.0.0  
**Status**: Pre-hackathon MVP Complete
