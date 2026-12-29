# Aging and Self-Repair of Procedural Memory in a Long-Running LLM Agent

Artifacts for a longitudinal case study on **procedural memory aging** in a personal LLM agent
system that ran for 163 days and accumulated 117 active skills (86 retired, 42% retirement rate).

中文题名：《真实环境下 LLM Agent 程序性记忆的老化与自修复：一份纵向案例研究》

## Claim in one line

Procedural memory (a skill library) does not pay off by default: on 240 controlled runs, injecting
a BM25-retrieved skill changed success rate from **95.8% → 94.2%** (n.s.) while raising prompt
tokens per task by **+49%**; retrieval never abstained (25/25 false injections on tasks with no
applicable skill); and without verification **40%** of injected failures were never detected.

## What is here

| Path | Content |
|---|---|
| `harness/tasks40.py` | Generator for the 40 reconstructed tasks (fixtures + instruction + declarative checks + gold skill label) |
| `harness/tasks40_spec.json` | Task specs with **anonymized** skill ids (`skill_<sha1[:8]>`) |
| `harness/verify_generic.py` | Declarative verifier (files, JSON/CSV fields, PDF page counts, image widths) |
| `harness/bm25.py` | BM25 retriever (ASCII words + CJK bigrams) |
| `harness/agent.py` | Minimal agent loop (OpenAI-compatible `/chat/completions`, sandboxed tools) |
| `harness/run_e1.py` | Experiment driver: `--reps`, `--workers`, `--pattern`, `--tag` |
| `harness/analyze.py` | Wilson CI, paired comparison, retrieval quality |
| `harness/e2_fault.py` | E2 fault-injection mechanism experiment (detection latency, propagation, repair) |
| `harness/results/e1_records.json` | 240 run records (no transcripts; skill ids anonymized) |
| `harness/results/e2_summary.json` | E2 aggregates |
| `paper/preprint_zh.pdf` | Chinese manuscript draft (2-column, journal-style) |
| `paper/draft_zh.md` | Same content in Markdown |
| `results_summary_zh.pdf` | One-page result summary |

## Reproduce

```bash
cd harness
python3 tasks40.py                       # build 40 tasks + fixtures
export SKILL_ROOT=/path/to/your/skills   # directory of <skill>/SKILL.md (not included)
python3 run_e1.py --reps 3 --workers 3 --pattern 'tasks40/T*.json' --tag e1
python3 analyze.py                       # tables: success, Wilson CI, tokens, retrieval
python3 e2_fault.py                      # E2
```

Requires Python 3.11 with `pymupdf`, `Pillow`, `python-docx`, `openpyxl`, plus an
OpenAI-compatible endpoint (configure in `agent.py` via env / config; no keys are shipped).

## What is deliberately not included

- **The skill corpus.** The 117 active skills are personal working memory; the gold/retrieved
  labels are published as salted hashes so that retrieval metrics are reproducible in aggregate
  without exposing personal content.
- **Run transcripts.** Only aggregate metrics per run are released (tokens, steps, success).
- **The original session logs.** They contain private content; tasks were *reconstructed from
  templates*, not replayed. This is stated as a limitation in the paper (0/555 historical
  candidates were replayable).

## Key numbers

- Data: 208 sessions / 122,784 messages / 163 days; 117 active skills, 86 retired; 38 skills with
  `scripts/`, 445 support files, 26 standalone scripts, 6 cron jobs, 424 skill edits, 662 tracebacks.
- E1: 40 tasks × {no skill, BM25 top-1 skill} × 3 repeats = 240 runs, 2.83M tokens total.
  Success 115/120 vs 113/120; prompt tokens 9,338 → 13,935 (+49%); paired: 4 better / 6 worse.
- Retrieval: top-1 hit 7/15 (46.7%) on tasks with a gold skill; 25/25 injections on tasks without.
- E2: no verification → 40% undetected, 2.0 steps of error propagation, 47.7% final success;
  post-hoc verification → 0% undetected, 73.9%; pre-use health check → detection latency 0.4 calls
  (0 for path/dependency/interface faults).

## Citation

```bibtex
@misc{chen2026procmem,
  title = {Aging and Self-Repair of Procedural Memory in a Long-Running LLM Agent: A Longitudinal Case Study},
  author = {Chen, Kaizhuang},
  year = {2026},
  note = {preprint, in preparation}
}
```

## License

Code: MIT (see `LICENSE`). Aggregated result records: CC BY 4.0.
