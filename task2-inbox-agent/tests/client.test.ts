import { test } from "node:test";
import assert from "node:assert/strict";
import { askBrain } from "../src/knowledge-client/client.ts";

test("accepts a valid answer", async () => {
  globalThis.fetch = async () =>
    Response.json({ answered: true, answer: "Yes", citations: [], ticket_id: null });
  assert.equal((await askBrain("q", "http://x", 1)).answer, "Yes");
});

test("rejects a server error", async () => {
  globalThis.fetch = async () => new Response("", { status: 503 });
  await assert.rejects(askBrain("q", "http://x", 1), /503/);
});
