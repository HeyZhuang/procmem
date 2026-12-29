import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.font_manager as fm

for _p in ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
           "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
           "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
    try:
        fm.fontManager.addfont(_p)
    except Exception:
        pass

plt.rcParams.update({
    "font.family": "Noto Serif CJK SC",
    "font.size": 11,
    "axes.edgecolor": "#000000",
    "axes.labelcolor": "#000000",
    "text.color": "#000000",
    "xtick.color": "#000000",
    "ytick.color": "#000000",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})
RED = "#c0392b"
BLACK = "#111111"
GREY = "#8a8a8a"

# ---------- Fig 1: lifecycle ----------
fig, ax = plt.subplots(figsize=(10.4, 3.5))
ax.set_xlim(0, 100); ax.set_ylim(0, 34); ax.axis("off")

boxes = [
    ("获取\nacquire", 8, "写为可执行技能"),
    ("检索\nretrieve", 29, "按任务选候选"),
    ("校验\nverify", 50, "调用前健康检查"),
    ("修补\nrepair", 71, "局部改写恢复"),
    ("退役\nretire", 91, "移出活跃库·留档"),
]
for name, x, sub in boxes:
    hl = name.startswith("校验") or name.startswith("退役")
    b = FancyBboxPatch((x - 8.5, 15), 17, 11, boxstyle="round,pad=0.35,rounding_size=1.2",
                       linewidth=1.6, edgecolor=RED if hl else BLACK,
                       facecolor="#fdf3f1" if hl else "white", zorder=3)
    ax.add_patch(b)
    ax.text(x, 22.2, name, ha="center", va="center", fontsize=11.5, fontweight="bold",
            color=RED if hl else BLACK)
    ax.text(x, 17.6, sub, ha="center", va="center", fontsize=8.6, color=GREY)

for x0, x1 in [(16.8, 20.2), (37.8, 41.2), (58.8, 62.2), (79.8, 82.3)]:
    ax.add_patch(FancyArrowPatch((x0, 20.5), (x1, 20.5), arrowstyle="-|>", mutation_scale=14,
                                 linewidth=1.4, color=BLACK))

# feedback arrows
ax.add_patch(FancyArrowPatch((50, 14.4), (71, 14.4), arrowstyle="-|>", mutation_scale=13,
                             linewidth=1.3, color=RED, connectionstyle="arc3,rad=-0.28"))
ax.text(60.5, 8.6, "失效 → 修补（检测延迟 = 被调用的次数）", ha="center", fontsize=9, color=RED)
ax.add_patch(FancyArrowPatch((50, 26.6), (30, 26.6), arrowstyle="-|>", mutation_scale=13,
                             linewidth=1.3, color=GREEN if (GREEN := "#2e7d32") else GREEN,
                             connectionstyle="arc3,rad=0.28"))
ax.text(40, 31.2, "唯一改动：verify 前置于 retrieve / 调用之前", ha="center", fontsize=9.2, color=GREEN)
ax.text(50, 2.2, "生命周期五态：校验与退役被提升为一等状态，退役不删除而归档",
        ha="center", fontsize=9, color=GREY)
fig.tight_layout(pad=0.4)
fig.savefig("/root/research/procmem/figs/fig1_lifecycle.png", dpi=220)
plt.close(fig)

# ---------- Fig 2: E1 ----------
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
ax = axes[0]
x = [0, 1]
vals = [95.8, 94.2]
err = [[95.8 - 90.6, 94.2 - 88.4], [98.2 - 95.8, 97.1 - 94.2]]
ax.bar(x, vals, width=0.5, color=["white", "#f4d9d4"], edgecolor=[BLACK, RED], linewidth=1.6,
       yerr=err, capsize=5, error_kw=dict(ecolor=GREY, lw=1.2))
for i, v in enumerate(vals):
    ax.text(x[i], v + 3.6, f"{v}%", ha="center", fontsize=13, fontweight="bold",
            color=RED if i else BLACK)
ax.set_xticks(x); ax.set_xticklabels(["无注入", "注入 BM25 top-1"], fontsize=10.5)
ax.set_ylim(80, 104); ax.set_ylabel("成功率（95% Wilson CI）", fontsize=10)
ax.set_title("成功率无显著差异（区间重叠）", fontsize=11, pad=8)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1]
vals = [9338, 13935]
ax.bar(x, vals, width=0.5, color=["white", "#f4d9d4"], edgecolor=[BLACK, RED], linewidth=1.6)
for i, v in enumerate(vals):
    ax.text(x[i], v + 500, f"{v:,}", ha="center", fontsize=12, fontweight="bold",
            color=RED if i else BLACK)
ax.set_xticks(x); ax.set_xticklabels(["无注入", "注入 BM25 top-1"], fontsize=10.5)
ax.set_ylim(0, 17500); ax.set_ylabel("平均 prompt 词元 / 任务", fontsize=10)
ax.set_title("词元 +49%：代价是确定的", fontsize=11, pad=8, color=RED)
ax.annotate("+49%", xy=(1, 13935), xytext=(0.52, 16200), fontsize=13, color=RED,
            fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)

fig.text(0.5, 0.015, "E1：40 任务 × 2 条件 × 3 重复 = 240 次真实运行（283 万 token）",
         ha="center", fontsize=9, color=GREY)
fig.tight_layout(rect=[0, 0.05, 1, 1], pad=0.8)
fig.savefig("/root/research/procmem/figs/fig2_e1.png", dpi=220)
plt.close(fig)

# ---------- Fig 3: E2 ----------
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
strats = ["无校验", "事后校验", "事前健康检查"]
xs = [0, 1, 2]

ax = axes[0]
lat = [1.0, 1.0, 0.4]
undet = [40, 0, 0]
ax.bar(xs, undet, width=0.5, color=["#f4d9d4", "#f7f7f7", "#f7f7f7"],
       edgecolor=[RED, BLACK, BLACK], linewidth=1.5)
for i, v in enumerate(undet):
    ax.text(xs[i], v + 2.2, f"{v}%", ha="center", fontsize=12, fontweight="bold",
            color=RED if v else BLACK)
ax.set_xticks(xs); ax.set_xticklabels(strats, fontsize=10)
ax.set_ylim(0, 52); ax.set_ylabel("静默失效未被发现的比例", fontsize=10)
ax.set_title("只看报错：40% 的失效永不被发现", fontsize=11, pad=8, color=RED)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1]
ax.bar(xs, lat, width=0.5, color=["white", "white", "#f4d9d4"],
       edgecolor=[BLACK, BLACK, RED], linewidth=1.5)
for i, v in enumerate(lat):
    ax.text(xs[i], v + 0.035, f"{v:g}", ha="center", fontsize=12, fontweight="bold",
            color=RED if v < 1 else BLACK)
ax.set_xticks(xs); ax.set_xticklabels(strats, fontsize=10)
ax.set_yticks([0, 0.5, 1.0]); ax.set_ylim(0, 1.3)
ax.set_ylabel("失效检测延迟（调用次数）", fontsize=10)
ax.set_title("前置健康检查：环境类失效延迟 → 0", fontsize=11, pad=8, color=RED)
ax.spines[["top", "right"]].set_visible(False)

fig.text(0.5, 0.015, "E2：5 技能 × 5 类故障 × 3 策略 × 40 次机制仿真（崩溃型症状直报，静默型靠断言）",
         ha="center", fontsize=9, color=GREY)
fig.tight_layout(rect=[0, 0.05, 1, 1], pad=0.8)
fig.savefig("/root/research/procmem/figs/fig3_e2.png", dpi=220)
plt.close(fig)
print("ok")
