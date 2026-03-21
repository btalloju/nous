export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt?: Date;
}

export interface Conversation {
  id: string;
  title: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  sourceType: "pdf" | "url" | "youtube";
  sourceRef: string | null;
  status: "pending" | "processing" | "ready" | "failed";
  chunkCount: number | null;
  tags: string[] | null;
  createdAt: string;
}

export interface Memory {
  id: string;
  content: string;
  category: string | null;
  createdAt: string | null;
}

export interface UserSettings {
  id: number;
  displayName: string | null;
  aboutMe: string | null;
  healthContext: string | null;
  goals: string | null;
  knowledgeMode: "strict" | "augmented" | "open";
  personalMemoryEnabled: boolean;
}
