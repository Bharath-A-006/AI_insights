"""
SQLite persistence layer.

Tables:
  agents           - one row per initialized persona (id, name, domain, persona_json, created_at)
  posts            - published posts (id, agent_id, text, rationale, sources_json, created_at)
  rejected_topics  - topics the editorial judge turned down (for transparency / debugging)
  seen_topics      - hash of every topic title/url the agent has already considered,
                     accepted or not, so it never re-evaluates or republishes the same thing
"""

import sqlite3
import json
import hashlib
import uuid
from datetime import datetime, timezone
from contextlib import contextmanager
import push

DB_PATH = "agent_memory.db"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                domain TEXT NOT NULL,
                persona_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                text TEXT NOT NULL,
                rationale TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS rejected_topics (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS seen_topics (
                agent_id TEXT NOT NULL,
                topic_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (agent_id, topic_hash)
            )
        """)


def topic_hash(title: str) -> str:
    return hashlib.sha256(title.strip().lower().encode("utf-8")).hexdigest()


def create_agent(name: str, domain: str, persona: dict) -> str:
    agent_id = str(uuid.uuid4())
    with _conn() as c:
        c.execute(
            "INSERT INTO agents (id, name, domain, persona_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (agent_id, name, domain, json.dumps(persona), _now_iso()),
        )
    return agent_id


def get_agent(agent_id: str):
    with _conn() as c:
        row = c.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "domain": row["domain"],
            "persona": json.loads(row["persona_json"]),
            "created_at": row["created_at"],
        }


def list_agent_ids():
    with _conn() as c:
        return [r["id"] for r in c.execute("SELECT id FROM agents").fetchall()]


def add_post(agent_id: str, text: str, rationale: str, sources: list) -> dict:
    # If this agent already has a post with the same primary source URL, update it
    created_at = _now_iso()
    primary_url = None
    if isinstance(sources, list) and len(sources) > 0:
        try:
            primary_url = sources[0]
        except Exception:
            primary_url = None

    with _conn() as c:
        if primary_url:
            # match by URL substring inside the JSON-serialized sources list
            row = c.execute(
                "SELECT id FROM posts WHERE agent_id = ? AND sources_json LIKE ?",
                (agent_id, f"%{primary_url}%"),
            ).fetchone()
            if row:
                post_id = row["id"]
                c.execute(
                    "UPDATE posts SET text = ?, rationale = ?, sources_json = ?, created_at = ? WHERE id = ?",
                    (text, rationale, json.dumps(sources), created_at, post_id),
                )
                post = {"id": post_id, "createdAt": created_at, "text": text, "rationale": rationale, "sources": sources}
                try:
                    push.publish_sync(agent_id, post)
                except Exception:
                    pass
                return post

        # otherwise create a new post
        post_id = str(uuid.uuid4())
        c.execute(
            "INSERT INTO posts (id, agent_id, text, rationale, sources_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (post_id, agent_id, text, rationale, json.dumps(sources), created_at),
        )
        post = {"id": post_id, "createdAt": created_at, "text": text, "rationale": rationale, "sources": sources}
        try:
            push.publish_sync(agent_id, post)
        except Exception:
            pass

    return post


def get_posts(agent_id: str) -> list:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM posts WHERE agent_id = ? ORDER BY created_at DESC", (agent_id,)
        ).fetchall()
        return [
            {
                "id": r["id"],
                "createdAt": r["created_at"],
                "text": r["text"],
                "rationale": r["rationale"],
                "sources": json.loads(r["sources_json"]),
            }
            for r in rows
        ]


def add_rejected(agent_id: str, topic: str, reason: str):
    with _conn() as c:
        c.execute(
            "INSERT INTO rejected_topics (id, agent_id, topic, reason, created_at) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), agent_id, topic, reason, _now_iso()),
        )


def mark_seen(agent_id: str, title: str):
    h = topic_hash(title)
    with _conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO seen_topics (agent_id, topic_hash, created_at) VALUES (?, ?, ?)",
            (agent_id, h, _now_iso()),
        )


def is_seen(agent_id: str, title: str) -> bool:
    h = topic_hash(title)
    with _conn() as c:
        row = c.execute(
            "SELECT 1 FROM seen_topics WHERE agent_id = ? AND topic_hash = ?", (agent_id, h)
        ).fetchone()
        return row is not None


def get_seen_count(agent_id: str) -> int:
    with _conn() as c:
        row = c.execute(
            "SELECT COUNT(*) AS count FROM seen_topics WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        return row["count"] if row else 0


def get_rejected_count(agent_id: str) -> int:
    with _conn() as c:
        row = c.execute(
            "SELECT COUNT(*) AS count FROM rejected_topics WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        return row["count"] if row else 0
