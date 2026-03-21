"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Save } from "lucide-react";
import { Sidebar } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const [form, setForm] = useState({
    display_name: "",
    about_me: "",
    health_context: "",
    goals: "",
    knowledge_mode: "augmented",
    personal_memory_enabled: true,
  });
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem("nous_token");
    if (!token) { router.push("/login"); return; }
    api.getSettings().then((s: any) => {
      setForm({
        display_name: s.display_name || "",
        about_me: s.about_me || "",
        health_context: s.health_context || "",
        goals: s.goals || "",
        knowledge_mode: s.knowledge_mode || "augmented",
        personal_memory_enabled: s.personal_memory_enabled ?? true,
      });
    }).catch(() => router.push("/login")).finally(() => setLoading(false));
  }, [router]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateSettings(form);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch { alert("Save failed"); }
  };

  const Field = ({ label, name, multiline = false }: { label: string; name: keyof typeof form; multiline?: boolean }) => (
    <div className="space-y-1">
      <label className="text-sm font-medium">{label}</label>
      {multiline ? (
        <textarea
          value={form[name] as string}
          onChange={(e) => setForm((f) => ({ ...f, [name]: e.target.value }))}
          rows={4}
          className="w-full px-3 py-2 border border-input rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring resize-none"
        />
      ) : (
        <input
          value={form[name] as string}
          onChange={(e) => setForm((f) => ({ ...f, [name]: e.target.value }))}
          className="w-full px-3 py-2 border border-input rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
        />
      )}
    </div>
  );

  return (
    <div className="flex h-screen bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-border px-6 py-3">
          <h1 className="font-semibold">Settings</h1>
        </header>
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? <p className="text-muted-foreground text-sm">Loading...</p> : (
            <form onSubmit={handleSave} className="max-w-lg space-y-6">
              <div className="space-y-4">
                <h2 className="font-medium">About You</h2>
                <Field label="Name" name="display_name" />
                <Field label="About me" name="about_me" multiline />
                <Field label="Health context" name="health_context" multiline />
                <Field label="Goals" name="goals" multiline />
              </div>

              <div className="space-y-3">
                <h2 className="font-medium">Knowledge Mode</h2>
                {(["strict", "augmented", "open"] as const).map((mode) => (
                  <label key={mode} className="flex items-start gap-3 cursor-pointer">
                    <input
                      type="radio"
                      name="knowledge_mode"
                      value={mode}
                      checked={form.knowledge_mode === mode}
                      onChange={() => setForm((f) => ({ ...f, knowledge_mode: mode }))}
                      className="mt-0.5"
                    />
                    <div>
                      <p className="text-sm font-medium capitalize">{mode}</p>
                      <p className="text-xs text-muted-foreground">
                        {mode === "strict" && "Answer only from your knowledge base. Say so if nothing matches."}
                        {mode === "augmented" && "Prefer your KB, supplement with general knowledge (flagged)."}
                        {mode === "open" && "Use KB as context, answer freely."}
                      </p>
                    </div>
                  </label>
                ))}
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium">Personal Memory</p>
                  <p className="text-xs text-muted-foreground">Let Nous learn from your conversations</p>
                </div>
                <button
                  type="button"
                  onClick={() => setForm((f) => ({ ...f, personal_memory_enabled: !f.personal_memory_enabled }))}
                  className={`w-10 h-5 rounded-full transition-colors ${form.personal_memory_enabled ? "bg-primary" : "bg-muted"}`}
                >
                  <span className={`block w-4 h-4 rounded-full bg-white shadow transform transition-transform mx-0.5 ${form.personal_memory_enabled ? "translate-x-5" : "translate-x-0"}`} />
                </button>
              </div>

              <button
                type="submit"
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm"
              >
                <Save size={14} /> {saved ? "Saved!" : "Save changes"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
