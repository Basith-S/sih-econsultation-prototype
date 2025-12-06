CREATE TABLE comments (
    comment_id UUID PRIMARY KEY,
    raw_text TEXT NOT NULL,
    source VARCHAR(100),
    timestamp TIMESTAMP,
    user_type VARCHAR(50),
    language VARCHAR(20),
    region VARCHAR(50),

    auto_language VARCHAR(20),
    auto_sentiment VARCHAR(20),
    auto_priority VARCHAR(30),
    auto_stance VARCHAR(30),

    reviewed BOOLEAN DEFAULT FALSE,
    reviewer_id VARCHAR(50),
    human_edits JSONB,
    review_timestamp TIMESTAMP,

    ingestion_version INT DEFAULT 1
);

CREATE TABLE model_versions (
    model_version SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    date TIMESTAMP,
    training_data_hash TEXT
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id SERIAL PRIMARY KEY,
    comment_id UUID NOT NULL REFERENCES comments(comment_id) ON DELETE CASCADE,
    reviewer_id VARCHAR(100) NOT NULL,
    reviewed_at TIMESTAMP DEFAULT now(),
    reviewed_sentiment VARCHAR(20),
    reviewed_priority VARCHAR(30),
    reviewed_stance VARCHAR(30),
    reviewed_language VARCHAR(20),
    notes TEXT,
    ingestion_version INT DEFAULT 1
);

-- Add a pointer to the latest review for fast access (optional but useful)
ALTER TABLE comments
    ADD COLUMN IF NOT EXISTS last_review_id INT;