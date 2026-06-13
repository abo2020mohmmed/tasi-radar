import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()

db_url = os.getenv("DATABASE_URL", "sqlite:///./scanner.db")
if db_url.startswith("sqlite:///"):
    DB_PATH = db_url.replace("sqlite:///", "")
else:
    DB_PATH = "scanner.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create the subscribers table with new day-trading parameters, supporting migration."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Self-healing migration check: if old schema, drop it.
    try:
        cursor.execute("SELECT min_rvol FROM subscribers LIMIT 1")
    except sqlite3.OperationalError:
        print("[DATABASE] Old schema detected. Resetting database to support TASI RADAR min_rvol parameter.")
        cursor.execute("DROP TABLE IF EXISTS subscribers")
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscribers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            sector_filter TEXT DEFAULT 'All',
            min_liquidity REAL DEFAULT 5.0,
            min_rvol REAL DEFAULT 1.2,
            min_score INTEGER DEFAULT 0,
            force_bullish INTEGER DEFAULT 0,
            enable_rvol_filter INTEGER DEFAULT 0,
            enable_st_filter INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_subscriber(email: str, sector_filter: str = "All", min_liquidity: float = 5.0, min_rvol: float = 1.2, min_score: int = 0, force_bullish: int = 0, enable_rvol_filter: int = 0, enable_st_filter: int = 0):
    """Adds a new subscriber or updates active filters in the SQLite DB."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO subscribers (email, sector_filter, min_liquidity, min_rvol, min_score, force_bullish, enable_rvol_filter, enable_st_filter)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                sector_filter=excluded.sector_filter,
                min_liquidity=excluded.min_liquidity,
                min_rvol=excluded.min_rvol,
                min_score=excluded.min_score,
                force_bullish=excluded.force_bullish,
                enable_rvol_filter=excluded.enable_rvol_filter,
                enable_st_filter=excluded.enable_st_filter
        """, (email.strip().lower(), sector_filter, min_liquidity, min_rvol, min_score, force_bullish, enable_rvol_filter, enable_st_filter))
        conn.commit()
        return True
    except Exception as e:
        print(f"[DATABASE ERROR] Failed to save subscriber: {e}")
        return False
    finally:
        conn.close()

def get_subscribers():
    """Retrieve all day-trading alert subscribers."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, sector_filter, min_liquidity, min_rvol, min_score, force_bullish, enable_rvol_filter, enable_st_filter, created_at FROM subscribers")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def remove_subscriber(email: str):
    """Remove a subscriber from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM subscribers WHERE email = ?", (email.strip().lower(),))
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    return rows_affected > 0
