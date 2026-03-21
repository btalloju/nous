"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Trash2 } from "lucide-react";
import { Sidebar } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

const CATEGORY_COLORS: Record<string, string> = {
  preference: "bg-blue-100 text-blue-800",
  reaction: "bg-orange-100 text-orange-800",
  decision: "bg-purple-100 text-purple-800",
  progress: "bg-green-100 text-green-800",
  context: "bg-gray-100 text-gray-800",
};

export default function MemoryPage() {
  const [memories, setMemories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem("nous_token");
    if (!token) { router.push("/login"); return; }
    api.listMemories().then(setMemories).catch(() => router.push("/login")).finally(() => setLoading(false));
  }, [router]);

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this memory?")) return;
    try {
      await api.deleteMemory(id);
      setMemories((prev) => prev.filter((m) => m.id !== id));
    } catch { alert("Delete failed"); }
  };

  return (
    <div className="flex h-screen bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-border px-6 py-3">
          <h1 className="font-semibold">Personal Memory</h1>
        </header>
        <div className="flex-1 overflow-y-auto p-6 space-y-3">
          <p className="text-sm text-muted-foreground">What Nous has learned about you from your conversations.</p>
          {loading ? (
            <p className="text-muted-foreground text-sm">Loading...</p>
          ) : memories.length === 0 ? (
            <p className="text-muted-foreground text-sm">No memories yet. Have a few conversations and Nous will start learning about you.</p>
          ) : (
            memories.map((mem) => (
              <div key={mem.id} className="flex items-start justify-between p-3 border border-border rounded-lg">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${CATEGORY_COLORS[mem.category || "context"] || CATEGORY_COLORS.context}`}>
                      {mem.category || "context"}
                    </span>
                    {mem.created_at && <span className="text-xs text-muted-foreground">{mem.created_at}</span>}
                  </div>
                  <p className="text-sm">{mem.content}</p>
                </div>
                <button onClick={() => handleDelete(mem.id)} className="text-muted-foreground hover:text-destructive p-1 ml-3 flex-shrink-0">
                  <Trash2 size={14} />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
