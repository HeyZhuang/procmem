#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BM25 技能检索（ASCII 词 + 中文二元组），返回 top-k；分数 ≤0 视为「无适用技能」。
用法: python3 bm25.py "任务指令" [k]
"""
import os, re, glob, math, sys, collections, json

ROOT = os.environ.get("SKILL_ROOT", "./skills")
TOK = re.compile(r"[A-Za-z][A-Za-z0-9_\-\.]{1,}|[\u4e00-\u9fff]")

def tokenize(s):
    out = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9_\-\.]*", s)]
    cjk = re.findall(r"[\u4e00-\u9fff]+", s)
    for seg in cjk:
        if len(seg) == 1:
            out.append(seg)
        else:
            out += [seg[i:i + 2] for i in range(len(seg) - 1)]
    return out

def load_docs():
    docs = []
    for f in sorted(glob.glob(os.path.join(ROOT, "**", "SKILL.md"), recursive=True)):
        if "/.archive/" in f:
            continue
        txt = open(f, encoding="utf-8", errors="replace").read()
        name = os.path.basename(os.path.dirname(f))
        m = re.search(r"^description:\s*(.+)$", txt[:1500], re.M)
        desc = m.group(1) if m else ""
        docs.append({"name": name, "text": txt, "desc": desc, "path": f})
    return docs

class BM25:
    def __init__(self, docs, field_weight=None):
        self.docs = docs
        self.corpus = []
        for d in docs:
            # 名字与描述加权重复，提高命中的判别力
            body = d["text"][:6000]
            self.corpus.append(tokenize(d["name"] + " " + d["name"] + " " + d["desc"] + " " + body))
        self.N = len(self.corpus)
        self.avgdl = sum(len(c) for c in self.corpus) / max(1, self.N)
        self.df = collections.Counter()
        for c in self.corpus:
            for w in set(c):
                self.df[w] += 1
        self.tf = [collections.Counter(c) for c in self.corpus]
        self.dl = [len(c) for c in self.corpus]

    def idf(self, w):
        n = self.df.get(w, 0)
        return math.log((self.N - n + 0.5) / (n + 0.5) + 1)

    def search(self, q, k=1, b=0.75, k1=1.5):
        qs = tokenize(q)
        scores = []
        for i in range(self.N):
            s = 0.0
            for w in qs:
                f = self.tf[i].get(w, 0)
                if not f:
                    continue
                s += self.idf(w) * (f * (k1 + 1)) / (f + k1 * (1 - b + b * self.dl[i] / self.avgdl))
            scores.append((s, i))
        scores.sort(reverse=True)
        res = []
        for s, i in scores[:k]:
            if s <= 0:
                continue
            d = self.docs[i]
            res.append({"name": d["name"], "score": round(s, 3), "text": d["text"]})
        return res

_INDEX = None
def index():
    global _INDEX
    if _INDEX is None:
        _INDEX = BM25(load_docs())
    return _INDEX

def retrieve(q, k=1):
    return index().search(q, k)

if __name__ == "__main__":
    q = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    for r in retrieve(q, k):
        print(round(r["score"], 2), r["name"])
