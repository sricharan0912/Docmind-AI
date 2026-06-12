"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CitationList } from "@/components/chat/CitationCard";
import type { Citation } from "@/types";

interface StreamingMessageProps {
  text: string;
  citations: Citation[];
}

export function StreamingMessage({ text, citations }: StreamingMessageProps) {
  return (
    <div className="flex gap-3">
      <div className="flex-shrink-0 w-7 h-7 rounded-full bg-gray-800 text-white flex items-center justify-center text-xs font-bold">
        AI
      </div>
      <div className="flex-1 min-w-0 max-w-[85%]">
        <div className="rounded-2xl rounded-tl-sm px-4 py-2.5 bg-white border border-gray-200 shadow-sm">
          {text === "" ? (
            <div className="flex items-center gap-1 h-5 py-0.5" aria-label="Thinking…">
              <span className="w-2 h-2 rounded-full bg-gray-400 animate-bounce [animation-delay:-0.3s]" />
              <span className="w-2 h-2 rounded-full bg-gray-400 animate-bounce [animation-delay:-0.15s]" />
              <span className="w-2 h-2 rounded-full bg-gray-400 animate-bounce" />
            </div>
          ) : (
            <>
              <div className="prose prose-sm max-w-none prose-gray text-sm leading-relaxed">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
              </div>
              <span
                className="inline-block w-[2px] h-[14px] bg-brand-500 animate-pulse ml-0.5 align-middle"
                aria-hidden
              />
            </>
          )}
        </div>
        {citations.length > 0 && (
          <div className="mt-2">
            <CitationList citations={citations} />
          </div>
        )}
      </div>
    </div>
  );
}
