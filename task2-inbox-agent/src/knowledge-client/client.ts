// Talks to Task 1 over its API (timeout, retries, response check).
export interface Citation { title: string; url: string }
export interface KnowledgeAnswer {
  answered: boolean;
  answer: string;
  citations: Citation[];
  ticket_id: number | null;
}

export async function askBrain(
  question: string,
  baseUrl = process.env.BRAIN_URL ?? "http://127.0.0.1:8000",
  retries = 3,
): Promise<KnowledgeAnswer> {
  let lastError: unknown;
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const response = await fetch(`${baseUrl}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question.slice(0, 2000) }),
        signal: AbortSignal.timeout(60_000),
      });
      if (!response.ok) throw new Error(`Knowledge Brain returned ${response.status}`);
      const data = (await response.json()) as KnowledgeAnswer;
      if (typeof data.answered !== "boolean" || !Array.isArray(data.citations)) {
        throw new Error("Knowledge Brain sent an unexpected response");
      }
      return data;
    } catch (error) {
      lastError = error;
      if (attempt < retries) await new Promise((r) => setTimeout(r, attempt * 2000));
    }
  }
  throw lastError;
}
