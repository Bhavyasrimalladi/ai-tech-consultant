"""Builds one dashboard page from the Task 3 results. Read-only."""

import json
import webbrowser
from html import escape
from pathlib import Path

CSS = """body{font-family:Segoe UI,sans-serif;background:#F3F6F9;color:#14213D;max-width:960px;margin:auto;padding:2rem}
h2{border-bottom:4px solid #0F766E}.cards{display:flex;gap:1rem}.card{flex:1;background:#fff;border-radius:10px;padding:1rem}
.card b{display:block;font-size:1.8rem;color:#0F766E}table{width:100%;background:#fff;border-collapse:collapse;margin-top:1rem}
th,td{text-align:left;padding:.6rem;border-bottom:1px solid #D8DEE9}th{background:#14213D;color:#fff}"""


def section(folder: Path) -> str:
    data = json.loads((folder / "data.json").read_text(encoding="utf-8"))
    checks = json.loads((folder / "checks.json").read_text(encoding="utf-8"))
    hours = {}
    for line in (folder / "estimate.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) == 5 and "-" in cells[3] and cells[3][0].isdigit():
            hours[cells[1]] = cells[3]
    total = (folder / "estimate.md").read_text(encoding="utf-8").split("Total: ")[-1]
    status = (
        "Approved"
        if (folder / "proposal_APPROVED.md").exists()
        else "Waiting for approval"
    )
    rows = ""
    for r in data["requirements"]:
        c = checks.get(r["id"], {})
        links = " ".join(
            f'<a href="{escape(x["url"])}">source</a>'
            for x in c.get("citations", [])
            if x["url"].startswith("https://")
        )
        fit = "In help center (verify)" if c.get("answered") else "Needs confirmation"
        rows += (
            f"<tr><td>{escape(r['title'])}</td><td>{fit} {links}</td>"
            f"<td>{escape(hours.get(r['id'], '-'))}</td></tr>"
        )
    proposal = (folder / "proposal_DRAFT.md").read_text(encoding="utf-8")
    changes = ""
    if "## Changes since" in proposal:
        part = proposal.split("## Changes since", 1)[1].split("## Please confirm")[0]
        changes = f"<div class='card' style='white-space:pre-wrap'>Changes since{escape(part)}</div>"
    questions = "".join(
        f"<li>{escape(str(q))}</li>" for q in data.get("open_questions", [])
    )
    return (
        f"<h2>{escape(folder.name)}</h2><div class='cards'>"
        f"<div class='card'>Requirements<b>{len(data['requirements'])}</b></div>"
        f"<div class='card'>Estimate<b>{escape(total.strip())}</b></div>"
        f"<div class='card'>Status<b>{status}</b></div></div>"
        f"<table><tr><th>Requirement</th><th>Feasibility</th><th>Hours</th></tr>{rows}</table>"
        f"{changes}<h3>Open questions</h3><ul>{questions}</ul>"
    )


folders = sorted(p for p in Path("out").iterdir() if (p / "proposal_DRAFT.md").exists())
page = Path("out/dashboard.html")
page.write_text(
    f"<!doctype html><meta charset='utf-8'><title>Scope Dashboard</title><style>{CSS}</style>"
    f"<h1>Meeting to Scope</h1>{''.join(map(section, folders))}",
    encoding="utf-8",
)
print(f"Created {page}")
webbrowser.open(page.resolve().as_uri())
