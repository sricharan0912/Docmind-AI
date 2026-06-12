// ── Document types ────────────────────────────────────────────────────────────

export type DocumentStatus = "processing" | "ready" | "error";

export interface Document {
  document_id: string;
  document_name: string;
  file_type: string;
  status: DocumentStatus;
  chunk_count: number;
  file_size_bytes: number;
  created_at: string;
  ingested_at?: string;
  error_message?: string;
}

export interface UploadResponse {
  document_id: string;
  document_name: string;
  status: string;
  task_id: string;
  created_at: string;
}

// ── Chat / Session types ──────────────────────────────────────────────────────

export interface Citation {
  chunk_id: string;
  document_id: string;
  document_name: string;
  page_number?: number;
  excerpt: string;
  score: number;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  timestamp: string;
}

export type QueryScope = "all" | "single";

// ── SSE event payloads ────────────────────────────────────────────────────────

export interface TokenEvent {
  token: string;
  index: number;
}

export interface CitationEvent {
  citations: Citation[];
}

export interface ChatMetadata {
  session_id: string;
  route_taken: string;
  used_web_search: boolean;
  cache_hit: boolean;
  token_usage: { prompt: number; completion: number };
  latency_ms: number;
  langsmith_run_url?: string;
}

// ── UI state ──────────────────────────────────────────────────────────────────

export interface StreamingState {
  isStreaming: boolean;
  tokens: string[];
  citations: Citation[];
  metadata?: ChatMetadata;
  error?: string;
}
