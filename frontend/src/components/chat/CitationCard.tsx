"use client";

import { useState } from "react";
import { FileText, ChevronDown, ChevronUp, ExternalLink } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Citation } from "@/types";

interface CitationCardProps {
  citation: Citation;
  index: number;
}

export function CitationCard({ citation, index }: CitationCardProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden text-sm bg-white hover:border-brand-300 transition-colors">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-gray-50 transition-colors"
      >
        <span className="flex-shrink-0 w-5 h-5 rounded-full bg-brand-100 text-brand-700 text-[10px] font-bold flex items-center justify-center">
          {index + 1}
        </span>
        <FileText className="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
        <span className="flex-1 font-medium text-gray-700 truncate">
          {citation.document_name}
        </span>
        {citation.page_number && (
          <span className="text-xs text-gray-400 flex-shrink-0">p.{citation.page_number}</span>
        )}
        <span className="text-xs text-gray-400 flex-shrink-0">
          {(citation.score * 100).toFixed(0)}%
        </span>
        {expanded ? (
          <ChevronUp className="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
        ) : (
          <ChevronDown className="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
        )}
      </button>

      {expanded && (
        <div className="px-3 pb-3 border-t border-gray-100 bg-gray-50">
          <p className="text-gray-600 text-xs leading-relaxed mt-2 italic">
            "{citation.excerpt}"
          </p>
        </div>
      )}
    </div>
  );
}

interface CitationListProps {
  citations: Citation[];
  className?: string;
}

export function CitationList({ citations, className }: CitationListProps) {
  if (!citations.length) return null;
  return (
    <div className={cn("space-y-1.5", className)}>
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">
        Sources ({citations.length})
      </p>
      {citations.map((c, i) => (
        <CitationCard key={c.chunk_id} citation={c} index={i} />
      ))}
    </div>
  );
}
