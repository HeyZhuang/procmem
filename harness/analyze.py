#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 结果分析：成功率(Wilson 区间)、步数/token 开销、检索质量、配对对比。"""
import json, glob, os, math, sys, collections

H = "./harness"
RES = os.path.join(H, "results")

def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))

def main(path=None):
    path = path or sorted(glob.glob(os.path.join(RES, "e1_merged.json")))[-1]
    rows = json.load(open(path, encoding="utf-8"))
    rows = [r for r in rows if "error" not in r]
    print(f"记录 {len(rows)}，任务 {len({r['task'] for r in rows})}")

    # 1) 总成功率
    for on in (0, 1):
        sub = [r for r in rows if r["skills_on"] == on]
        k = sum(1 for r in sub if r["verify"].get("ok"))
        n = len(sub)
        lo, hi = wilson(k, n)
        tot = sum(r["prompt_tokens"] + r["completion_tokens"] for r in sub)
        print(f'技能={"开" if on else "关"}: 成功 {k}/{n}={k/n:.1%} CI[{lo:.1%},{hi:.1%}] '
              f'平均token={tot/n:,.0f} 平均步数={sum(r["steps"] for r in sub)/n:.2f}')

    # 2) 按族
    fams = sorted({r["family"] for r in rows})
    print("\n族 | 关技能成功率 | 开技能成功率")
    for f in fams:
        o = {}
        for on in (0, 1):
            sub = [r for r in rows if r["family"] == f and r["skills_on"] == on]
            o[on] = f'{sum(1 for r in sub if r["verify"].get("ok"))}/{len(sub)}'
        print(f'{f} | {o[0]} | {o[1]}')

    # 3) 配对（同 task+repeat）
    key = lambda r: (r["task"], r["repeat"])
    d0 = {key(r): r for r in rows if r["skills_on"] == 0}
    d1 = {key(r): r for r in rows if r["skills_on"] == 1}
    both = set(d0) & set(d1)
    win = sum(1 for k in both if d1[k]["verify"].get("ok") and not d0[k]["verify"].get("ok"))
    lose = sum(1 for k in both if d0[k]["verify"].get("ok") and not d1[k]["verify"].get("ok"))
    print(f"\n配对 {len(both)} 组：开技能变好 {win}，变差 {lose}")

    # 4) 检索质量
    tasks = {}
    for f in sorted(glob.glob(os.path.join(H, "tasks40", "*.json"))):
        t = json.load(open(f, encoding="utf-8"))
        tasks[t["task_id"]] = t
    inj = [r for r in rows if r["skills_on"]]
    per_task = {}
    for r in inj:
        per_task.setdefault(r["task"], {"injected": r.get("injected", []), "ok": [], "tok": []})
        per_task[r["task"]]["ok"].append(r["verify"].get("ok"))
        per_task[r["task"]]["tok"].append(r["prompt_tokens"])
    gold_hit = 0; gold_n = 0; none_n = 0; none_inject = 0
    for tid, v in per_task.items():
        g = tasks[tid]["gold_skill"]
        top1 = v["injected"][0] if v["injected"] else None
        if g:
            gold_n += 1; gold_hit += (top1 == g)
        else:
            none_n += 1; none_inject += (top1 is not None)
    print(f"\n检索：有金标 {gold_n} 条，top1 命中 {gold_hit} ({gold_hit/max(1,gold_n):.0%})；"
          f"无适用技能 {none_n} 条，误注入 {none_inject} ({none_inject/max(1,none_n):.0%})")

    # 5) 每任务明细表
    print("\n任务 | 关:成功率/平均tok | 开:成功率/平均tok | 注入技能")
    for tid in sorted(per_task):
        a = [r for r in rows if r["task"] == tid and r["skills_on"] == 0]
        b = per_task[tid]
        print(f'{tid} | {sum(1 for r in a if r["verify"].get("ok"))}/{len(a)} {sum(r["prompt_tokens"] for r in a)/max(1,len(a)):,.0f} | '
              f'{sum(1 for x in b["ok"] if x)}/{len(b["ok"])} {sum(b["tok"])/max(1,len(b["tok"])):,.0f} | '
              f'{(b["injected"] or ["-"])[0]}')

    out = {
        "n_runs": len(rows),
        "success": {str(on): [sum(1 for r in rows if r["skills_on"] == on and r["verify"].get("ok")),
                              sum(1 for r in rows if r["skills_on"] == on)] for on in (0, 1)},
        "paired_win_lose": [win, lose],
        "retrieval": {"gold_n": gold_n, "gold_top1": gold_hit, "none_n": none_n, "none_injected": none_inject},
    }
    json.dump(out, open(os.path.join(RES, "e1_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
