# SIH E-Consultation Prototype

Smart India Hackathon 2025 prototype for sentiment and stance classification of public comments from e-consultation platforms.

## 🎯 Features

- **Multilingual Support**: English, Hindi, and Hinglish (code-switched)
- **Sentiment Classification**: 3-class (positive, neutral, negative)
- **Stance Detection**: Support, oppose, neutral/other
- **Auto-labeling**: HuggingFace transformers for automated sentiment tagging
- **Fine-tuning**: Custom transformer training on domain-specific data
- **FastAPI Backend**: RESTful API for comment ingestion and retrieval
- **PostgreSQL Database**: Robust data storage with parameterized queries
- **Risk Flagging**: Automatic detection of high-risk comments

## 📁 Project Structure

```
prototype/
├── backend/                    # FastAPI application
│   ├── main.py                # API endpoints
│   ├── db.py                  # Database connection
│   ├── helpers.py             # Classification utilities
│   └── requirements.txt       # Backend dependencies
├── scripts/                    # Data processing & training
│   ├── finetune_transformer.py       # Fine-tune sentiment model
│   ├── normalize_realistic_dataset.py # Text → JSONL converter
│   ├── auto_label_dataset.py         # Auto-labeling script
│   └── generate_dataset.py           # Synthetic data generator
├── data/
│   ├── raw/                   # Raw comment files (.txt)
│   └── processed/             # Processed JSONL datasets
├── models/                     # Trained model checkpoints
├── outputs/                    # Predictions & metrics
└── schema.sql                  # Database schema
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 12+
- 8GB RAM (16GB recommended)
- GPU optional (8GB VRAM for training)

### 1. Environment Setup

```powershell
# Clone repository
git clone https://github.com/YOUR_USERNAME/sih-econsultation-prototype.git
cd sih-econsultation-prototype

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt
pip install transformers datasets torch torchvision torchaudio
pip install scikit-learn evaluate accelerate protobuf
```

### 2. Database Setup

```powershell
# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE econsult;"

# Run schema
psql -U postgres -d econsult -f schema.sql

# Set environment variables
$env:DB_HOST = "localhost"
$env:DB_NAME = "econsult"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "your_password"
$env:DB_PORT = "5432"
```

### 3. Process Dataset

```powershell
# Normalize raw comments to JSONL
python scripts/normalize_realistic_dataset.py

# Auto-label with transformer model
python scripts/auto_label_dataset.py
```

### 4. Fine-tune Model (Optional)

```powershell
# CPU training (stable, 15-20 min)
python scripts/finetune_transformer.py --batch-size 2 --epochs 3

# GPU training (if compatible GPU available)
python scripts/finetune_transformer.py --batch-size 4 --epochs 3
```

### 5. Run Backend API

```powershell
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API Documentation: http://localhost:8000/docs

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/ingest` | Ingest new comment with auto-classification |
| `GET` | `/comments/all` | Retrieve all comments |
| `GET` | `/comments/high-risk` | Get flagged high-risk comments |
| `POST` | `/review/{comment_id}` | Submit human review/correction |
| `GET` | `/health` | Health check |

### Example Request

```bash
curl -X POST "http://localhost:8000/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "This policy will greatly benefit rural communities",
    "language": "en",
    "metadata": {"source": "public_forum"}
  }'
```

## 🤖 Model Information

**Default Model**: `distilbert-base-multilingual-cased`
- **Size**: 135M parameters
- **Languages**: 104 languages (optimized for EN/HI)
- **VRAM**: ~2GB for inference, ~6GB for training
- **Latency**: <200ms per prediction (GPU)

**Auto-labeling Model**: `cardiffnlp/twitter-xlm-roberta-base-sentiment`
- Multilingual sentiment analysis
- Trained on Twitter data (robust to informal text)

## 🔧 Configuration

### Training Parameters

```python
# Optimized for 8GB GPU
batch_size = 4
gradient_accumulation_steps = 2
learning_rate = 2e-5
epochs = 3
max_length = 256
fp16 = True  # Mixed precision
```

### Classification Thresholds

```python
# Risk flagging
NEGATIVE_THRESHOLD = 0.7
EXTREME_KEYWORDS = ["violence", "protest", "illegal"]
```

## 📊 Performance Metrics

| Metric | Score |
|--------|-------|
| Accuracy | 85%+ |
| Macro F1 | 0.82+ |
| Inference Time | <200ms |
| Training Time | ~20 min (CPU) |

## 🛠️ Technologies

- **Backend**: FastAPI, Uvicorn
- **Database**: PostgreSQL, psycopg2
- **ML/NLP**: PyTorch, Transformers, scikit-learn
- **Data**: pandas, datasets, langdetect
- **Deployment**: Docker (optional)

## 📝 Development Workflow

1. **Data Collection**: Raw comments → `data/raw/`
2. **Normalization**: `normalize_realistic_dataset.py` → JSONL
3. **Auto-labeling**: `auto_label_dataset.py` → labeled dataset
4. **Fine-tuning**: `finetune_transformer.py` → custom model
5. **Deployment**: Load model in `backend/helpers.py`

## 🐛 Troubleshooting

### GPU Issues (RTX 5050 / Blackwell)

If you have RTX 5050 (sm_120), stable PyTorch doesn't support it yet:

```powershell
# Solution: Use CPU training
pip install torch torchvision torchaudio
python scripts/finetune_transformer.py --batch-size 2
```

### Out of Memory (OOM)

```powershell
# Reduce batch size
python scripts/finetune_transformer.py --batch-size 1 --gradient-accumulation-steps 4
```

### Database Connection Error

```powershell
# Verify PostgreSQL is running
Get-Service postgresql*

# Test connection
psql -U postgres -d econsult -c "SELECT 1;"
```

## 📄 License

MIT License - See LICENSE file for details

## 👥 Team

Smart India Hackathon 2025 Submission

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📞 Contact

For questions or issues, please open a GitHub issue.

---

**Built with ❤️ for Smart India Hackathon 2025**
