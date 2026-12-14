// Runs: email -> classify -> Knowledge Brain -> draft -> save.
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { classify, type Email } from "./classify.ts";
import { askBrain } from "../knowledge-client/client.ts";
import { draftReply } from "../drafting/draft.ts";

if (existsSync("../.env")) process.loadEnvFile("../.env");

const emails: Email[] = JSON.parse(readFileSync("src/email/emails.json", "utf8"));
const limit = Number(process.argv[2] ?? 2);
const results: object[] = [];

for (const email of emails.slice(0, limit)) {
  try {
    const labels = await classify(email);
    const facts = await askBrain(labels.question);
    const draft = await draftReply(email, facts);
    results.push({ email, labels, facts, draft, status: "needs_review" });
    console.log(`\n=== ${email.id}: ${labels.intent} (${labels.urgency}) ===\n${draft}`);
  } catch (error) {
    console.error(`${email.id} failed:`, (error as Error).message);
  }
  writeFileSync("drafts.json", JSON.stringify(results, null, 2));
}
