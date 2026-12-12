import { req } from "./library";

// The local tools the studio runs on (backend/integrations.py). The two apps open in their own tab.
export const GARDEN_URL = process.env.NEXT_PUBLIC_GARDEN_URL || "http://127.0.0.1:4333";
export const STUDIO_URL = process.env.NEXT_PUBLIC_STUDIO_URL || "http://127.0.0.1:4340";

export type OllamaModel = { name: string; size: number; modified: string | null; loaded: boolean; params: string | null; quant: string | null };
export type OllamaConfig = { ollama_url: string; ollama_num_ctx: string; ollama_temperature: string; ollama_think: string; ollama_keep_alive: string };
type Base = { label: string; url: string; up: boolean; detail: string; fix: string };
export type Integration =
  | (Base & { id: "ollama"; config: OllamaConfig; models: OllamaModel[] })
  | (Base & { id: "comfyui"; can_start: boolean; checkpoints: string[]; loras: string[] })
  | (Base & { id: "garden" | "studio" });
export type Pull = { model: string; status: string; completed: number; total: number; error: string | null };

export const listIntegrations = () => req<Integration[]>("/api/integrations");
export const saveOllamaConfig = (c: Partial<OllamaConfig>) => req<OllamaConfig>("/api/integrations/ollama/config", { method: "PUT", body: JSON.stringify(c) });
export const pullModel = (model: string) => req<Pull>("/api/integrations/ollama/pull", { method: "POST", body: JSON.stringify({ model }) });
export const listPulls = () => req<Pull[]>("/api/integrations/ollama/pull");
export const deleteModel = (name: string) => req<{ deleted: string }>(`/api/integrations/ollama/models/${name}`, { method: "DELETE" });
export const startComfy = () => req<{ started: boolean }>("/api/integrations/comfyui/start", { method: "POST" });
export const setOllamaForAi = (model: string) => req<unknown>("/api/settings", { method: "POST", body: JSON.stringify({ llm_provider: "ollama", llm_model: model }) });
export const getAiSettings = () => req<{ llm_provider: string; llm_model: string }>("/api/settings");
export const gb = (b: number) => `${(b / 1e9).toFixed(1)} GB`;
