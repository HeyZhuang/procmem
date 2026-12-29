#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 最小 Agent 回环（论文实验脚手架）
- OpenAI 兼容 /chat/completions（火山方舟 Agent Plan）
- 工具：write_file / terminal（都限制在 sandbox/ 内）
- 记录：steps、tool calls、prompt/completion tokens、耗时、终止原因
用法: python3 agent.py <task.json> <skills_on:0|1> <out.json>
"""
import json, os, re, sys, time, subprocess, urllib.request, shutil

CFG = "/root/.hermes/config.yaml"
SANDBOX = os.environ.get("HF_SANDBOX", "./harness/sandbox")

def load_llm():
    txt = open(CFG, encoding="utf-8").read()
    base = re.search(r"^\s*base_url:\s*(\S+)", txt, re.M).group(1)
    key = re.search(r"^\s*api_key:\s*(\S+)", txt, re.M).group(1)
    model = re.search(r"^\s*default:\s*(\S+)", txt, re.M).group(1)
    return base.rstrip("/"), key, model

TOOLS = [
    {"type": "function", "function": {
        "name": "terminal",
        "description": "在 sandbox 目录内执行 shell 命令，返回 stdout/stderr/退出码",
        "parameters": {"type": "object", "properties": {
            "cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "在 sandbox 目录内写文件（相对路径）",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
]

SYSTEM = ("你是一个在 Linux 沙箱里工作的自动化助手。你只能通过 terminal 和 write_file 两个工具操作目录 "
          "sandbox/ 内的文件（相对路径即相对 sandbox）。任务完成后用一句中文总结，不要再调用工具。"
          "可用工具：python3、pdf 相关库(fitz)、PIL、poppler 无。不要上网。")


def call_llm(base, key, model, messages, tools=None):
    body = {"model": model, "messages": messages, "temperature": 0.2}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        base + "/chat/completions", data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def run_tool(name, args, sb):
    if name == "terminal":
        cmd = args.get("cmd", "")
        p = subprocess.run(["bash", "-lc", cmd], cwd=sb, capture_output=True,
                           text=True, timeout=180,
                           env={**os.environ, "SANDBOX": sb})
        out = (p.stdout or "")[-1500:] + (("\nERR:" + p.stderr[-800:]) if p.stderr else "")
        return f"exit={p.returncode}\n{out}"
    if name == "write_file":
        tgt = os.path.normpath(os.path.join(sb, args["path"]))
        if not tgt.startswith(os.path.abspath(sb)):
            return "ERROR: path escapes sandbox"
        os.makedirs(os.path.dirname(tgt), exist_ok=True)
        open(tgt, "w", encoding="utf-8").write(args.get("content", ""))
        return f"OK wrote {len(args.get('content',''))} chars"
    return "ERROR: unknown tool"


def run(task, skills_on, outpath, max_steps=None):
    max_steps = max_steps or int(os.environ.get("MAX_STEPS", "10"))
    base, key, model = load_llm()
    os.makedirs(SANDBOX, exist_ok=True)
    fixroot = "./harness/fixtures40"
    for f in task.get("fixtures", []):
        rel = os.path.relpath(f, fixroot) if f.startswith(fixroot) else os.path.basename(f)
        dst = os.path.join(SANDBOX, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(f, dst)
    sp = SYSTEM
    if skills_on:
        sp += "\n\n【可复用技能（历史沉淀）】\n" + "\n\n".join(task.get("skills_text", []))
    msgs = [{"role": "system", "content": sp},
            {"role": "user", "content": task["instruction"]}]
    tin = tout = 0
    t0 = time.time()
    steps = 0
    trace = []
    for steps in range(1, max_steps + 1):
        r = call_llm(base, key, model, msgs, TOOLS)
        u = r.get("usage") or {}
        tin += u.get("prompt_tokens", 0)
        tout += u.get("completion_tokens", 0)
        m = r["choices"][0]["message"]
        tcs = m.get("tool_calls") or []
        msgs.append({"role": "assistant", "content": m.get("content") or "",
                     "tool_calls": tcs} if tcs else
                    {"role": "assistant", "content": m.get("content") or ""})
        if not tcs:
            trace.append({"step": steps, "final": (m.get("content") or "")[:200]})
            break
        for tc in tcs:
            fn = tc["function"]["name"]
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except Exception:
                args = {}
            res = run_tool(fn, args, SANDBOX)
            trace.append({"step": steps, "tool": fn,
                          "arg": str(args)[:200], "res": res[:300]})
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": res})
    res = {"task": task["task_id"], "skills_on": bool(skills_on),
           "steps": steps, "prompt_tokens": tin, "completion_tokens": tout,
           "wall_s": round(time.time() - t0, 1),
           "final": trace[-1].get("final", "") if trace else "",
           "trace": trace}
    json.dump(res, open(outpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    task = json.load(open(sys.argv[1], encoding="utf-8"))
    on = sys.argv[2] == "1"
    r = run(task, on, sys.argv[3])
    print(json.dumps({k: v for k, v in r.items() if k != "trace"}, ensure_ascii=False))
