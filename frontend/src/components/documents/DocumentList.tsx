"use client";

import { FileText, Trash2, Loader2, CheckCircle2, XCircle, MessageSquare } from "lucide-react";
import { cn, formatBytes, formatDate } from "@/lib/utils";
import { useDocuments } from "@/hooks/useDocuments";
import { useAppStore } from "@/lib/store";
import type { Document } from "@/types";

export function DocumentList() {
  const { documents, isLoading, remove, isRemoving } = useDocuments();
  const { setScope, activeDocumentId } = useAppStore();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12 text-gray-400">
        <Loader2 className="w-5 h-5 animate-spin mr-2" />
        <span className="text-sm">Loading documents…</span>
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="text-center py-12 text-gray-400">
        <FileText className="w-8 h-8 mx-auto mb-2 opacity-30" />
        <p className="text-sm">No documents yet. Upload one above.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {documents.map((doc) => (
        <DocumentCard
          key={doc.document_id}
          doc={doc}
          isActive={activeDocumentId === doc.document_id}
          onActivate={() => setScope("single", doc.document_id)}
          onDelete={() => remove(doc.document_id)}
          isRemoving={isRemoving}
        />
      ))}
    </div>
  );
}

interface DocumentCardProps {
  doc: Document;
  isActive: boolean;
  onActivate: () => void;
  onDelete: () => void;
  isRemoving: boolean;
}

function DocumentCard({ doc, isActive, onActivate, onDelete, isRemoving }: DocumentCardProps) {
  return (
    <div
      className={cn(
        "flex items-center gap-3 px-3 py-2.5 rounded-xl border transition-all group",
        isActive
          ? "border-brand-300 bg-brand-50"
          : "border-gray-200 bg-white hover:border-gray-300"
      )}
    >
      {/* Status icon */}
      <StatusIcon status={doc.status} />

      {/* Info */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-800 truncate">{doc.document_name}</p>
        <p className="text-xs text-gray-400 mt-0.5">
          {doc.file_type.toUpperCase()} · {formatBytes(doc.file_size_bytes)}
          {doc.status === "ready" && ` · ${doc.chunk_count} chunks`}
          {doc.ingested_at && ` · ${formatDate(doc.ingested_at)}`}
          {doc.status === "processing" && " · Processing…"}
          {doc.status === "error" && (
            <span className="text-red-400"> · {doc.error_message}</span>
          )}
        </p>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        {doc.status === "ready" && (
          <button
            onClick={onActivate}
            title="Chat with this document"
            className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-brand-100 text-gray-400 hover:text-brand-600 transition-colors"
          >
            <MessageSquare className="w-3.5 h-3.5" />
          </button>
        )}
        <button
          onClick={onDelete}
          disabled={isRemoving}
          title="Delete document"
          className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-50 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-40"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}

function StatusIcon({ status }: { status: Document["status"] }) {
  if (status === "processing")
    return <Loader2 className="w-4 h-4 text-brand-500 animate-spin flex-shrink-0" />;
  if (status === "ready")
    return <CheckCircle2 className="w-4 h-4 text-green-500 flex-shrink-0" />;
  return <XCircle className="w-4 h-4 text-red-400 flex-shrink-0" />;
}
