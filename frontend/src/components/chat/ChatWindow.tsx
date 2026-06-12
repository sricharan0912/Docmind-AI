"use client";

import { useEffect, useRef } from "react";
import { MessageBubble } from "@/components/chat/MessageBubble";
import { StreamingMessage } from "@/components/chat/StreamingMessage";
import { ChatInput } from "@/components/chat/ChatInput";
import { useChat } from "@/hooks/useChat";
import { Bot, Sparkles } from "lucide-react";
import type { Citation } from "@/types";

export function ChatWindow() {
  const {
    messages,
    isStreaming,
    streamingText,
    streamingCitations,
    lastMetadata,
    error,
    sendMessage,
    stopStreaming,
    clearChat,
  } = useChat();

  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll on new content
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streamingText]);

  return (
    <div className="flex flex-col h-full">
      {/* Message list */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 && !isStreaming && (
          <EmptyState onPrompt={sendMessage} />
        )}

        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}

        {isStreaming && (
          <StreamingMessage
            text={streamingText}
            citations={streamingCitations}
          />
        )}

        {error && (
          <div className="text-center text-sm text-red-500 bg-red-50 border border-red-200 rounded-lg px-4 py-2">
            {error}
          </div>
        )}

        {lastMetadata && !isStreaming && (
          <MetadataBar metadata={lastMetadata} />
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <ChatInput
        onSend={sendMessage}
        onStop={stopStreaming}
        isStreaming={isStreaming}
      />
    </div>
  );
}

const EXAMPLE_PROMPTS = [
  "What are the key findings in this report?",
  "Summarize the methodology section",
  "What does the contract say about termination?",
];

function EmptyState({ onPrompt }: { onPrompt: (query: string) => void }) {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[300px] text-center gap-3 py-16">
      <div className="w-14 h-14 rounded-2xl bg-brand-50 flex items-center justify-center">
        <Sparkles className="w-7 h-7 text-brand-500" />
      </div>
      <h2 className="text-lg font-semibold text-gray-800">Ask DocMind anything</h2>
      <p className="text-sm text-gray-500 max-w-xs">
        Upload documents from the library, then ask questions. DocMind will search, retrieve, and
        cite relevant sections automatically.
      </p>
      <div className="grid grid-cols-1 gap-2 text-xs mt-2">
        {EXAMPLE_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            onClick={() => onPrompt(prompt)}
            className="bg-gray-50 hover:bg-brand-50 hover:border-brand-200 hover:text-brand-700 text-gray-400 rounded-lg px-3 py-1.5 border border-gray-100 transition-colors text-left cursor-pointer"
          >
            &ldquo;{prompt}&rdquo;
          </button>
        ))}
      </div>
    </div>
  );
}

function MetadataBar({ metadata }: { metadata: NonNullable<ReturnType<typeof useChat>["lastMetadata"]> }) {
  return (
    <div className="flex items-center gap-3 text-[11px] text-gray-400 justify-center flex-wrap">
      <span>Route: <span className="font-medium text-gray-500">{metadata.route_taken}</span></span>
      <span>·</span>
      <span>{metadata.latency_ms}ms</span>
      <span>·</span>
      <span>{(metadata.token_usage.prompt ?? 0) + (metadata.token_usage.completion ?? 0)} tokens</span>
      {metadata.cache_hit && <span className="text-green-500 font-medium">● cached</span>}
      {metadata.used_web_search && <span className="text-blue-500 font-medium">🌐 web search used</span>}
    </div>
  );
}
