"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, X, Loader2, CheckCircle2 } from "lucide-react";
import { cn, formatBytes } from "@/lib/utils";
import { useDocuments } from "@/hooks/useDocuments";

const ACCEPTED_TYPES: Record<string, string[]> = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "text/plain": [".txt"],
  "text/markdown": [".md"],
  "text/html": [".html"],
};

interface PendingFile {
  file: File;
  status: "pending" | "uploading" | "done" | "error";
  errorMsg?: string;
}

export function DocumentUpload() {
  const { upload } = useDocuments();
  const [pending, setPending] = useState<PendingFile[]>([]);

  const processFiles = useCallback(
    async (files: File[]) => {
      const newPending: PendingFile[] = files.map((f) => ({ file: f, status: "pending" }));
      setPending((prev) => [...prev, ...newPending]);

      for (let i = 0; i < newPending.length; i++) {
        const idx = pending.length + i;
        setPending((prev) => {
          const next = [...prev];
          next[idx] = { ...next[idx], status: "uploading" };
          return next;
        });
        try {
          await upload({ file: newPending[i].file });
          setPending((prev) => {
            const next = [...prev];
            next[idx] = { ...next[idx], status: "done" };
            return next;
          });
        } catch (err) {
          setPending((prev) => {
            const next = [...prev];
            next[idx] = {
              ...next[idx],
              status: "error",
              errorMsg: (err as Error).message,
            };
            return next;
          });
        }
      }
    },
    [upload, pending.length]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop: processFiles,
    accept: ACCEPTED_TYPES,
    maxSize: 50 * 1024 * 1024,
  });

  const clearDone = () =>
    setPending((prev) => prev.filter((f) => f.status !== "done"));

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-xl px-6 py-8 text-center cursor-pointer transition-colors",
          isDragActive
            ? "border-brand-400 bg-brand-50"
            : "border-gray-200 hover:border-brand-300 hover:bg-gray-50"
        )}
      >
        <input {...getInputProps()} />
        <Upload className="w-8 h-8 text-gray-300 mx-auto mb-3" />
        {isDragActive ? (
          <p className="text-brand-600 text-sm font-medium">Drop files here…</p>
        ) : (
          <>
            <p className="text-sm font-medium text-gray-700">
              Drag & drop files, or click to browse
            </p>
            <p className="text-xs text-gray-400 mt-1">
              PDF, DOCX, TXT, MD, HTML · max 50 MB each
            </p>
          </>
        )}
      </div>

      {/* Upload queue */}
      {pending.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-gray-500">Upload queue</span>
            <button onClick={clearDone} className="text-xs text-gray-400 hover:text-gray-600">
              Clear done
            </button>
          </div>
          {pending.map((item, i) => (
            <div
              key={i}
              className="flex items-center gap-2 text-sm bg-gray-50 rounded-lg px-3 py-2 border border-gray-100"
            >
              <FileText className="w-4 h-4 text-gray-400 flex-shrink-0" />
              <span className="flex-1 truncate text-gray-700 text-xs">{item.file.name}</span>
              <span className="text-xs text-gray-400">{formatBytes(item.file.size)}</span>
              {item.status === "uploading" && (
                <Loader2 className="w-4 h-4 text-brand-500 animate-spin" />
              )}
              {item.status === "done" && (
                <CheckCircle2 className="w-4 h-4 text-green-500" />
              )}
              {item.status === "error" && (
                <span className="text-xs text-red-500">{item.errorMsg}</span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
