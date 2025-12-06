# backend/main.py
# Run: uvicorn main:app --reload

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
import json
from psycopg2.extras import Json
from db import get_connection
from helpers import detect_language, simple_sentiment, priority_score, simple_stance

app = FastAPI(title="SIH E-Consultation API")

class CommentIngest(BaseModel):
    raw_text: str
    source: str
    timestamp: str
    user_type: str
    language: str
    region: str

class ReviewIn(BaseModel):
    reviewer_id: str
    reviewed_sentiment: Optional[str] = None
    reviewed_priority: Optional[str] = None
    reviewed_stance: Optional[str] = None
    reviewed_language: Optional[str] = None
    notes: Optional[str] = None
@app.post("/ingest")
def ingest_comment(comment: CommentIngest):
    comment_id = str(uuid4())
    
    auto_language = detect_language(comment.raw_text)
    auto_sentiment = simple_sentiment(comment.raw_text)
    auto_priority = priority_score(comment.raw_text)
    auto_stance = simple_stance(comment.raw_text)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        """INSERT INTO comments (comment_id, raw_text, source, timestamp, user_type, language, region, 
           auto_language, auto_sentiment, auto_priority, auto_stance)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (comment_id, comment.raw_text, comment.source, comment.timestamp, 
         comment.user_type, comment.language, comment.region,
         auto_language, auto_sentiment, auto_priority, auto_stance)
    )
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return {"status": "ok", "comment_id": comment_id}

@app.post("/review/{comment_id}")
def review_comment(comment_id: str, review: ReviewIn):
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Verify comment exists
        cursor.execute(
            """SELECT comment_id, auto_language, auto_sentiment, auto_priority, auto_stance, ingestion_version
               FROM comments WHERE comment_id = %s""",
            (comment_id,)
        )
        comment_row = cursor.fetchone()
        
        if not comment_row:
            raise HTTPException(status_code=404, detail="Comment not found")
        
        auto_language = comment_row[1]
        auto_sentiment = comment_row[2]
        auto_priority = comment_row[3]
        auto_stance = comment_row[4]
        ingestion_version = comment_row[5] if len(comment_row) > 5 else 1
        
        # Insert into reviews
        cursor.execute(
            """INSERT INTO reviews (comment_id, reviewer_id, reviewed_sentiment, reviewed_priority, 
               reviewed_stance, reviewed_language, notes, ingestion_version)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               RETURNING review_id, reviewed_at""",
            (comment_id, review.reviewer_id, review.reviewed_sentiment, review.reviewed_priority,
             review.reviewed_stance, review.reviewed_language, review.notes, ingestion_version)
        )
        review_row = cursor.fetchone()
        review_id = review_row[0]
        reviewed_at = review_row[1].isoformat()
        
        # Build human_edits JSON
        human_edits = {
            "auto": {
                "sentiment": auto_sentiment,
                "priority": auto_priority,
                "stance": auto_stance,
                "language": auto_language
            },
            "review": {
                "sentiment": review.reviewed_sentiment,
                "priority": review.reviewed_priority,
                "stance": review.reviewed_stance,
                "language": review.reviewed_language
            },
            "notes": review.notes,
            "reviewer_id": review.reviewer_id,
            "reviewed_at": reviewed_at,
            "review_id": review_id
        }
        
        # Update comments row
        cursor.execute(
            """UPDATE comments
               SET reviewed = TRUE,
                   reviewer_id = %s,
                   human_edits = %s,
                   review_timestamp = %s,
                   last_review_id = %s
               WHERE comment_id = %s""",
            (review.reviewer_id, Json(human_edits), reviewed_at, review_id, comment_id)
        )
        
        conn.commit()
        return {"status": "ok", "review_id": review_id}
        
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/comments/high-risk")
def get_high_risk_comments(limit: int = 50, since: Optional[str] = None):
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        query = """
            SELECT comment_id, raw_text, timestamp, user_type, region, 
                   auto_priority, auto_sentiment, auto_language, reviewed, human_edits
            FROM comments
            WHERE auto_priority = 'higher_risk' 
               OR human_edits->'review'->>'priority' = 'higher_risk'
        """
        params = []
        
        if since:
            query += " AND timestamp >= %s"
            params.append(since)
        
        query += " ORDER BY timestamp DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            results.append({
                "comment_id": row[0],
                "raw_text": row[1],
                "timestamp": row[2].isoformat() if row[2] else None,
                "user_type": row[3],
                "region": row[4],
                "auto_priority": row[5],
                "auto_sentiment": row[6],
                "auto_language": row[7],
                "reviewed": row[8],
                "human_edits": row[9] if row[9] else None
            })
        
        return results
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/comments/all")
def get_all_comments(limit: int = 200, since: Optional[str] = None):
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            """SELECT comment_id, raw_text, timestamp, user_type, region,
                      auto_priority, auto_sentiment, auto_language,
                      reviewed, human_edits
               FROM comments
               WHERE (%s IS NULL OR timestamp >= %s)
               ORDER BY timestamp DESC
               LIMIT %s""",
            (since, since, limit)
        )
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            results.append({
                "comment_id": row[0],
                "raw_text": row[1],
                "timestamp": row[2].isoformat() if row[2] else None,
                "user_type": row[3],
                "region": row[4],
                "auto_priority": row[5],
                "auto_sentiment": row[6],
                "auto_language": row[7],
                "reviewed": row[8],
                "human_edits": row[9] if row[9] else None
            })
        
        return results
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/")
def read_root():
    return {"message": "E-Consultation Sentiment & Stance API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
