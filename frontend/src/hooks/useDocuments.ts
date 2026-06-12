"use client";

import { useCallback, useEffect, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  fetchDocuments,
  uploadDocument,
  deleteDocument,
  fetchDocument,
} from "@/lib/api-client";
import { useAppStore } from "@/lib/store";
import type { Document } from "@/types";

const DOCUMENTS_KEY = ["documents"] as const;

export function useDocuments() {
  const queryClient = useQueryClient();
  const { upsertDocument, removeDocument, setDocuments, showToast } = useAppStore();
  const prevStatusRef = useRef<Record<string, string>>({});

  const query = useQuery({
    queryKey: DOCUMENTS_KEY,
    queryFn: async () => {
      const res = await fetchDocuments();
      setDocuments(res.documents);
      return res.documents;
    },
    refetchInterval: (q) => {
      const hasProcessing = q.state.data?.some((d) => d.status === "processing");
      return hasProcessing ? 3000 : false;
    },
    staleTime: 10_000,
  });

  // Detect processing → ready transitions and show toast
  useEffect(() => {
    const docs = query.data;
    if (!docs) return;
    docs.forEach((doc) => {
      const prev = prevStatusRef.current[doc.document_id];
      if (prev === "processing" && doc.status === "ready") {
        showToast(`"${doc.document_name}" is ready`);
      }
    });
    prevStatusRef.current = Object.fromEntries(
      docs.map((d) => [d.document_id, d.status])
    );
  }, [query.data, showToast]);

  const uploadMutation = useMutation({
    mutationFn: ({ file, name }: { file: File; name?: string }) =>
      uploadDocument(file, name),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTS_KEY });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (documentId: string) => deleteDocument(documentId),
    onMutate: (documentId) => {
      removeDocument(documentId);
      queryClient.setQueryData<Document[]>(DOCUMENTS_KEY, (old) =>
        old?.filter((d) => d.document_id !== documentId) ?? []
      );
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTS_KEY });
    },
  });

  return {
    documents: query.data ?? [],
    isLoading: query.isLoading,
    error: query.error,
    upload: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    remove: deleteMutation.mutate,
    isRemoving: deleteMutation.isPending,
    refetch: query.refetch,
  };
}
