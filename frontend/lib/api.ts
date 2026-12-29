import type { Answer, Mode } from "./types";

const CONNECTION_ERROR = "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.";

async function post(path: string, body: unknown): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(CONNECTION_ERROR);
  }
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    throw new Error(typeof detail === "string" ? detail : CONNECTION_ERROR);
  }
  return response;
}

export async function ask(question: string, mode: Mode, sessionId: string | null, previousQuestion: string | null): Promise<Answer> {
  return (await post("/ask", { question, mode, session_id: sessionId, previous_question: previousQuestion })).json();
}

export async function sendFeedback(answerId: string, helpful: boolean): Promise<void> {
  await post(`/answers/${answerId}/feedback`, { helpful });
}
