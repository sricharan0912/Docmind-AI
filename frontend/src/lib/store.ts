/**
 * Global client state via Zustand.
 */

import { create } from "zustand";
import type { ChatMessage, Citation, Document, QueryScope } from "@/types";

interface ToastState {
  message: string;
  key: number;
}

interface AppStore {
  // Toast notifications
  toast: ToastState | null;
  showToast: (message: string) => void;
  clearToast: () => void;

  // Active session
  sessionId: string;
  setSessionId: (id: string) => void;
  messages: ChatMessage[];
  addMessage: (msg: ChatMessage) => void;
  clearMessages: () => void;

  // Query scope
  scope: QueryScope;
  activeDocumentId: string | null;
  setScope: (scope: QueryScope, documentId?: string) => void;

  // Documents
  documents: Document[];
  setDocuments: (docs: Document[]) => void;
  upsertDocument: (doc: Document) => void;
  removeDocument: (id: string) => void;
}

export const useAppStore = create<AppStore>()((set) => ({
  toast: null,
  showToast: (message) => set({ toast: { message, key: Date.now() } }),
  clearToast: () => set({ toast: null }),

  sessionId: "",
  setSessionId: (id) => set({ sessionId: id }),
  messages: [],
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  clearMessages: () => set({ messages: [] }),

  scope: "all",
  activeDocumentId: null,
  setScope: (scope, documentId) =>
    set({ scope, activeDocumentId: documentId ?? null }),

  documents: [],
  setDocuments: (docs) => set({ documents: docs }),
  upsertDocument: (doc) =>
    set((s) => ({
      documents: s.documents.some((d) => d.document_id === doc.document_id)
        ? s.documents.map((d) => (d.document_id === doc.document_id ? doc : d))
        : [doc, ...s.documents],
    })),
  removeDocument: (id) =>
    set((s) => ({ documents: s.documents.filter((d) => d.document_id !== id) })),
}));
