import json

from app import tickets
from app.answer import LLMAnswer, answer_question
from ingestion.database import connect
from retrieval.index import build_index


class FakeModel:
    def embed(self, texts):
        return [
            [t.lower().count("refund"), t.lower().count("email"), 0.01] for t in texts
        ]

    def query_embed(self, text):
        return self.embed([text])


def setup(tmp_path):
    conn = connect(tmp_path / "test.db")
    (tmp_path / "1.json").write_text(
        json.dumps(
            {
                "title": "Refunds",
                "url": "https://example.com/1",
                "breadcrumbs": [],
                "text": "refund steps",
            }
        )
    )
    build_index(conn, FakeModel(), tmp_path)
    return conn


def test_answer_has_citation(tmp_path):
    llm = lambda prompt: LLMAnswer(answered=True, answer="Do this.", sources=[1])
    result = answer_question(setup(tmp_path), FakeModel(), llm, "refund?")
    assert result["citations"][0]["url"] == "https://example.com/1"


def test_abstains_without_valid_source(tmp_path):
    llm = lambda prompt: LLMAnswer(answered=True, answer="Guess", sources=[9])
    result = answer_question(setup(tmp_path), FakeModel(), llm, "refund?")
    assert result["answered"] is False


def test_expert_answer_needs_approval(tmp_path):
    conn = setup(tmp_path)
    ticket_id = tickets.create_ticket(conn, "email limit?")
    assert not tickets.approve(conn, ticket_id, tmp_path)
    tickets.save_answer(conn, ticket_id, "The email limit answer.")
    assert tickets.approve(conn, ticket_id, tmp_path)
    assert (tmp_path / f"expert-{ticket_id}.json").exists()
