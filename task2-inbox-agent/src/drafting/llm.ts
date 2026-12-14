// One small function that asks Gemini and returns JSON.
export async function askLLM<T>(prompt: string): Promise<T> {
  const key = process.env.GEMINI_API_KEY;
  if (!key) throw new Error("GEMINI_API_KEY is missing from the .env file");
  const model = process.env.GEMINI_MODEL ?? "gemini-3.5-flash-lite";

  const response = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": key },
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }] }],
        generationConfig: { responseMimeType: "application/json" },
      }),
      signal: AbortSignal.timeout(60_000),
    },
  );
  if (!response.ok) throw new Error(`Gemini returned ${response.status}: ${await response.text()}`);
  const data: any = await response.json();
  return JSON.parse(data.candidates[0].content.parts[0].text) as T;
}
