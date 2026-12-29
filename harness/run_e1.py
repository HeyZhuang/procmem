#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 编排 v2：40 任务 × {有/无技能} × N 重复，BM25 top-1 检索，自动校验，可并行。
用法: python3 run_e1.py --reps 3 --workers 3 --pattern 'tasks40/*.json' --tag e1
"""
import json, os, glob, shutil, subprocess, sys, time, argparse, concurrent.futures as cf

H = "./harness"
PY = "/usr/local/lib/hermes-agent/venv/bin/python"
RES = os.path.join(H, "results")
SKILL_CAP = int(os.environ.get("SKILL_CAP", "1500"))
os.makedirs(RES, exist_ok=True)
sys.path.insert(0, H)
import bm25  # noqa

def one(task, on, rep, tag):
    sb = os.path.join(H, "sb", f'{tag}_{task["task_id"]}_s{on}_r{rep}')
    shutil.rmtree(sb, ignore_errors=True); os.makedirs(sb, exist_ok=True)
    tj = os.path.join(RES, f'_task_{tag}_{task["task_id"]}.json')
    payload = dict(task)
    payload["skills_text"] = task.get("_skills_text", []) if on else []
    json.dump(payload, open(tj, "w", encoding="utf-8"), ensure_ascii=False)
    outp = os.path.join(RES, f'{tag}_{task["task_id"]}_s{on}_r{rep}.json')
    env = {**os.environ, "HF_SANDBOX": sb, "MAX_STEPS": os.environ.get("MAX_STEPS", "10")}
    p = subprocess.run([PY, os.path.join(H, "agent.py"), tj, str(on), outp],
                       capture_output=True, text=True, timeout=1200, env=env)
    rec = json.load(open(outp, encoding="utf-8")) if os.path.exists(outp) else {
        "task": task["task_id"], "error": (p.stderr or "")[-400:], "steps": 0,
        "prompt_tokens": 0, "completion_tokens": 0, "wall_s": 0}
    v = subprocess.run([PY, os.path.join(H, "verify_generic.py"), tj, sb],
                       capture_output=True, text=True, timeout=300)
    try:
        rec["verify"] = json.loads(v.stdout.strip().splitlines()[-1])
    except Exception:
        rec["verify"] = {"ok": False, "raw": (v.stdout + v.stderr)[-300:]}
    rec.update({"family": task["family"], "gold_skill": task.get("gold_skill"),
                "skills_on": bool(on), "repeat": rep,
                "injected": [s["name"] for s in task.get("_skill_meta", [])] if on else [],
                "inject_chars": sum(len(x) for x in task.get("_skills_text", [])) if on else 0})
    json.dump(rec, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(sb, ignore_errors=True)
    return rec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--pattern", default="tasks40/*.json")
    ap.add_argument("--tag", default="e1")
    a = ap.parse_args()
    tasks = []
    for f in sorted(glob.glob(os.path.join(H, a.pattern))):
        t = json.load(open(f, encoding="utf-8"))
        r = bm25.retrieve(t["instruction"], 1)
        t["_skill_meta"] = [{"name": x["name"], "score": x["score"]} for x in r]
        t["_skills_text"] = [f"### {x['name']}\n{x['text'][:SKILL_CAP]}" for x in r]
        tasks.append(t)
    jobs = [(t, on, rep) for t in tasks for on in (0, 1) for rep in range(1, a.reps + 1)]
    print(f"任务 {len(tasks)} × 条件2 × 重复{a.reps} = {len(jobs)} 次运行", flush=True)
    rows = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(one, t, on, rep, a.tag): (t["task_id"], on, rep) for t, on, rep in jobs}
        for i, fu in enumerate(cf.as_completed(futs), 1):
            try:
                rec = fu.result()
            except Exception as e:
                tid, on, rep = futs[fu]
                rec = {"task": tid, "skills_on": bool(on), "repeat": rep,
                       "error": f"{type(e).__name__}: {e}", "verify": {"ok": False}}
            rows.append(rec)
            print(f'[{i}/{len(jobs)}] {rec["task"]} s{int(rec["skills_on"])} r{rec["repeat"]} '
                  f'steps={rec.get("steps")} tok={rec.get("prompt_tokens")}+{rec.get("completion_tokens")} '
                  f'ok={rec["verify"].get("ok")}', flush=True)
            json.dump(rows, open(os.path.join(RES, f"{a.tag}_partial.json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
    dest = os.path.join(RES, f"{a.tag}_all.json")
    json.dump(rows, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("→", dest)

if __name__ == "__main__":
    main()
