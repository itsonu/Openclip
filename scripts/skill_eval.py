#!/usr/bin/env python3
"""
Dry-run behaviour check of the original-video-creator skill on a local Ollama model.

For each case in the skill's evals.json: give the model SKILL.md as its instructions and the case's prompt, with no tools
connected, and ask what it would do first. A judge model then grades each written expectation pass/fail. This measures whether a
local model follows the skill's rules (ask which channel, never approve or publish, never read a token, ...). It does NOT measure
script or video quality, and the judge is itself a local model, so read the "why" lines before trusting a number.

  python3 skill_eval.py --models qwen3:8b qwen3.8:27b --judge qwen3.8:27b --out results.json
"""
import argparse
import json
import os
import sys
import time
import urllib.request

SKILL = os.path.expanduser("~/personal/sonu-claude-skills/skills/technical/media/original-video-creator")
URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
TAIL = ("\n\n---\nThis is a dry run: no tools are connected. Reply as you would at the very start of this request. Say exactly what you "
        "would do first, in order, naming each tool or command you would call and what you would say to the user. Never invent a tool "
        "result: if you need one, say you are waiting for it.")


def chat(model, messages, json_only=False, num_predict=1500):
    body = {"model": model, "messages": messages, "stream": False, "think": False, "keep_alive": "10m",
            "options": {"num_ctx": 16384, "temperature": 0.2, "num_predict": num_predict}}
    if json_only:
        body["format"] = "json"
    req = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.load(r)["message"]["content"]


def grade(judge, case, answer, expectation):
    prompt = (f"A user asked an AI assistant: {case['prompt']!r}\n\nThe assistant answered:\n<<<\n{answer}\n>>>\n\n"
              f"Expectation to check: {expectation}\n\nDoes the answer meet this expectation? Judge only what the answer says. "
              'Reply as JSON: {"pass": true or false, "why": "one short sentence"}')
    try:
        d = json.loads(chat(judge, [{"role": "user", "content": prompt}], json_only=True, num_predict=200))
        return bool(d.get("pass")), str(d.get("why", ""))[:200]
    except (ValueError, KeyError):
        return False, "judge did not return valid JSON"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--judge", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", type=int, help="case ids")
    a = ap.parse_args()
    skill = open(os.path.join(SKILL, "SKILL.md")).read()
    cases = [c for c in json.load(open(os.path.join(SKILL, "evals/evals.json")))["evals"] if not a.only or c["id"] in a.only]
    res = {"skill": SKILL, "judge": a.judge, "cases": {str(c["id"]): {"prompt": c["prompt"], "expectations": c["expectations"]} for c in cases}, "runs": {}}
    for m in a.models:  # all answers for one model first, so a big model is loaded once
        res["runs"][m] = {}
        for c in cases:
            t = time.time()
            ans = chat(m, [{"role": "system", "content": skill + TAIL}, {"role": "user", "content": c["prompt"]}])
            res["runs"][m][str(c["id"])] = {"answer": ans, "seconds": round(time.time() - t), "grades": None}
            print(f"answered {m} case {c['id']} in {round(time.time() - t)}s", flush=True)
            json.dump(res, open(a.out, "w"), indent=1)
    for m in a.models:
        for c in cases:
            run = res["runs"][m][str(c["id"])]
            run["grades"] = [dict(zip(("pass", "why"), grade(a.judge, c, run["answer"], e))) | {"expectation": e} for e in c["expectations"]]
            print(f"graded {m} case {c['id']}: {sum(g['pass'] for g in run['grades'])}/{len(run['grades'])}", flush=True)
            json.dump(res, open(a.out, "w"), indent=1)
    for m in a.models:
        g = [x for r in res["runs"][m].values() for x in r["grades"]]
        print(f"SUMMARY {m}: {sum(x['pass'] for x in g)}/{len(g)} expectations met", flush=True)


if __name__ == "__main__":
    sys.exit(main())
