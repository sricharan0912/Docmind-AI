import { Sidebar } from "@/components/layout/Sidebar";
import { DocumentUpload } from "@/components/documents/DocumentUpload";
import { DocumentList } from "@/components/documents/DocumentList";

export default function DocumentsPage() {
  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <Sidebar />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-2xl mx-auto space-y-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">Document Library</h1>
            <p className="text-sm text-gray-500 mt-1">
              Upload documents to query with AI. Supports PDF, DOCX, TXT, Markdown, and HTML.
            </p>
          </div>
          <DocumentUpload />
          <div>
            <h2 className="text-sm font-semibold text-gray-700 mb-3">Your Documents</h2>
            <DocumentList />
          </div>
        </div>
      </main>
    </div>
  );
}
