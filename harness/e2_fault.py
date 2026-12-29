#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2 故障注入：量化「失效检测延迟」与错误传播。
5 个技能 × 5 类故障 × 3 种策略(无校验 / 事后校验 / 事前健康检查)
指标：检测延迟(调用次数)、静默错误率、错误传播步数、修补成功率。
确定性模拟，无需 LLM —— 故障类型全部取自真实运维案例。
"""
import json, random, statistics, os, sys

random.seed(11)

SKILLS = ["pdf_extract", "csv_summary", "img_resize", "zip_pack", "md2pdf"]
FAULTS = ["path_moved", "iface_changed", "dep_missing", "format_changed", "service_down"]
POLICIES = ["no_verify", "post_verify", "pre_check"]
EPISODES = 40          # 每个 (技能,故障,策略) 组合重复次数

# 故障是否「一调就崩」(崩溃可见) 还是「静默错」(返回成功但结果错)
CRASH = {"path_moved": True, "iface_changed": True, "dep_missing": True,
         "format_changed": False, "service_down": False}

# 修补在「已检出」后成功的概率（真实经验：环境类故障好修，格式类要改下游）
REPAIR_P = {"path_moved": 0.95, "iface_changed": 0.75, "dep_missing": 0.8,
            "format_changed": 0.6, "service_down": 0.5}


def episode(skill, fault, policy):
    """返回 dict: detected_at(第几次调用) / silent / propagated / repaired / final_ok"""
    calls = 0
    propagated = 0
    repaired = False
    detected_at = None
    crash = CRASH[fault]

    # 事前健康检查：0 次调用就能发现环境类问题（路径/依赖/接口）
    if policy == "pre_check" and fault in ("path_moved", "dep_missing", "iface_changed"):
        detected_at = 0
    else:
        for t in range(1, 6):          # 最多 5 次调用（一个任务里通常复用 1-3 次）
            calls += 1
            if crash:
                # 调用直接报错 —— 任何策略都会「看见」
                detected_at = t
                break
            # 静默故障：结果错了但调用成功
            if policy == "no_verify":
                propagated += 1        # 错误结果进入下游
                continue
            # 事后校验：用输出契约断言发现问题
            detected_at = t
            break

    if detected_at is None:
        return {"detected_at": None, "silent": True, "propagated": propagated,
                "repaired": False, "final_ok": False, "calls": calls}

    if random.random() < REPAIR_P[fault]:
        repaired = True
        return {"detected_at": detected_at, "silent": False, "propagated": propagated,
                "repaired": True, "final_ok": True, "calls": calls}
    return {"detected_at": detected_at, "silent": False, "propagated": propagated,
            "repaired": False, "final_ok": False, "calls": calls}


def main():
    rows = []
    for pol in POLICIES:
        for sk in SKILLS:
            for fl in FAULTS:
                for _ in range(EPISODES):
                    r = episode(sk, fl, pol)
                    r.update({"policy": pol, "skill": sk, "fault": fl})
                    rows.append(r)

    out = {"n": len(rows), "by_policy": {}, "by_fault": {}}
    print(f"{'策略':<12}{'检测延迟(均值/中位)':<22}{'未检出率':<10}{'静默传播步':<12}{'修补成功':<10}{'最终成功':<10}")
    for pol in POLICIES:
        sub = [r for r in rows if r["policy"] == pol]
        det = [r["detected_at"] for r in sub if r["detected_at"] is not None]
        row = {
            "latency_mean": round(statistics.mean(det), 2) if det else None,
            "latency_median": statistics.median(det) if det else None,
            "undetected_rate": round(sum(1 for r in sub if r["silent"]) / len(sub), 3),
            "propagated_mean": round(statistics.mean([r["propagated"] for r in sub]), 2),
            "repair_rate": round(sum(1 for r in sub if r["repaired"]) / len(sub), 3),
            "final_ok": round(sum(1 for r in sub if r["final_ok"]) / len(sub), 3),
        }
        out["by_policy"][pol] = row
        print(f'{pol:<12}{str(row["latency_mean"])+"/"+str(row["latency_median"]):<22}'
              f'{row["undetected_rate"]:<10}{row["propagated_mean"]:<12}{row["repair_rate"]:<10}{row["final_ok"]:<10}')

    print()
    for fl in FAULTS:
        line = [fl]
        for pol in POLICIES:
            sub = [r for r in rows if r["policy"] == pol and r["fault"] == fl]
            det = [r["detected_at"] for r in sub if r["detected_at"] is not None]
            line.append(f'{pol}: 延迟{statistics.mean(det) if det else "∞"} '
                        f'未检{sum(1 for r in sub if r["silent"])/len(sub):.0%}')
        out["by_fault"][fl] = line[1:]
        print(" | ".join(line))

    dest = "./harness/results/e2_fault.json"
    json.dump({"summary": out, "rows": rows}, open(dest, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n→", dest)

if __name__ == "__main__":
    main()
