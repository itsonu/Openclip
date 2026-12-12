"""
local_llm.py - Ollama as a first-class local provider.

Settings live in the ``settings`` table (ollama_*); a value never saved falls back to DEFAULTS. ``chat`` takes tools, so an
agent loop can run on a local model. Cloud providers in llm.py are untouched and never required.
"""

import os
import urllib.parse
from typing import Optional

import httpx  # type: ignore

import settings as settings_mod  # type: ignore

DEFAULTS = {
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_num_ctx": "16384",
    "ollama_temperature": "0.7",
    "ollama_think": "false",
    "ollama_keep_alive": "5m",
}
_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def check_url(url: str) -> str:
    """http(s) only, and this Mac only unless OPENCLIP_ALLOW_REMOTE_OLLAMA=1 (the backend makes the request, so the host is not free)."""
    u = urllib.parse.urlparse(url.strip())
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("The Ollama address must start with http:// or https://")
    if u.hostname not in _LOOPBACK and os.environ.get("OPENCLIP_ALLOW_REMOTE_OLLAMA") != "1":
        raise ValueError("Ollama must run on this Mac (localhost). Set OPENCLIP_ALLOW_REMOTE_OLLAMA=1 to allow another host.")
    return f"{u.scheme}://{u.netloc}"


def check_config(cfg: dict) -> dict:
    """The validated, normalised subset of ``cfg`` that may be saved; raises ValueError naming the first bad field."""
    out = {}
    for k, v in cfg.items():
        if k not in DEFAULTS:
            continue
        v = str(v).strip()
        if k == "ollama_url":
            v = check_url(v)
        elif k == "ollama_num_ctx":
            if not v.isdigit() or not 512 <= int(v) <= 262144:
                raise ValueError("Context size must be a whole number from 512 to 262144")
        elif k == "ollama_temperature":
            try:
                ok = 0 <= float(v) <= 2
            except ValueError:
                ok = False
            if not ok:
                raise ValueError("Temperature must be a number from 0 to 2")
        elif k == "ollama_think":
            if v not in ("true", "false"):
                raise ValueError("Thinking must be on or off")
        elif k == "ollama_keep_alive":
            if not v or len(v) > 8 or not (v == "-1" or v[:-1].isdigit() and v[-1] in "smh" or v.isdigit()):
                raise ValueError("Keep loaded must look like 5m, 30s, 1h or -1")
        out[k] = v
    return out


async def config() -> dict:
    return {k: await settings_mod.get_setting(k) or d for k, d in DEFAULTS.items()}


async def _call(method: str, path: str, cfg: Optional[dict] = None, timeout: float = 10.0, **kw) -> httpx.Response:
    cfg = cfg or await config()
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.request(method, check_url(cfg["ollama_url"]) + path, **kw)
    r.raise_for_status()
    return r


async def version() -> str:
    return (await _call("GET", "/api/version", timeout=3.0)).json().get("version", "")


async def models() -> list[dict]:
    """Installed models, each flagged ``loaded`` when it is in memory right now."""
    tags = (await _call("GET", "/api/tags")).json().get("models", [])
    loaded = {m["name"] for m in (await _call("GET", "/api/ps")).json().get("models", [])}
    return [{"name": m["name"], "size": m.get("size", 0), "modified": m.get("modified_at"), "loaded": m["name"] in loaded,
             "params": (m.get("details") or {}).get("parameter_size"), "quant": (m.get("details") or {}).get("quantization_level")} for m in tags]


async def delete_model(name: str) -> None:
    await _call("DELETE", "/api/delete", json={"model": name})


async def chat(messages: list[dict], model: str, tools: Optional[list[dict]] = None, json_only: bool = False) -> dict:
    """One non-streaming chat turn; returns Ollama's ``message`` (role, content, and tool_calls when the model asks for a tool)."""
    cfg = await config()
    body = {"model": model, "messages": messages, "stream": False, "think": cfg["ollama_think"] == "true", "keep_alive": cfg["ollama_keep_alive"],
            "options": {"num_ctx": int(cfg["ollama_num_ctx"]), "temperature": float(cfg["ollama_temperature"])}}
    if tools:
        body["tools"] = tools
    if json_only:
        body["format"] = "json"
    # ponytail: one request at a time per call; a 27B model can take minutes, so the timeout is generous and there is no streaming
    return (await _call("POST", "/api/chat", cfg=cfg, timeout=900.0, json=body)).json()["message"]
