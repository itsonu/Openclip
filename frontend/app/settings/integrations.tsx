"use client";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Icon, type IconName } from "@/components/ds/icons";
import { Button, Card, Switch, focusRing } from "@/components/ds/primitives";
import { Dialog, Skeleton, useToast } from "@/components/ds/feedback";
import { GARDEN_URL, STUDIO_URL, deleteModel, gb, getAiSettings, listIntegrations, listPulls, pullModel, saveOllamaConfig, startComfy, setOllamaForAi, type Integration, type OllamaConfig, type OllamaModel, type Pull } from "@/lib/integrations";
import { cn } from "@/lib/utils";

const input = cn("h-10 w-full rounded-btn border border-line bg-card px-3 text-body placeholder:text-muted", focusRing);
const ICON: Record<Integration["id"], IconName> = { ollama: "automations", comfyui: "carousel", garden: "research", studio: "reel" };
type Ai = { llm_provider: string; llm_model: string };
type Of<K extends Integration["id"]> = Extract<Integration, { id: K }>;

function Head({ t, children }: { t: Integration; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <span className="flex h-9 w-9 flex-none items-center justify-center rounded-btn bg-panel2"><Icon name={ICON[t.id]} size={18} /></span>
      <div className="min-w-0 flex-1">
        <h3 className="flex items-center gap-2 text-body font-semibold">{t.label}
          <span className={cn("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-meta font-medium", t.up ? "bg-panel2 text-good" : "bg-panel2 text-warn")}><Icon name={t.up ? "check" : "warning"} size={12} />{t.up ? "Running" : "Not running"}</span>
        </h3>
        <p className="truncate text-meta text-muted">{t.detail} · {t.url}</p>
      </div>
      {children}
    </div>
  );
}
const Fix = ({ t }: { t: Integration }) => (t.fix ? <p className="rounded-btn bg-panel p-3 text-body text-muted"><span className="font-medium text-ink">To fix: </span>{t.fix}</p> : null);
const open = (href: string) => <a href={href} target="_blank" rel="noreferrer" className={cn("m-press inline-flex min-h-8 items-center rounded-btn border border-line2 bg-card px-3 text-meta font-medium text-ink hover:bg-panel2", focusRing)}>Open<span className="sr-only"> in a new tab</span></a>;

function OllamaCard({ t, ai, reload }: { t: Of<"ollama">; ai: Ai | null; reload: () => void }) {
  const toast = useToast();
  const [name, setName] = useState("");
  const [pulls, setPulls] = useState<Pull[]>([]);
  const [cfg, setCfg] = useState<OllamaConfig>(t.config);
  const [err, setErr] = useState("");
  const [del, setDel] = useState<OllamaModel | null>(null);
  const busy = pulls.some((p) => p.status !== "done" && p.status !== "error");
  useEffect(() => {
    if (!busy) return;
    const id = setInterval(() => listPulls().then((p) => { setPulls(p); if (!p.some((x) => x.status !== "done" && x.status !== "error")) reload(); }).catch(() => {}), 1500);
    return () => clearInterval(id);
  }, [busy, reload]);
  const fail = (e: unknown) => toast(e instanceof Error ? e.message : "Something went wrong");
  const download = async () => { try { const p = await pullModel(name.trim()); setPulls((x) => [...x.filter((y) => y.model !== p.model), p]); setName(""); } catch (e) { fail(e); } };
  const save = async () => { setErr(""); try { setCfg(await saveOllamaConfig(cfg)); toast("Ollama settings saved"); reload(); } catch (e) { setErr(e instanceof Error ? e.message : "Couldn't save"); } };
  const field = (k: keyof OllamaConfig, label: string, hint?: string) => (
    <label className="flex flex-col gap-1 text-meta text-muted">{label}<input className={input} value={cfg[k]} onChange={(e) => setCfg({ ...cfg, [k]: e.target.value })} aria-describedby={hint ? `oc-${k}` : undefined} />{hint && <span id={`oc-${k}`}>{hint}</span>}</label>
  );
  return (
    <Card as="section" className="flex flex-col gap-4 p-5">
      <Head t={t} />
      <Fix t={t} />
      {t.up && (
        <>
          {t.models.length > 0 && (
            <ul className="flex flex-col divide-y divide-line rounded-card border border-line">
              {t.models.map((m) => {
                const inUse = ai?.llm_provider === "ollama" && ai.llm_model === m.name;
                return (
                  <li key={m.name} className="flex flex-wrap items-center gap-3 px-3.5 py-2.5">
                    <div className="min-w-0 flex-1"><p className="truncate font-medium">{m.name}</p><p className="text-meta text-muted">{gb(m.size)}{m.params ? ` · ${m.params}` : ""}{m.quant ? ` · ${m.quant}` : ""}{m.loaded ? " · in memory now" : ""}</p></div>
                    {inUse ? <span className="rounded-full bg-accent-soft px-2.5 py-1 text-meta font-medium text-accent-text">Used for AI</span>
                      : <Button onClick={async () => { try { await setOllamaForAi(m.name); toast(`AI now uses ${m.name} on this Mac`); reload(); } catch (e) { fail(e); } }}>Use for AI</Button>}
                    <Button variant="link" onClick={() => setDel(m)}>Delete</Button>
                  </li>
                );
              })}
            </ul>
          )}
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex min-w-[220px] flex-1 flex-col gap-1 text-meta text-muted">Download a model<input className={input} value={name} onChange={(e) => setName(e.target.value)} placeholder="for example qwen3:8b" onKeyDown={(e) => { if (e.key === "Enter" && name.trim() && !busy) void download(); }} /></label>
            <Button variant="primary" disabled={!name.trim() || busy} onClick={download}>Download</Button>
          </div>
          {pulls.filter((p) => p.status !== "done").map((p) => (
            <p key={p.model} role={p.error ? "alert" : "status"} className={cn("text-body", p.error ? "text-crit" : "text-muted")}>
              {p.model}: {p.error ? p.error : `${p.status}${p.total ? ` ${Math.round((p.completed / p.total) * 100)}%` : ""}`}
            </p>
          ))}
          <div className="grid gap-3 sm:grid-cols-2">
            {field("ollama_url", "Address", "Must be this Mac.")}
            {field("ollama_num_ctx", "Context size (tokens)", "Longer text needs more; it also uses more memory.")}
            {field("ollama_temperature", "Temperature", "0 is steady, 1 and up is looser.")}
            {field("ollama_keep_alive", "Keep loaded for", "5m, 1h, or -1 for always.")}
          </div>
          <Switch checked={cfg.ollama_think === "true"} onChange={(v) => setCfg({ ...cfg, ollama_think: v ? "true" : "false" })} label="Let models think before answering (slower, for models that support it)" />
          {err && <p role="alert" className="text-body text-crit">{err}</p>}
          <div><Button onClick={save}>Save settings</Button></div>
        </>
      )}
      <Dialog open={!!del} onClose={() => setDel(null)} title={`Delete ${del?.name ?? "model"}?`}
        footer={<><Button onClick={() => setDel(null)}>Keep it</Button><Button variant="primary" onClick={async () => { const m = del; setDel(null); if (!m) return; try { await deleteModel(m.name); toast(`Deleted ${m.name}`); reload(); } catch (e) { fail(e); } }}>Delete</Button></>}>
        <p className="text-body text-muted">This frees {del ? gb(del.size) : ""} on disk. You can download it again later.</p>
      </Dialog>
    </Card>
  );
}

