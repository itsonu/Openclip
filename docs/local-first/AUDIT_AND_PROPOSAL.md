# Local-first studio: audit and proposal

Audited 2026-12-12 on this Mac (25.8 GB RAM).

**What "local" means here** (clarified by you): no paid services. The internet, free services and free downloads are all fine. So web research is allowed, and free models and tools can be downloaded.

**Status:** section 1 (preview bug) is fixed. Steps A and B of section 4 are built (see "Built so far" at the end). The rest is not built.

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
4. **No working local text-to-video yet.** Creative Studio reports `ai-video: blocked` (no model; AnimateAnything ran out of memory on this Mac). Free downloads are now allowed, so smaller open video models for ComfyUI (for example LTX-Video or Wan variants) are candidates, but I have not tested any against 25.8 GB of RAM, so I am not promising them. Until one passes, motion means Remotion, Blender, HyperFrames and animated stills.
5. **Research can use the internet, but free sources only.** Trend discovery can use public pages, RSS, yt-dlp and the existing `trends.py`/`research.py`, plus the Digital Garden. Only the paid AI part (synthesis, angle) moves to the local model.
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

**G. Live-Instagram research browser (your addition).** The equivalent of Claude in Chrome for a local model: a small tool set the runner can call (open a URL, read the page text, scroll, take a screenshot that `qwen3-vl:8b` can read, click a named element) driving your own Chrome over its debugging port, so it uses the Instagram login you already have. Nothing new to pay for. The existing `ig-viral` skill already sets the rules, and the tool enforces them in code rather than hoping a model obeys:
- **Read-only.** Clicks on Like, Follow, Comment, Share, Post, Send and Message are refused. Only instagram.com and the listed public sites are reachable.
- **Human pace and a daily cap**, as `ig-viral` says (about ten accounts, a dozen reels each). No crawling, no scraping library.
- **No passwords handled.** You log in yourself; the tool never sees or stores a credential.
- **Recommended build:** fixed, scripted routines first (open a hashtag or account, read each reel's caption, audio name, view and like counts) with the model only judging what was read. Free-form "browse like a person" agents are unreliable on 8B models, so that stays a fallback (open-source `browser-use` supports Ollama and could be tried).
- **Risk you should know:** Instagram's terms restrict automated access, and automated browsing of a logged-in account can get it rate-limited or action-blocked, even when read-only. The caps reduce that risk but cannot remove it. Using a separate research account instead of the posting accounts keeps any block away from the channels.
- **Needs:** Chrome started with a debugging port (a launcher script I would add), and Playwright (the browsers are already cached on this Mac; the Python package is not installed).

## 5. Decisions I need

1. **Which skill variant is canonical?** The installed `feat/original-video-creator`, or one of the other four? I recommend the installed one, with the OpenArt branch left out.
2. **Start with A, B and the evals from D?** I recommend this order. It delivers visible Settings and navigation quickly and tests whether local models can do the job before the large runner is built.
3. **May I change Creative Studio (`~/CreativeStudio`) for step E?** It is a separate repo.
4. **Research account:** run the live-Instagram browser on a separate research account (recommended) or on a posting account?
5. **Accept the limits:** no proven local text-to-video yet (a free model may be tried), and local scripts will be weaker and gated harder.

## 6. Built so far (branch `feat/local-first`)

- **Preview drawer** on `/content` rows.
- **`backend/local_llm.py`**: Ollama settings (address must be this Mac, context size, temperature, thinking, keep-loaded), `chat` with tool support, model list. The existing clip-suggestion caller now uses these settings. Check: `test_local_llm.py`.
- **`backend/integrations.py`**: live status of Ollama, ComfyUI, Digital Garden and Creative Studio; UI-only actions for Ollama config, download, delete and starting ComfyUI with your existing launcher. Check: `test_integrations.py`.
- **Settings, Local tools**: one card per tool with status, the exact fix when it is down, model list with Use for AI and Delete, download box, inference settings, ComfyUI checkpoints and LoRAs.
- **Sidebar, Apps**: Digital Garden and Creative Studio open in a new tab.
- **Not shown:** the list of MCP servers. It lives in Claude's own config, which holds secrets, so the app does not read it. The Garden and Studio cards cover the two this pipeline needs.
- **`scripts/skill_eval.py`**: dry-run check of the skill's behaviour rules on a local model (results below once run).
