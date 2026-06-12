/**
 * Typed API client wrapping fetch for all DocMind backend calls.
 * The X-API-Key header is injected server-side via Next.js middleware.
 */

import type { ChatMessage, Citation, Document, UploadResponse } from "@/types";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`/api${path}`, options);

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }

  return res.json() as Promise<T>;
}

// ── Documents ─────────────────────────────────────────────────────────────────

export async function fetchDocuments(): Promise<{ documents: Document[]; total: number }> {
  return request("/documents");
}

export async function fetchDocument(documentId: string): Promise<Document> {
  return request(`/documents/${documentId}`);
}

export async function uploadDocument(
  file: File,
  documentName?: string
): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  if (documentName) form.append("document_name", documentName);
  return request("/documents/upload", { method: "POST", body: form });
}

export async function deleteDocument(documentId: string): Promise<void> {
  await request(`/documents/${documentId}`, { method: "DELETE" });
}

// ── Sessions ──────────────────────────────────────────────────────────────────

export async function fetchSessionHistory(
  sessionId: string
): Promise<{ session_id: string; messages: ChatMessage[]; total: number }> {
  return request(`/sessions/${sessionId}/history`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  await request(`/sessions/${sessionId}`, { method: "DELETE" });
}

// ── Health ────────────────────────────────────────────────────────────────────

export async function fetchHealth(): Promise<{ status: string; version: string }> {
  return request("/health");
}
