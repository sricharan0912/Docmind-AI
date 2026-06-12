"use client";

import { useCallback, useRef, useState } from "react";
import { streamChat } from "@/lib/sse-client";
import { useAppStore } from "@/lib/store";
import { generateSessionId } from "@/lib/utils";
import type { Citation, ChatMessage, ChatMetadata } from "@/types";

export interface UseChatReturn {
  messages: ChatMessage[];
  isStreaming: boolean;
  streamingText: string;
  streamingCitations: Citation[];
  lastMetadata: ChatMetadata | null;
  error: string | null;
  sendMessage: (query: string) => Promise<void>;
  stopStreaming: () => void;
  clearChat: () => void;
}

export function useChat(): UseChatReturn {
  const { sessionId, setSessionId, addMessage, clearMessages, scope, activeDocumentId } =
    useAppStore();
  const messages = useAppStore((s) => s.messages);

  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [streamingCitations, setStreamingCitations] = useState<Citation[]>([]);
  const [lastMetadata, setLastMetadata] = useState<ChatMetadata | null>(null);
  const [error, setError] = useState<string | null>(null);

  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (query: string) => {
      if (isStreaming) return;

      // Ensure we have a session ID
      const activeSessionId = sessionId || generateSessionId();
      if (!sessionId) setSessionId(activeSessionId);

      // Persist user message immediately
      const userMessage: ChatMessage = {
        role: "user",
        content: query,
        timestamp: new Date().toISOString(),
      };
      addMessage(userMessage);

      // Reset streaming state
      setIsStreaming(true);
      setStreamingText("");
      setStreamingCitations([]);
      setError(null);

      abortControllerRef.current = new AbortController();

      let finalText = "";
      let finalCitations: Citation[] = [];

      try {
        await streamChat(
          {
            sessionId: activeSessionId,
            query,
            scope,
            documentId: activeDocumentId ?? undefined,
          },
          {
            onToken: (token) => {
              finalText += token;
              setStreamingText((prev) => prev + token);
            },
            onCitations: (citations) => {
              finalCitations = citations;
              setStreamingCitations(citations);
            },
            onMetadata: (metadata) => {
              setLastMetadata(metadata);
            },
            onDone: () => {
              // Commit the full assistant message to the store
              const assistantMessage: ChatMessage = {
                role: "assistant",
                content: finalText,
                citations: finalCitations,
                timestamp: new Date().toISOString(),
              };
              addMessage(assistantMessage);
              setStreamingText("");
              setIsStreaming(false);
            },
            onError: (errMsg) => {
              setError(errMsg);
              setIsStreaming(false);
            },
          },
          abortControllerRef.current.signal
        );
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setError((err as Error).message);
        }
        setIsStreaming(false);
      }
    },
    [isStreaming, sessionId, setSessionId, addMessage, scope, activeDocumentId]
  );

  const stopStreaming = useCallback(() => {
    abortControllerRef.current?.abort();
    setIsStreaming(false);
  }, []);

  const clearChat = useCallback(() => {
    stopStreaming();
    clearMessages();
    setStreamingText("");
    setStreamingCitations([]);
    setLastMetadata(null);
    setError(null);
    setSessionId(generateSessionId());
  }, [stopStreaming, clearMessages, setSessionId]);

  return {
    messages,
    isStreaming,
    streamingText,
    streamingCitations,
    lastMetadata,
    error,
    sendMessage,
    stopStreaming,
    clearChat,
  };
}
