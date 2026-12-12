# Local-first studio: audit and proposal

Nothing in sections 2 to 5 is built yet. Section 1 (the preview bug) is fixed. Audited 2026-12-12 on this Mac.

## 1. Content preview (fixed, commit `0055a19` on `feat/local-first`)

Rows on `/content` had no click target. Only posts waiting for approval could be previewed, through the Review link. Now the post cell is a button and the whole row opens a read-only drawer: the video or every carousel slide, hook, title and caption per account, schedule, errors, rights. Checked in the browser on real data (a reel, a failed post and a 7-slide carousel).

Not covered: scripts, research and storyboards. Content Garden's database does not hold them. They live in Creative Studio projects and the Digital Garden, so the preview should deep-link to them (section 4, step A).

## 2. What already exists (reuse, do not rebuild)

| Need | What is already here | State |
|---|---|---|
| Local LLM | Ollama at `:11434`, 7 models: `qwen3:8b`, `qwen3.8:27b` (17.7 GB), `qwen-coder-tools`, `qwen2.5-coder:14b`, `qwen3-vl:8b`, `embeddinggemma-2` | Running |
| LLM code | `backend/llm.py` has `_call_ollama` and `settings.py` lists `ollama`. Hard-coded to `localhost:11434`, `/api/generate`, clip suggestion only | Reusable core, needs a chat and tools path |
| Production pipeline | Creative Studio (`~/CreativeStudio`, MCP `cs-mcp`, web app on `:4340` per its README, not running at audit time). It already resolves these offline: narration (Chatterbox), captions and verify (whisper.cpp), render (Remotion, HyperFrames), 3D (Blender), audio mix (ffmpeg), music (procedural bed), edit (Drift), QA (studio-qa, Earshot) | Working, nothing external needed |
| Image generation | ComfyUI at `~/personal/local-anime-engine/comfyui`, started by `~/personal/anime-factory/scripts/start-engine.sh`. Checkpoints: Animagine XL 4, NoobAI XL 1.1, Illustrious XL 2.0, plus LoRAs (20 GB) | **Installed but not running**; Creative Studio lists `visual-generation` as unavailable |
| Knowledge and research | Digital Garden at `:4333` (own MCP): 538 sources, 9 research notes, clean validation | Running |
| Video skill | `~/.claude/skills/original-video-creator` and `creative-studio` are symlinks into `~/personal/sonu-claude-skills` (branch `feat/original-video-creator`). 8 steps, 12 reference files, 6 Python checks (hook/loop, palette, frames, phase, learn, one-word captions), evals | Present, **but see section 3 gap 1** |
| Approval and publish | Content Garden, unchanged. The skill's hard rule 1 (never approve or publish) stays | Working |

## 3. Real gaps

1. **Nothing can run the skill without Claude.** The skill is instructions that Claude reads and follows, calling Content Garden and Creative Studio tools. Its Python checks are offline already, but the decisions (angle, concept, script, scene plan, judging) are an LLM following 172 lines plus references. "Install the skill" is therefore the easy half. The hard half is an **agent runner**: a loop that gives an Ollama model the skill text, the Content Garden API and the Creative Studio tools, and checkpoints each step. This is the largest piece of work.
2. **No Settings for any integration.** Ollama, ComfyUI, Garden, Creative Studio and MCP status exist nowhere in the app.
3. **ComfyUI is not wired.** Creative Studio knows it as an optional provider, but there are no workflow mappings (prompt, seed, checkpoint, LoRA, size to node inputs) and the engine is off. Content Garden never talks to it.
4. **No local text-to-video.** Creative Studio reports `ai-video: blocked` (no model; AnimateAnything runs out of memory on this Mac). Motion therefore means Remotion, Blender, HyperFrames and animated stills. I will not claim otherwise.
5. **Research cannot be fully offline.** Finding what is trending now needs the internet. What can be local and free: the Digital Garden, cached trend and research data, and fetching public pages without a paid AI. The AI part (synthesis and angle) can be local.
6. **Quality risk.** A local 8B to 27B model writes weaker scripts and judges less reliably than Claude. The skill's own gates (claims check, hook/loop check, QA rubric, blind review) are the safety net, and the blind reviewer would also have to run locally.
7. **Memory.** The 27B model (about 18 GB) and ComfyUI SDXL (13 to 16 GB peak, per the engine's own notes) do not fit together on one Mac. Steps must run in sequence and unload models between them.
8. **Skill variants.** Five worktrees hold five branches of the skill (`original-video-creator`, `openart-generation`, `animated-scene-route`, `art-direction`, `video-pipeline-split`). The installed one is the first; the OpenArt branch depends on a paid cloud service.

## 4. Proposed order (each step usable on its own)

**A. Settings and navigation (small, no AI work).**
- `/settings` gains Integrations: Ollama, ComfyUI, Digital Garden, Creative Studio, connected MCP servers. Each card shows live status, address, what is missing and the exact fix. Backend: one `integrations.py` of read-only status probes plus a few UI-only actions (start ComfyUI via the existing script, pull and delete Ollama models).
- Sidebar entries for Digital Garden (`:4333`) and Creative Studio (`:4340`) that open them in a new tab, with a Start button when they are down.
- Previews gain a "Script and scene plan" link into Creative Studio.

**B. Local LLM as a first-class provider.** Generalise `llm.py` to a `chat()` with an Ollama `/api/chat` path (messages, tool calls, `think`, `num_ctx`, temperature, keep-alive), configurable base URL and model. Cloud providers stay available but are never required. Settings gets model list, pull, delete, and inference settings.

**C. Channel brief.** The skill already reads channel cards (`cs-projects/_channels`). Reuse them rather than invent a second format: a form in Channels to edit niche, style, tone and research preferences, saved to that card.

**D. Agent runner pilot.** Run the skill's steps 1 to 7 with an Ollama tool-calling loop, one step checkpointed at a time, ending in `awaiting_approval` as today. Before building the UI, measure: run the skill's own `evals/` against `qwen3:8b` and `qwen3.8:27b` and report pass rates. If a local model cannot pass the evals, the runner is not worth shipping and we say so.

**E. ComfyUI adapter.** Done in Creative Studio (a separate codebase), not in Content Garden: API-format workflow files with named inputs, a mapping file per workflow, checkpoint and LoRA pickers fed from ComfyUI's `/object_info`. Content Garden Settings only displays and edits the mapping.

**F. Skill packaging.** Point the runner at one chosen variant of the skill and show its version in Settings. The skill is reused as written; no logic is copied.

## 5. Decisions I need

1. **Which skill variant is canonical?** The installed `feat/original-video-creator`, or one of the other four? I recommend the installed one, with the OpenArt branch left out.
2. **Start with A, B and the evals from D?** I recommend this order. It delivers visible Settings and navigation quickly and tests whether local models can do the job before the large runner is built.
3. **May I change Creative Studio (`~/CreativeStudio`) for step E?** It is a separate repo.
4. **Accept the limits:** no local text-to-video, web discovery needs the internet, local scripts will be weaker and gated harder.
