"""
integrations.py - Status and control for the local tools the studio runs on: Ollama, ComfyUI, Digital Garden, Creative Studio.

Read-only probes with short timeouts (a tool that is off is a normal answer, not an error), plus a few UI-only actions:
Ollama config / pull / delete and starting ComfyUI with a launcher the user already has. Nothing here reads a token or a secret.
"""

import asyncio
import os
import re
import subprocess
from typing import Optional

import httpx  # type: ignore
from fastapi import APIRouter, HTTPException  # type: ignore
from pydantic import BaseModel  # type: ignore

import local_llm  # type: ignore

router = APIRouter()

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")
GARDEN_URL = os.environ.get("GARDEN_URL", "http://127.0.0.1:4333")
STUDIO_URL = os.environ.get("STUDIO_URL", "http://127.0.0.1:4340")
COMFY_START = os.environ.get("COMFYUI_START", os.path.expanduser("~/personal/anime-factory/scripts/start-engine.sh"))
_MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$")
PULLS: dict[str, dict] = {}


async def _get(url: str) -> Optional[httpx.Response]:
    """None when nothing answers in 2.5 s."""
    try:
        async with httpx.AsyncClient(timeout=2.5) as c:
            return await c.get(url)
    except httpx.HTTPError:
        return None


async def _ollama() -> dict:
    cfg = await local_llm.config()
    out = {"id": "ollama", "label": "Ollama", "url": cfg["ollama_url"], "up": False, "config": cfg, "models": [], "detail": "",
           "fix": "Install Ollama from ollama.com, or run `ollama serve` in a terminal."}
    try:
        out["detail"] = f"Ollama {await local_llm.version()}"
        out["models"] = await local_llm.models()
        out["up"] = True
        out["fix"] = "" if out["models"] else "No models yet. Pull one below, for example qwen3:8b."
    except (httpx.HTTPError, ValueError) as e:
        out["detail"] = str(e) if isinstance(e, ValueError) else "Not answering"
    return out


async def _comfy() -> dict:
    out = {"id": "comfyui", "label": "ComfyUI", "url": COMFY_URL, "up": False, "detail": "", "checkpoints": [], "loras": [],
           "can_start": os.path.isfile(COMFY_START), "fix": ""}
    r = await _get(COMFY_URL + "/system_stats")
    if r is None or r.status_code != 200:
        out["detail"] = "Not running"
        out["fix"] = "Use the Start ComfyUI button." if out["can_start"] else f"Start ComfyUI, or set COMFYUI_START to a launcher script (looked for {COMFY_START})."
        return out
    out["up"] = True
    out["detail"] = "ComfyUI " + str((r.json().get("system") or {}).get("comfyui_version") or "running")
    for node, field, key in (("CheckpointLoaderSimple", "ckpt_name", "checkpoints"), ("LoraLoader", "lora_name", "loras")):
        o = await _get(f"{COMFY_URL}/object_info/{node}")
        try:
            out[key] = o.json()[node]["input"]["required"][field][0] if o is not None and o.status_code == 200 else []
        except (KeyError, IndexError, ValueError, TypeError):
            out[key] = []
    return out


async def _web(id: str, label: str, url: str, fix: str) -> dict:
    r = await _get(url + "/")
    up = r is not None and r.status_code < 500
    m = re.search(r"<title>([^<]*)", r.text) if up else None
    return {"id": id, "label": label, "url": url, "up": up, "detail": (m.group(1).strip() if m else "Answering") if up else "Not running", "fix": "" if up else fix}


@router.get("/api/integrations")
async def api_integrations():
    o, c, g, s = await asyncio.gather(_ollama(), _comfy(),
        _web("garden", "Digital Garden", GARDEN_URL, "Start the Digital Garden app on this Mac."),
        _web("studio", "Creative Studio", STUDIO_URL, 'Open "Start Creative Studio.command" in the CreativeStudio folder. Templates and styles in the Library load without it.'))
    return [o, c, g, s]


class OllamaConfig(BaseModel):
    ollama_url: Optional[str] = None
    ollama_num_ctx: Optional[str] = None
    ollama_temperature: Optional[str] = None
    ollama_think: Optional[str] = None
    ollama_keep_alive: Optional[str] = None


@router.put("/api/integrations/ollama/config")
async def api_ollama_config(body: OllamaConfig):
    import settings as settings_mod  # type: ignore
    try:
        ok = local_llm.check_config({k: v for k, v in body.model_dump().items() if v is not None})
    except ValueError as e:
        raise HTTPException(400, str(e))
    for k, v in ok.items():
        await settings_mod.set_setting(k, v)
    return await local_llm.config()


class PullBody(BaseModel):
    model: str


async def _pull(name: str, cfg: dict) -> None:
    st = PULLS[name]
    try:
        async with httpx.AsyncClient(timeout=None) as c:
            async with c.stream("POST", local_llm.check_url(cfg["ollama_url"]) + "/api/pull", json={"model": name, "stream": True}) as r:
                async for line in r.aiter_lines():
                    if not line:
                        continue
                    import json
                    d = json.loads(line)
                    if d.get("error"):
                        raise RuntimeError(d["error"])
                    st.update(status=d.get("status", ""), completed=d.get("completed", st["completed"]), total=d.get("total", st["total"]))
        st["status"] = "done"
    except Exception as e:  # noqa: BLE001 - reported to the person, not raised into the event loop
        st.update(status="error", error=str(e) or e.__class__.__name__)


@router.post("/api/integrations/ollama/pull", status_code=202)
async def api_ollama_pull(body: PullBody):
    name = body.model.strip()
    if not _MODEL.match(name):
        raise HTTPException(400, "That is not a model name (for example qwen3:8b)")
    if PULLS.get(name, {}).get("status") not in (None, "done", "error"):
        return PULLS[name]
    PULLS[name] = {"model": name, "status": "starting", "completed": 0, "total": 0, "error": None}
    asyncio.create_task(_pull(name, await local_llm.config()))
    return PULLS[name]


@router.get("/api/integrations/ollama/pull")
async def api_ollama_pulls():
    return list(PULLS.values())


@router.delete("/api/integrations/ollama/models/{name:path}")
async def api_ollama_delete(name: str):
    if not _MODEL.match(name):
        raise HTTPException(400, "That is not a model name")
    try:
        await local_llm.delete_model(name)
    except httpx.HTTPStatusError as e:
        raise HTTPException(404 if e.response.status_code == 404 else 502, f"Ollama said {e.response.status_code}")
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(502, str(e) or "Ollama is not answering")
    return {"deleted": name}


@router.post("/api/integrations/comfyui/start", status_code=202)
async def api_comfy_start():
    if not os.path.isfile(COMFY_START):
        raise HTTPException(404, "No ComfyUI launcher found. Set COMFYUI_START to your start script.")
    # the launcher is idempotent (skips what is already up); detached so it outlives a backend restart
    subprocess.Popen(["/bin/bash", COMFY_START], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"started": True}
