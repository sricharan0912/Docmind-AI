/**
 * SSE stream parser for the /api/chat endpoint.
 *
 * Uses the eventsource-parser library to handle the text/event-stream protocol,
 * then dispatches typed callbacks for each event type.
 */

import { createParser } from "eventsource-parser";
import type { Citation, ChatMetadata, TokenEvent } from "@/types";

export interface SSECallbacks {
  onToken: (token: string, index: number) => void;
  onCitations: (citations: Citation[]) => void;
  onMetadata: (metadata: ChatMetadata) => void;
  onDone: () => void;
  onError: (error: string) => void;
}

export async function streamChat(
  params: {
    sessionId: string;
    query: string;
    scope: "all" | "single";
    documentId?: string;
  },
  callbacks: SSECallbacks,
  signal?: AbortSignal
): Promise<void> {
  const searchParams = new URLSearchParams({
    session_id: params.sessionId,
    query: params.query,
    scope: params.scope,
  });
  if (params.scope === "single" && params.documentId) {
    searchParams.set("document_id", params.documentId);
  }

  const response = await fetch(`/api/chat?${searchParams.toString()}`, { signal });

  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }));
    callbacks.onError(body.detail ?? `HTTP ${response.status}`);
    return;
  }

  const reader = response.body?.getReader();
  if (!reader) {
    callbacks.onError("No response body");
    return;
  }

  const decoder = new TextDecoder();
  const parser = createParser((event) => {
    if (event.type !== "event") return;
    const data = event.data;
    try {
      switch (event.event) {
        case "token": {
          const parsed: TokenEvent = JSON.parse(data);
          callbacks.onToken(parsed.token, parsed.index);
          break;
        }
        case "citation": {
          const parsed: { citations: Citation[] } = JSON.parse(data);
          callbacks.onCitations(parsed.citations);
          break;
        }
        case "metadata": {
          const parsed: ChatMetadata = JSON.parse(data);
          callbacks.onMetadata(parsed);
          break;
        }
        case "error": {
          const parsed: { detail: string; error?: string } = JSON.parse(data);
          const msg = parsed.error ? `${parsed.detail}: ${parsed.error}` : parsed.detail;
          callbacks.onError(msg);
          break;
        }
        case "done": {
          callbacks.onDone();
          break;
        }
      }
    } catch {
      // Malformed JSON in SSE data — ignore silently
    }
  });

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      parser.feed(decoder.decode(value, { stream: true }));
    }
  } finally {
    reader.releaseLock();
  }
}
