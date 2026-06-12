"use client";

import { KeyboardEvent, useRef, useState } from "react";
import { Send, Square } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAppStore } from "@/lib/store";

interface ChatInputProps {
  onSend: (query: string) => void;
  onStop: () => void;
  isStreaming: boolean;
  disabled?: boolean;
}

export function ChatInput({ onSend, onStop, isStreaming, disabled }: ChatInputProps) {
  const [text, setText] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { scope, setScope, activeDocumentId, documents } = useAppStore();

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  const handleInput = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  };

  return (
    <div className="border-t border-gray-200 bg-white px-4 py-3">
      {/* Scope toggle */}
      <div className="flex items-center gap-2 mb-2">
        <span className="text-xs text-gray-500 font-medium">Search:</span>
        <button
          onClick={() => setScope("all")}
          className={cn(
            "text-xs px-2 py-0.5 rounded-full transition-colors",
            scope === "all"
              ? "bg-brand-500 text-white"
              : "bg-gray-100 text-gray-600 hover:bg-gray-200"
          )}
        >
          All documents
        </button>
        <button
          onClick={() => setScope("single", activeDocumentId ?? undefined)}
          disabled={!activeDocumentId}
          className={cn(
            "text-xs px-2 py-0.5 rounded-full transition-colors",
            scope === "single"
              ? "bg-brand-500 text-white"
              : "bg-gray-100 text-gray-600 hover:bg-gray-200",
            !activeDocumentId && "opacity-40 cursor-not-allowed"
          )}
        >
          Active document
        </button>
      </div>

      {/* Input row */}
      <div className="flex items-end gap-2 bg-gray-50 border border-gray-200 rounded-xl px-3 py-2 focus-within:ring-2 focus-within:ring-brand-500 focus-within:border-brand-500 transition-all">
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          onInput={handleInput}
          placeholder="Ask anything about your documents…"
          rows={1}
          disabled={disabled}
          className="flex-1 resize-none bg-transparent text-sm text-gray-800 placeholder-gray-400 outline-none max-h-[200px] leading-relaxed"
        />
        <button
          onClick={isStreaming ? onStop : submit}
          disabled={!isStreaming && (!text.trim() || disabled)}
          className={cn(
            "flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center transition-colors",
            isStreaming
              ? "bg-red-500 hover:bg-red-600 text-white"
              : "bg-brand-500 hover:bg-brand-600 text-white disabled:opacity-40 disabled:cursor-not-allowed"
          )}
        >
          {isStreaming ? <Square className="w-3.5 h-3.5" /> : <Send className="w-3.5 h-3.5" />}
        </button>
      </div>
      <p className="text-[11px] text-gray-400 mt-1.5 text-center">
        Press Enter to send · Shift+Enter for new line
      </p>
    </div>
  );
}
