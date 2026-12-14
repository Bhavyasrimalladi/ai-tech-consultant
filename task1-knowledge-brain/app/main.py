"""The Knowledge Brain API. Tasks 2 and 3 call this."""

import logging

from fastapi import FastAPI, HTTPException
from ingestion.database import connect
from pydantic import BaseModel, Field
from retrieval.index import build_index, load_model

from app import tickets
from app.answer import answer_question, gemini
from app.config import ARTICLES_DIR

logger = logging.getLogger(__name__)
app = FastAPI(title="Knowledge Brain API")
app.state.model = None
app.state.llm = gemini


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class ExpertAnswer(BaseModel):
    answer: str = Field(min_length=3)


def model():
    if app.state.model is None:  # load once, on first use
        app.state.model = load_model()
    return app.state.model


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query")
def query(body: Question):
    conn = connect()
    try:
        try:
            result = answer_question(conn, model(), app.state.llm, body.question)
        except Exception:
            logger.exception("Could not answer")
            raise HTTPException(503, "Answering is unavailable. Try again shortly.")
        result["ticket_id"] = (
            None if result["answered"] else tickets.create_ticket(conn, body.question)
        )
        return result
    finally:
        conn.close()


@app.get("/tickets")
def get_tickets():
    conn = connect()
    try:
        return tickets.list_tickets(conn)
    finally:
        conn.close()


@app.post("/tickets/{ticket_id}/answer")
def answer_ticket(ticket_id: int, body: ExpertAnswer):
    conn = connect()
    try:
        if not tickets.save_answer(conn, ticket_id, body.answer):
            raise HTTPException(404, "No unapproved ticket with that id")
        return {"status": "answered"}
    finally:
        conn.close()


@app.post("/tickets/{ticket_id}/approve")
def approve_ticket(ticket_id: int):
    conn = connect()
    try:
        if not tickets.approve(conn, ticket_id, ARTICLES_DIR):
            raise HTTPException(409, "Ticket must be answered first")
        build_index(conn, model(), ARTICLES_DIR)
        return {"status": "approved"}
    finally:
        conn.close()


# --- Simple chat screen ---
from fastapi.responses import FileResponse

from app.config import BASE_DIR


@app.get("/", include_in_schema=False)
def chat_screen():
    return FileResponse(BASE_DIR / "app" / "chat.html")
