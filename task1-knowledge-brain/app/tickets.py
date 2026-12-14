"""Questions for a human expert, and approved answers going back into memory."""

import json
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question    TEXT NOT NULL,
    answer      TEXT,
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def create_ticket(conn, question: str) -> int:
    conn.execute(SCHEMA)
    with conn:
        cursor = conn.execute("INSERT INTO tickets (question) VALUES (?)", (question,))
    return cursor.lastrowid


def list_tickets(conn) -> list[dict]:
    conn.execute(SCHEMA)
    rows = conn.execute("SELECT id, question, answer, status FROM tickets")
    return [dict(zip(("id", "question", "answer", "status"), row)) for row in rows]


def save_answer(conn, ticket_id: int, answer: str) -> bool:
    conn.execute(SCHEMA)
    with conn:
        cursor = conn.execute(
            "UPDATE tickets SET answer = ?, status = 'answered' "
            "WHERE id = ? AND status != 'approved'",
            (answer, ticket_id),
        )
    return cursor.rowcount == 1


def approve(conn, ticket_id: int, articles_dir: Path) -> bool:
    """After review, save the answer as an article so it can be searched."""
    conn.execute(SCHEMA)
    row = conn.execute(
        "SELECT question, answer FROM tickets WHERE id = ? AND status = 'answered'",
        (ticket_id,),
    ).fetchone()
    if row is None:
        return False
    article = {
        "title": row[0],
        "url": f"expert-answer:ticket-{ticket_id}",
        "breadcrumbs": ["Expert answers"],
        "text": row[1],
    }
    articles_dir.mkdir(parents=True, exist_ok=True)
    (articles_dir / f"expert-{ticket_id}.json").write_text(
        json.dumps(article, ensure_ascii=False), encoding="utf-8"
    )
    with conn:
        conn.execute(
            "UPDATE tickets SET status = 'approved' WHERE id = ?", (ticket_id,)
        )
    return True
