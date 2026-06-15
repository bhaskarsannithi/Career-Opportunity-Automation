import sqlite3
import os
import hashlib
from datetime import datetime

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "data", "sent_opportunities.db")

def init_db(db_path=DEFAULT_DB_PATH):
    """Initializes the SQLite database and creates the necessary tables."""
    # Ensure the directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create table for tracking sent opportunities
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sent_opportunities (
            opportunity_hash TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            url TEXT,
            category TEXT,
            score REAL,
            date_sent TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

def generate_hash(title, company, url):
    """Generates a unique hash for an opportunity to act as its identifier."""
    # Fallback to title+company if URL is missing or empty
    unique_str = f"{title.lower()}|{company.lower()}|{url or ''}"
    return hashlib.sha256(unique_str.encode("utf-8")).hexdigest()

def is_already_sent(opportunity_hash, db_path=DEFAULT_DB_PATH):
    """Checks if an opportunity has already been sent to the user."""
    if not os.path.exists(db_path):
        init_db(db_path)
        return False
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT 1 FROM sent_opportunities WHERE opportunity_hash = ?", 
        (opportunity_hash,)
    )
    result = cursor.fetchone()
    
    conn.close()
    return result is not None

def mark_as_sent(opportunities, db_path=DEFAULT_DB_PATH):
    """Inserts a list of sent opportunities into the database to prevent future duplicates.
    
    Args:
        opportunities: A list of dictionaries containing opportunity details.
        db_path: Path to the SQLite database.
    """
    if not opportunities:
        return
        
    if not os.path.exists(db_path):
        init_db(db_path)
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    for opp in opportunities:
        opp_hash = opp.get("hash") or generate_hash(opp["title"], opp["company"], opp.get("url", ""))
        cursor.execute(
            """
            INSERT OR IGNORE INTO sent_opportunities 
            (opportunity_hash, title, company, url, category, score, date_sent)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                opp_hash,
                opp["title"],
                opp["company"],
                opp.get("url"),
                opp.get("category", "General"),
                opp.get("score", 0.0),
                now
            )
        )
        
    conn.commit()
    conn.close()
