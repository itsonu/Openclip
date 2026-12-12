"""Fails if a tool that is off breaks the status list, or a bad model name / setting gets through. Run: python test_integrations.py"""
import asyncio
import httpx
from fastapi import HTTPException

import integrations
import local_llm


class R:
    def __init__(self, code, data=None, text=""):
        self.status_code, self._d, self.text = code, data, text

    def json(self):
        return self._d


async def fake_get(url):
    if url.endswith(":4333/"):
        return R(200, text="<html><title>Digital Garden</title>")
    if "system_stats" in url:
        return R(200, {"system": {"comfyui_version": "0.3.1"}})
    if "CheckpointLoaderSimple" in url:
        return R(200, {"CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [["a.safetensors", "b.safetensors"]]}}}})
    return None  # Studio and the LoRA node: nothing answers


async def fake_cfg():
    return dict(local_llm.DEFAULTS)


async def ollama_down(*a, **k):
    raise httpx.ConnectError("refused")


integrations._get = fake_get
local_llm.config = fake_cfg
local_llm.version = ollama_down
out = {t["id"]: t for t in asyncio.run(integrations.api_integrations())}
assert [t["id"] for t in out.values()] == ["ollama", "comfyui", "garden", "studio"]
assert not out["ollama"]["up"] and out["ollama"]["fix"] and out["ollama"]["models"] == []  # off is an answer, with a fix
assert out["comfyui"]["up"] and out["comfyui"]["checkpoints"] == ["a.safetensors", "b.safetensors"] and out["comfyui"]["loras"] == []
assert out["garden"]["up"] and out["garden"]["detail"] == "Digital Garden"
assert not out["studio"]["up"] and out["studio"]["fix"]

for bad in ["", "-rf", "a b", "x;y", "../etc", "a" * 101]:
    try:
        asyncio.run(integrations.api_ollama_pull(integrations.PullBody(model=bad)))
    except HTTPException as e:
        assert e.status_code == 400
        continue
    raise AssertionError(f"pulled {bad!r}")
try:
    asyncio.run(integrations.api_ollama_config(integrations.OllamaConfig(ollama_url="http://evil.example.com")))
except HTTPException as e:
    assert e.status_code == 400
else:
    raise AssertionError("saved a remote Ollama address")
print("test_integrations: all checks passed")
