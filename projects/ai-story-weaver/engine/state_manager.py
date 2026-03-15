import json
import sqlite3
import os
from models.story import StoryState

DB_PATH = os.getenv("DB_PATH", "stories.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stories (
                id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def save_story(state: StoryState):
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO stories (id, state_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (state.id, state.model_dump_json())
        )
        conn.commit()


def load_story(story_id: str) -> StoryState | None:
    with get_connection() as conn:
        row = conn.execute("SELECT state_json FROM stories WHERE id = ?", (story_id,)).fetchone()
    if not row:
        return None
    return StoryState.model_validate_json(row["state_json"])


def list_stories() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, state_json, updated_at FROM stories ORDER BY updated_at DESC LIMIT 20"
        ).fetchall()
    result = []
    for row in rows:
        data = json.loads(row["state_json"])
        result.append({
            "id": row["id"],
            "title": data["title"],
            "genre": data["genre"],
            "chapter": data["current_chapter"],
            "is_complete": data["is_complete"],
            "updated_at": row["updated_at"],
        })
    return result
