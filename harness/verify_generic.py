#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用校验器：按 task.json 的 checks 判定 sandbox 里的产物。
用法: python3 verify_generic.py <task.json> <sandbox_dir>
"""
import json, os, sys, glob, csv, io

def jload(p):
    return json.load(open(p, encoding="utf-8"))

def run_checks(checks, sb):
    res = []
    for c in checks:
        t = c["t"]; p = os.path.join(sb, c["path"]) if "path" in c else None
        ok = False; info = ""
        try:
            if t == "exists":
                ok = os.path.exists(p)
            elif t == "text_has":
                ok = os.path.exists(p) and c["text"] in open(p, encoding="utf-8", errors="replace").read()
            elif t == "json_key":
                ok = jload(p)[c["key"]] == c["eq"] or str(jload(p)[c["key"]]) == str(c["eq"])
            elif t == "json_len":
                v = jload(p); ok = len(v) == c["n"]
            elif t == "lines":
                n = sum(1 for l in open(p, encoding="utf-8", errors="replace") if l.strip())
                ok = n == c["n"]; info = f"lines={n}"
            elif t == "csv_rows":
                rows = list(csv.reader(open(p, encoding="utf-8", errors="replace")))
                n = len([r for r in rows if any(x.strip() for x in r)]) - 1
                ok = n == c["n"]; info = f"rows={n}"
            elif t == "csv_has":
                ok = c["text"] in open(p, encoding="utf-8", errors="replace").read()
            elif t == "csv_all_cols":
                rows = list(csv.reader(open(p, encoding="utf-8", errors="replace")))
                ok = all(len(r) == c["n"] for r in rows if any(x.strip() for x in r))
            elif t == "glob_count":
                n = len(glob.glob(os.path.join(sb, c["pattern"]), recursive=True))
                ok = n == c["n"]; info = f"glob={n}"
            elif t in ("pdf_max", "pdf_min", "pdf_is"):
                import fitz
                n = fitz.open(p).page_count
                ok = n <= c["n"] if t == "pdf_max" else (n >= c["n"] if t == "pdf_min" else n == c["n"])
                info = f"pages={n}"
            elif t == "docx_text":
                import docx
                d = docx.Document(p)
                txt = "\n".join(x.text for x in d.paragraphs)
                ok = c["text"] in txt
            elif t == "img_width":
                from PIL import Image
                ok = Image.open(p).size[0] == c["w"]
            else:
                info = "unknown check " + t
        except Exception as e:
            info = f"err {type(e).__name__}: {e}"
        res.append({"check": t, "ok": bool(ok), "info": info})
    return {"ok": all(r["ok"] for r in res), "detail": res}

if __name__ == "__main__":
    task = jload(sys.argv[1])
    print(json.dumps(run_checks(task["checks"], sys.argv[2]), ensure_ascii=False))
