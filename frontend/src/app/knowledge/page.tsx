"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Trash2, Upload, Link, Youtube, FileText, RefreshCw } from "lucide-react";
import { Sidebar } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

type SourceType = "pdf" | "url" | "youtube";

export default function KnowledgePage() {
  const [docs, setDocs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [sourceType, setSourceType] = useState<SourceType>("url");
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [tags, setTags] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem("nous_token");
    if (!token) router.push("/login");
    else loadDocs();
  }, [router]);

  const loadDocs = async () => {
    try {
      const data = await api.listKnowledge();
      setDocs(data);
    } catch {
      router.push("/login");
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("source_type", sourceType);
      fd.append("title", title);
      fd.append("tags", tags);
      if (url) fd.append("url", url);
      if (file) fd.append("file", file);
      await api.uploadKnowledge(fd);
      setTitle(""); setUrl(""); setTags(""); setFile(null);
      await loadDocs();
    } catch (err) {
      alert("Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this document?")) return;
    try {
      await api.deleteKnowledge(id);
      setDocs((prev) => prev.filter((d) => d.id !== id));
    } catch { alert("Delete failed"); }
  };

  const statusColor: Record<string, string> = {
    ready: "text-green-600",
    processing: "text-yellow-600",
    pending: "text-gray-500",
    failed: "text-red-500",
  };

  const SourceIcon = { pdf: FileText, url: Link, youtube: Youtube }[sourceType];

  return (
    <div className="flex h-screen bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-border px-6 py-3">
          <h1 className="font-semibold">Knowledge Base</h1>
        </header>
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Upload Form */}
          <div className="border border-border rounded-lg p-4 space-y-4">
            <h2 className="font-medium">Add Source</h2>
            <div className="flex gap-2">
              {(["url", "pdf", "youtube"] as SourceType[]).map((t) => (
                <button
                  key={t}
                  onClick={() => setSourceType(t)}
                  className={`px-3 py-1.5 text-sm rounded-md ${sourceType === t ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:text-foreground"}`}
                >
                  {t.toUpperCase()}
                </button>
              ))}
            </div>
            <form onSubmit={handleUpload} className="space-y-3">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Title"
                required
                className="w-full px-3 py-2 border border-input rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              />
              {sourceType === "pdf" ? (
                <input type="file" accept=".pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} className="text-sm" />
              ) : (
                <input
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder={sourceType === "youtube" ? "YouTube URL" : "https://..."}
                  className="w-full px-3 py-2 border border-input rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                />
              )}
              <input
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="Tags (comma-separated)"
                className="w-full px-3 py-2 border border-input rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              />
              <button
                type="submit"
                disabled={uploading}
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm disabled:opacity-50"
              >
                <Upload size={14} /> {uploading ? "Uploading..." : "Add to Knowledge Base"}
              </button>
            </form>
          </div>

          {/* Document List */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="font-medium">Documents ({docs.length})</h2>
              <button onClick={loadDocs} className="text-muted-foreground hover:text-foreground">
                <RefreshCw size={14} />
              </button>
            </div>
            {loading ? (
              <p className="text-muted-foreground text-sm">Loading...</p>
            ) : docs.length === 0 ? (
              <p className="text-muted-foreground text-sm">No documents yet. Add your first source above.</p>
            ) : (
              docs.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between p-3 border border-border rounded-lg">
                  <div>
                    <p className="font-medium text-sm">{doc.title}</p>
                    <p className="text-xs text-muted-foreground">
                      {doc.source_type.toUpperCase()} • <span className={statusColor[doc.status]}>{doc.status}</span>
                      {doc.chunk_count && ` • ${doc.chunk_count} chunks`}
                    </p>
                  </div>
                  <button onClick={() => handleDelete(doc.id)} className="text-muted-foreground hover:text-destructive p-1">
                    <Trash2 size={14} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
