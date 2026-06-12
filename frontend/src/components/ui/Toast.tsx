"use client";

import { useEffect } from "react";
import { CheckCircle } from "lucide-react";
import { useAppStore } from "@/lib/store";

export function Toast() {
  const { toast, clearToast } = useAppStore();

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(clearToast, 4000);
    return () => clearTimeout(t);
  }, [toast?.key, clearToast]);

  if (!toast) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2.5 bg-gray-900 text-white px-4 py-3 rounded-xl shadow-xl text-sm max-w-xs">
      <CheckCircle className="w-4 h-4 text-green-400 flex-shrink-0" />
      <span>{toast.message}</span>
      <button
        onClick={clearToast}
        className="ml-auto text-gray-400 hover:text-white transition-colors text-base leading-none"
        aria-label="Dismiss"
      >
        ×
      </button>
    </div>
  );
}
