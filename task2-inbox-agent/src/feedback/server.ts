// Review screen, feedback storage and the auto-send rule. (Sending is simulated.)
import { createServer } from "node:http";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const NEEDED = 20;
const NEVER_AUTO = ["complaint", "billing_refund"];
const load = (file: string): any[] => (existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : []);
const save = (file: string, data: unknown) => writeFileSync(file, JSON.stringify(data, null, 2));

// Unchanged sends in a row for one intent. An edit or rejection resets it.
function streak(history: any[], intent: string): number {
    let count = 0;
    for (const f of history.filter((f) => f.intent === intent)) {
        count = f.action === "send" && f.final.trim() === f.draft.trim() ? count + 1 : 0;
    }
    return count;
}

const PAGE = `<!doctype html><meta charset="utf-8"><title>Inbox Review</title>
<style>body{font-family:system-ui;max-width:760px;margin:2rem auto}textarea{width:100%;height:12rem}
section{border:1px solid #ccc;border-radius:8px;padding:1rem;margin:1rem 0}</style>
<h1>Inbox Review</h1><div id="list"></div>
<script>
function el(parent, tag, text){const e=document.createElement(tag);e.textContent=text;parent.append(e);return e}
async function show(){
  const items=await (await fetch("/drafts")).json(), list=document.getElementById("list");
  list.textContent="";
  for(const d of items){
    const s=el(list,"section","");
    el(s,"b",d.email.subject+" | "+d.labels.intent+" | "+d.status+" | trust "+d.streak+"/${NEEDED}");
    el(s,"p",d.email.body);
    const box=el(s,"textarea",d.final ?? d.draft);
    const buttons = d.status==="needs_review" ? [["Send","send"],["Reject","reject"]]
      : d.status==="auto_sent" ? [["Report a problem","reject"]] : [];
    for(const [label,action] of buttons){
      el(s,"button",label).onclick=async()=>{
        await fetch("/review",{method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({id:d.email.id,action,text:box.value})});
        show();
      };
    }
  }
}
show();
</script>`;

createServer(async (req, res) => {
    const drafts = load("drafts.json");
    const history = load("feedback.json");

    if (req.method === "GET" && req.url === "/drafts") {
        for (const d of drafts) {
            const trusted = streak(history, d.labels.intent) >= NEEDED;
            if (d.status === "needs_review" && trusted && d.facts.answered && !NEVER_AUTO.includes(d.labels.intent)) {
                d.status = "auto_sent";
            }
        }
        save("drafts.json", drafts);
        res.setHeader("Content-Type", "application/json");
        return res.end(JSON.stringify(drafts.map((d) => ({ ...d, streak: streak(history, d.labels.intent) }))));
    }

    if (req.method === "POST" && req.url === "/review" && req.headers["content-type"] === "application/json") {
        let body = "";
        for await (const part of req) body += part;
        const { id, action, text } = JSON.parse(body);
        const item = drafts.find((d) => d.email.id === id);
        const allowed = item && (item.status === "needs_review" || (item.status === "auto_sent" && action === "reject"));
        if (!allowed || !["send", "reject"].includes(action) || typeof text !== "string") {
            res.statusCode = 400;
            return res.end("Not allowed");
        }
        history.push({ intent: item.labels.intent, draft: item.draft, final: text.replace(/\r\n/g, "\n"), action });
        item.status = action === "send" ? "sent" : "rejected";
        item.final = text;
        save("feedback.json", history);
        save("drafts.json", drafts);
        return res.end("ok");
    }

    res.setHeader("Content-Type", "text/html; charset=utf-8");
    res.end(PAGE);
}).listen(3000, "127.0.0.1", () => console.log("Review screen: http://127.0.0.1:3000"));