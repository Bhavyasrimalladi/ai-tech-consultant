# AI Tech Consultant (JD4 Capstone)

## What it does
1. **Knowledge Brain (Python):** crawls the Brilliant Directories help center and answers questions with citations. Creates a ticket when it cannot answer.
2. **Inbox Agent (TypeScript):** classifies emails, asks the Brain through its API, drafts replies for human review.
3. **Meeting to Scope (Python):** turns transcripts into a scope, estimate and proposal, compares follow-ups, needs approval.

## Setup (Windows PowerShell)
Put `GEMINI_API_KEY=...` in a `.env` file in this folder. Then:
```
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run
- Task 1 (in task1-knowledge-brain): `python -m ingestion.update`, then `python -m uvicorn app.main:app`. Chat: http://127.0.0.1:8000, API docs: /docs
- Task 2 (in task2-inbox-agent): `npm install`, `npm start`, then `npx tsx src/feedback/server.ts` (http://127.0.0.1:3000)
- Task 3 (in task3-meeting-to-scope): `python app/scope.py transcripts/sample_meeting1.txt`

## Not finished / limitations
- Screenshot (image) understanding is not built.
- Some article titles show a generic page heading.
- Inbox Agent has 5 sample emails, not the required 50.
- Human edits are stored but do not yet improve later drafts.
- No model routing or MCP yet. Full evaluation not done.
- Sample meeting transcripts are scripted, not recorded.
- Sending email is simulated. Expert and review screens have no login.

## AI assistance
Claude generated code and documentation drafts. I set up, ran and checked the project.