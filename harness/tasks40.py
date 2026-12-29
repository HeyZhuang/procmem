#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 任务集：40 条「模板化重建」的自包含任务（fixture + 指令 + 自动校验 + 金标技能）。
产出: tasks40/T*.json
"""
import json, os, csv, io, random, zipfile

H = "./harness"
FIX = os.path.join(H, "fixtures40")
TD = os.path.join(H, "tasks40")
os.makedirs(FIX, exist_ok=True); os.makedirs(TD, exist_ok=True)
random.seed(7)

def w(name, text):
    p = os.path.join(FIX, name)
    open(p, "w", encoding="utf-8").write(text)
    return p

def pdf(name, pages, title="Report"):
    import fitz
    p = os.path.join(FIX, name); doc = fitz.open()
    for i in range(1, pages + 1):
        pg = doc.new_page(); pg.insert_text((72, 90), f"{title} - Page {i}", fontsize=20)
        pg.insert_text((72, 130), f"Chapter {i} Introduction", fontsize=12)
        pg.insert_text((72, 160), "Chapter %d Method" % (i + 1), fontsize=12)
    doc.save(p); doc.close(); return p

def png(name, size=(200, 120), color=(200, 40, 40)):
    from PIL import Image
    p = os.path.join(FIX, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.new("RGB", size, color).save(p); return p

def mk(name, text):
    p = os.path.join(FIX, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text); return p

T = []
def add(tid, fam, instr, gold, fixtures, checks):
    T.append({"task_id": tid, "family": fam, "instruction": instr, "gold_skill": gold,
              "fixtures": [f for f in fixtures if f], "checks": checks})

# ---------- A. PDF / 文档 ----------
add("T01", "A", "读取 report.pdf，把所有页的文字抽取出来写到 out/extract.txt（纯文本，保留段落换行）。",
    "ocr-and-documents", [pdf("report_a.pdf", 4)], [{"t": "text_has", "path": "out/extract.txt", "text": "Page 4"}])
add("T02", "A", "统计 report.pdf 的页数和总字符数（去空白），写到 out/stats.json，键：pages、chars。",
    "ocr-and-documents", [pdf("report_b.pdf", 3, "Doc")],
    [{"t": "json_key", "path": "out/stats.json", "key": "pages", "eq": 3}])
add("T03", "A", "把 report_c.pdf 每一页渲染成 PNG 到 out/（page-1.png…），并写 out/manifest.json 数组，每项含 page、file、width、height。",
    None, [pdf("report_c.pdf", 3)],
    [{"t": "glob_count", "pattern": "out/page-*.png", "n": 3}, {"t": "exists", "path": "out/manifest.json"}])
add("T04", "A", "从 outline.pdf 里抽出所有以 Chapter 开头的行（章节标题），按出现顺序写成 out/outline.md 的 markdown 列表（每行以「- 」开头）。",
    "mindmap-pdf-extract", [pdf("outline.pdf", 2)],
    [{"t": "text_has", "path": "out/outline.md", "text": "Chapter 1"}, {"t": "text_has", "path": "out/outline.md", "text": "- "}])
add("T05", "A", "把 notes_a.md 排成 A4 PDF：out/notes.pdf，标题黑底白字横栏、正文黑字、粗体词用红色 #c0392b，页数≤2。",
    None, [w("notes_a.md", "# 结论\n\n## 三条\n\n第一条：**技能会静默失效**。\n\n第二条：**检测延迟**是关键指标。\n\n第三条：**退役**也是生命周期。\n")],
    [{"t": "exists", "path": "out/notes.pdf"}, {"t": "pdf_max", "path": "out/notes.pdf", "n": 2}])
add("T06", "A", "用 python-docx 生成 out/notice.docx：标题「关于开展 2027 年春季自查的通知」，正文两段、中文字体宋体、首行缩进 2 字符。",
    "chinese-office-docx", [mk("src/notice_src.txt", "关于开展 2027 年春季自查的通知\n各部门请于 3 月 1 日前完成自查并提交报告。\n自查范围包括数据、权限与备份。\n")],
    [{"t": "exists", "path": "out/notice.docx"}, {"t": "docx_text", "path": "out/notice.docx", "text": "自查"}])
add("T07", "A", "把 part1.pdf、part2.pdf、part3.pdf 合并成 out/merged.pdf，保持原顺序，并在末尾追加一页写有「Appendix」的页。",
    "document-toolkit", [pdf("part1.pdf", 2), pdf("part2.pdf", 1), pdf("part3.pdf", 2)],
    [{"t": "exists", "path": "out/merged.pdf"}, {"t": "pdf_min", "path": "out/merged.pdf", "n": 5}])
add("T08", "A", "把 big.pdf 的第 2 页单独抽出来存为 out/page2.pdf（只含这一页）。",
    "document-toolkit", [pdf("big.pdf", 5)],
    [{"t": "exists", "path": "out/page2.pdf"}, {"t": "pdf_is", "path": "out/page2.pdf", "n": 1}])

# ---------- B. 表格 / 数据 ----------
sales = "id,region,product,qty,price\n" + "\n".join(
    f"{i},{random.choice(['华北','华东','华南'])},{random.choice(['A','B','C'])},{random.randint(1,50)},{random.randint(10,99)}"
    for i in range(1, 41))
add("T09", "B", "对 sales.csv 按 region 汇总 qty 合计，写 out/summary.csv（列：region,total_qty，按 total_qty 降序）。",
    None, [w("sales.csv", sales)],
    [{"t": "csv_rows", "path": "out/summary.csv", "n": 3}, {"t": "csv_has", "path": "out/summary.csv", "text": "华北"}])
add("T10", "B", "把 inventory.xlsx 读出来转成 out/inventory.json（数组，每行一个对象，键与表头一致，数值保持数字类型）。",
    None, [os.path.join(FIX, "inventory.xlsx")],
    [{"t": "exists", "path": "out/inventory.json"}, {"t": "json_len", "path": "out/inventory.json", "n": 12}])
add("T11", "B", "把 raw.json 里按 userId 分组的记录展平成 out/flat.jsonl，每行一条，字段：uid、date、amount。",
    None, [w("raw.json", json.dumps({f"u{i}": [{"date": "2026-12-0%d" % (j + 1), "amount": j * 10 + i}
                                         for j in range(3)] for i in range(1, 6)}, ensure_ascii=False))],
    [{"t": "exists", "path": "out/flat.jsonl"}, {"t": "lines", "path": "out/flat.jsonl", "n": 15}])
log = "\n".join(f"2026-12-{d:02d} 12:00:{s:02d} ERROR code={random.choice([500,502,503,404])} path=/api/{random.choice(['chat','order','pay'])}"
                for d in range(1, 21) for s in range(3))
add("T12", "B", "解析 app.log，统计每种 ERROR code 出现次数，写 out/top_errors.json（对象：code→次数，按次数降序）。",
    None, [w("app.log", log)],
    [{"t": "json_len", "path": "out/top_errors.json", "n": 4}])
dup = "name,city\n" + "\n".join(f"{random.choice(['张三','李四','王五'])},{random.choice(['甲市','文水','孝义'])}" for _ in range(30))
add("T13", "B", "对 people.csv 去重（完全重复的行只留一条），写 out/people_dedup.csv 并报告原行数与去重后行数到 out/report.txt。",
    None, [w("people.csv", dup)],
    [{"t": "exists", "path": "out/people_dedup.csv"}, {"t": "text_has", "path": "out/report.txt", "text": "去重"}])
add("T14", "B", "把 orders.csv 与 users.csv 按 uid 左连接，输出 out/joined.csv（列：uid,name,city,amount）。",
    None, [w("orders.csv", "uid,amount\n" + "\n".join(f"{i},{i*7}" for i in range(1, 11))),
           w("users.csv", "uid,name,city\n" + "\n".join(f"{i},用户{i},{'甲市' if i%2 else '乙市'}" for i in range(1, 8)))],
    [{"t": "csv_rows", "path": "out/joined.csv", "n": 10}, {"t": "csv_has", "path": "out/joined.csv", "text": "用户"}] )
add("T15", "B", "统计 scores.json 中每个人各科成绩的平均分，输出 out/avg.json（键：人名→平均分，保留两位小数）。",
    None, [w("scores.json", json.dumps({"张三": {"math": 90, "os": 82}, "李四": {"math": 76, "os": 88},
                                        "王五": {"math": 66, "os": 70}}, ensure_ascii=False))],
    [{"t": "json_key", "path": "out/avg.json", "key": "张三", "eq": 86.0}])
add("T16", "B", "把 kv.csv 导入 sandbox 里的 sqlite 库 out/data.db 的 items 表（列 id,name,qty），再查询 qty>10 的记录写到 out/q.txt。",
    None, [w("kv.csv", "id,name,qty\n" + "\n".join(f"{i},item{i},{(i*13)%30}" for i in range(1, 21)))],
    [{"t": "exists", "path": "out/data.db"}, {"t": "exists", "path": "out/q.txt"}])

# ---------- C. 文本 / 清洗 ----------
add("T17", "C", "清理 dirty.md：去掉多余空行（连续空行压成一个）、统一标题为 ATX 风格，写 out/clean.md。",
    None, [w("dirty.md", "# 标题\n\n\n\n正文一\n\n\n\n\n## 小节\n\n正文二\n\n\n")],
    [{"t": "exists", "path": "out/clean.md"}, {"t": "text_has", "path": "out/clean.md", "text": "## 小节"}])
add("T18", "C", "对 prose.txt 做中文与英文/数字之间的空格规范化（中英混排加空格），写 out/prose_fix.txt。",
    None, [w("prose.txt", "我们用Python做数据处理,然后用Numpy算均值,得到2.5倍提升,再写1000行代码验证。\n")],
    [{"t": "text_has", "path": "out/prose_fix.txt", "text": "用 Python"}])
add("T19", "C", "从 links.txt 中抽出所有 http/https 链接，去重后按首次出现顺序写 out/links.txt（每行一个）。",
    None, [w("links.txt", "见 https://a.example.com/x 和 http://b.example.org/y\n重复 https://a.example.com/x\n再一个 https://c.example.net/z?q=1\n")],
    [{"t": "lines", "path": "out/links.txt", "n": 3}])
add("T20", "C", "把 big.txt 按每 200 行切成若干文件 out/part-01.txt、out/part-02.txt…（按行切，不丢行）。",
    None, [w("big.txt", "\n".join(f"line {i}" for i in range(1, 651)))],
    [{"t": "glob_count", "pattern": "out/part-*.txt", "n": 4}])
add("T21", "C", "统计 book.txt 中汉字字频，取前 10 名写 out/freq.json（键：字→次数，降序，去掉标点）。",
    None, [w("book.txt", ("数据。系统！技能，记忆？\n" * 40) + ("方案：流程、要点.\n" * 30))],
    [{"t": "json_len", "path": "out/freq.json", "n": 10}])
add("T22", "C", "给 items.csv 生成数据字典 out/dict.md：每列一行，说明列名、类型、样本值、缺失数。",
    None, [w("items.csv", "id,name,price,stock\n1,桌子,199.5,3\n2,椅子,,7\n3,台灯,89,0\n")],
    [{"t": "text_has", "path": "out/dict.md", "text": "price"}, {"t": "text_has", "path": "out/dict.md", "text": "缺失"}])
add("T23", "C", "broken.csv 里有未加引号的逗号导致列数错乱，请修好并输出 out/fixed.csv（保证每行 3 列：id,desc,amount）。",
    None, [w("broken.csv", "id,desc,amount\n1,红色,10\n2,红色,蓝色,20\n3,绿色,30\n")],
    [{"t": "exists", "path": "out/fixed.csv"}, {"t": "csv_all_cols", "path": "out/fixed.csv", "n": 3}])
add("T24", "C", "把 long.txt 的每一段截断到 80 字以内（超长的在 80 字处截断并以「…」结尾），写 out/short.txt。",
    None, [w("long.txt", "短句一。\n" + "这是一个非常长的段落" * 30 + "。\n短句二。\n")],
    [{"t": "text_has", "path": "out/short.txt", "text": "…"}])

# ---------- D. 系统 / 脚本 ----------
add("T25", "D", "把 files/ 下所有 .log 文件批量重命名为 .log.bak（用脚本做，别手工改），写 out/renamed.txt 记录改了多少个。",
    None, [mk("files/a.log", "x"), mk("files/b.log", "y"), mk("files/c.txt", "z")],
    [{"t": "glob_count", "pattern": "files/*.log.bak", "n": 2}, {"t": "text_has", "path": "out/renamed.txt", "text": "2"}])
add("T26", "D", "找出 sandbox 里占用空间最大的 3 个文件，写入 out/biggest.txt（每行：路径 空格 字节数，降序）。",
    "host-disk-cleanup", [mk("data/big1.bin", "x" * 20000), mk("data/big2.bin", "x" * 9000),
                          mk("data/small.bin", "x" * 300)],
    [{"t": "exists", "path": "out/biggest.txt"}, {"t": "text_has", "path": "out/biggest.txt", "text": "big1"}])
add("T27", "D", "清理 sandbox 下所有 *.tmp 文件，并把释放的字节数写到 out/cleanup.json（键：removed, freed_bytes）。",
    "host-disk-cleanup", [mk("cache/x.tmp", "a" * 500), mk("cache/y.tmp", "b" * 700), mk("cache/keep.dat", "k")],
    [{"t": "json_key", "path": "out/cleanup.json", "key": "removed", "eq": 2}, {"t": "glob_count", "pattern": "cache/*.tmp", "n": 0}])
add("T28", "D", "写脚本统计 tree/ 目录下每个子目录的文件数与总字节，输出 out/tree_report.json。",
    None, [mk("tree/a/1.txt", "aaa"), mk("tree/a/2.txt", "aaaa"), mk("tree/b/3.txt", "b")],
    [{"t": "exists", "path": "out/tree_report.json"}, {"t": "text_has", "path": "out/tree_report.json", "text": "a"}])
add("T29", "D", "calc.py 运行报错（列表索引/类型错），请修好后运行，把正确输出（一行数字）写到 out/result.txt。",
    None, [mk("calc.py", "vals=[1,2,3]\nprint('sum:', sum(vals)+int('4'))\nprint(vals[5])\n")],
    [{"t": "text_has", "path": "out/result.txt", "text": "10"}])
add("T30", "D", "写 cfg.json 时用「先写 .tmp 再原子替换」的方式（不能直接覆盖写），最终文件内容为 {\"mode\": \"prod\"}，并写 out/atomic.log 说明用了哪两步。",
    "safe-file-edits", [], [{"t": "json_key", "path": "cfg.json", "key": "mode", "eq": "prod"},
                             {"t": "text_has", "path": "out/atomic.log", "text": "tmp"}])
add("T31", "D", "做一个小微基准：对 200k 个整数求和，起 4 个进程和 4 个线程各跑一次，把两种耗时（毫秒）写进 out/bench.md。",
    "server-concurrency-lab", [], [{"t": "text_has", "path": "out/bench.md", "text": "进程"},
                                   {"t": "text_has", "path": "out/bench.md", "text": "线程"}])
add("T32", "D", "写一个 watchdog 脚本 check.sh：扫描 watch/app.log，若出现 ERROR 则退出码 1，否则 0；并把脚本写到 out/check.sh 且可执行。",
    "hermes-cron-ops", [mk("watch/app.log", "2026-12-29 INFO ok\n2026-12-29 ERROR boom\n")],
    [{"t": "exists", "path": "out/check.sh"}])

# ---------- E. 图像 / 归档 ----------
add("T33", "E", "把 cert1.png、cert2.jpg、cert3.png 三张图各占一页，拼成 A4 PDF out/proof.pdf（每页一张，居中，页数=3）。",
    "a4-evidence-material", [png("cert1.png"), png("cert2.jpg", color=(30, 30, 120)), png("cert3.png", color=(120, 120, 30))],
    [{"t": "exists", "path": "out/proof.pdf"}, {"t": "pdf_is", "path": "out/proof.pdf", "n": 3}])
add("T34", "E", "把 photos/ 下的图片全部等比缩放到宽 800 像素，输出为 JPEG（质量 85）到 out/p1.jpg 和 out/p2.jpg。",
    None, [png("photos/p1.png", (1200, 800)), png("photos/p2.png", (1600, 900))],
    [{"t": "glob_count", "pattern": "out/*", "n": 2}, {"t": "img_width", "path": "out/p1.jpg", "w": 800}])
add("T35", "E", "生成一个 256x256 的功能图标 PNG out/icon.png（深色底 + 金色边框即可），并写 out/icon.html 引用它。",
    "icon-placeholder-fix", [], [{"t": "exists", "path": "out/icon.png"}, {"t": "text_has", "path": "out/icon.html", "text": "icon.png"}])
add("T36", "E", "把 src/ 目录整个打包成 out/src.zip，并写 out/zip_report.txt（文件数、压缩后字节数）。",
    None, [mk("src/a.txt", "aaa"), mk("src/sub/b.txt", "bbb")],
    [{"t": "exists", "path": "out/src.zip"}, {"t": "text_has", "path": "out/zip_report.txt", "text": "文件数"}])
add("T37", "E", "把 archive.zip 解压到 out/unzipped/，并报告解压出的文件总数到 out/count.txt。",
    None, [os.path.join(FIX, "archive.zip")],
    [{"t": "glob_count", "pattern": "out/unzipped/**/*", "n": 3}])
add("T38", "E", "从 cards.csv 生成 Anki 导入文本 out/cards.txt：每行「正面<TAB>背面<TAB>标签」，不要表头。",
    "anki-deck-builder", [w("cards.csv", "front,back,tag\nTCP 三次握手是哪三次,连接建立,网络\n进程与线程区别,资源分配单位 vs 调度单位,os\n")],
    [{"t": "lines", "path": "out/cards.txt", "n": 2}, {"t": "text_has", "path": "out/cards.txt", "text": "\t"}])
add("T39", "E", "把 chat.txt 按日期（YYYY-MM-DD 开头）分组成 markdown：每天一个二级标题，其下按行列出消息，写 out/chat_grouped.md。",
    None, [w("chat.txt", "2026-12-27 小克: hi\n2026-12-27 壮壮: 在吗\n2026-12-28 小克: 在的\n")],
    [{"t": "text_has", "path": "out/chat_grouped.md", "text": "## 2026-12-27"}])
add("T40", "E", "把一个 3000 字的记忆文件 mem.md 压缩成 ≤400 字的摘要文件 out/mem_slim.md，必须保留所有以「★」开头的行。",
    "memory-pruner", [w("mem.md", "\n".join(("★关键约定%d：这条必须保留，非常重要，涉及交付口味与排版规范" % i) for i in range(1, 6))
                              + "\n" + "\n".join("普通记录第%d条，讲一些随手记的东西，可以删掉。" % i for i in range(1, 60)))],
    [{"t": "exists", "path": "out/mem_slim.md"}, {"t": "text_has", "path": "out/mem_slim.md", "text": "★关键约定1"},
     {"t": "text_has", "path": "out/mem_slim.md", "text": "★关键约定5"}])

if __name__ == "__main__":
    # 额外 fixture：xlsx / zip
    p = os.path.join(FIX, "inventory.xlsx")
    if not os.path.exists(p):
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.append(["id", "name", "qty"])
        for i in range(1, 13):
            ws.append([i, f"物品{i}", i * 3])
        wb.save(p)
    zp = os.path.join(FIX, "archive.zip")
    if not os.path.exists(zp):
        with zipfile.ZipFile(zp, "w") as z:
            for n in ("one.txt", "two.txt", "three.txt"):
                z.writestr(n, n * 5)
    for t in T:
        json.dump(t, open(os.path.join(TD, t["task_id"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print("任务数", len(T), "带金标", sum(1 for t in T if t["gold_skill"]))