function ComfyCard({ t, reload }: { t: Of<"comfyui">; reload: () => void }) {
  const toast = useToast();
  const [starting, setStarting] = useState(false);
  const up = useRef(t.up);
  useEffect(() => { up.current = t.up; });
  useEffect(() => {
    if (!starting) return;
    let tries = 0;
    const id = setInterval(() => { tries += 1; reload(); if (up.current || tries >= 25) setStarting(false); }, 3000);
    return () => clearInterval(id);
  }, [starting, reload]);
  const start = async () => { try { await startComfy(); setStarting(true); toast("Starting ComfyUI. The first load takes about 30 seconds."); } catch (e) { toast(e instanceof Error ? e.message : "Couldn't start it"); } };
  const list = (title: string, xs: string[]) => (
    <div><p className="mb-1.5 text-meta text-muted">{title} ({xs.length})</p>{xs.length ? <ul className="flex flex-wrap gap-1.5">{xs.map((x) => <li key={x} className="rounded-full bg-panel2 px-2.5 py-1 text-meta">{x}</li>)}</ul> : <p className="text-body text-muted">None found.</p>}</div>
  );
  return (
    <Card as="section" className="flex flex-col gap-4 p-5">
      <Head t={t}>{!t.up && t.can_start && <Button variant="primary" disabled={starting} onClick={start}>{starting ? "Starting…" : "Start ComfyUI"}</Button>}</Head>
      {!starting && <Fix t={t} />}
      {t.up && <div className="grid gap-4 sm:grid-cols-2">{list("Checkpoints", t.checkpoints)}{list("LoRAs", t.loras)}</div>}
      <p className="text-meta text-muted">Workflow mappings (which ComfyUI workflow makes which kind of image) are not set up yet. They will be defined in Creative Studio and shown here.</p>
    </Card>
  );
}

function AppCard({ t, href }: { t: Integration; href: string }) {
  return (
    <Card as="section" className="flex flex-col gap-3 p-5">
      <Head t={t}>{open(href)}</Head>
      <Fix t={t} />
    </Card>
  );
}

export function Integrations() {
  const [list, setList] = useState<Integration[] | null>(null);
  const [ai, setAi] = useState<Ai | null>(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => {
    listIntegrations().then((l) => { setList(l); setErr(""); }).catch((e: Error) => setErr(e.message || "Can't reach the server"));
    getAiSettings().then(setAi).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [load]);
  if (err) return <p role="alert" className="text-body text-crit">Can&rsquo;t check your tools: {err}</p>;
  if (!list) return <div className="flex flex-col gap-3"><Skeleton className="h-40 w-full" /><Skeleton className="h-24 w-full" /></div>;
  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <p className="flex-1 text-body text-muted">The tools that run on this Mac. Each shows whether it is answering and what to do if it isn&rsquo;t.</p>
        <Button onClick={load}>Check again</Button>
      </div>
      {list.map((t) => t.id === "ollama" ? <OllamaCard key={t.id} t={t} ai={ai} reload={load} /> : t.id === "comfyui" ? <ComfyCard key={t.id} t={t} reload={load} /> : <AppCard key={t.id} t={t} href={t.id === "garden" ? GARDEN_URL : STUDIO_URL} />)}
    </div>
  );
}
