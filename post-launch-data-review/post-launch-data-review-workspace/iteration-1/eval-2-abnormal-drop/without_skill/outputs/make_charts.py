# -*- coding: utf-8 -*-
"""生成复盘报告图表（遵循 dataviz 规范：单轴、固定分类色、克制标注）。"""
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# ---- 字体与主题 ----
plt.rcParams["font.sans-serif"] = ["Hiragino Sans GB", "STHeiti", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

INK_PRI, INK_SEC, INK_MUT = "#0b0b0b", "#52514e", "#898781"
GRID, BASELINE = "#e1e0d9", "#c3c2b7"
SURFACE = "#fcfcfb"
S1, S2, S3, S4 = "#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7"   # 分类色 蓝/橙/青/紫
WARN_BAND = "#fab219"   # 状态色 warning，用于广告在线区间
CRIT = "#d03b3b"        # 状态色 critical，用于损失

# ---- 数据 ----
CSV_PATH = "/Users/linshuhang/Desktop/AI coding/PM skills/post-launch-data-review/post-launch-data-review-workspace/iteration-1/eval-2-abnormal-drop/inputs/checkin_data.csv"
rows = []
with open(CSV_PATH, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows.append({
            "label": r["date"],
            "dow": ["六", "日", "一", "二", "三", "四", "五", "六", "日", "一"][len(rows)],
            "uv": int(r["sign_page_uv"]),
            "cr": float(r["sign_cr_pct"]),
            "success": int(r["success_signins"]),
            "new": int(r["new_checkin_users"]),
            "ret": float(r["next_day_signin_retention_pct"]),
        })

OUT = "/Users/linshuhang/Desktop/AI coding/PM skills/post-launch-data-review/post-launch-data-review-workspace/iteration-1/eval-2-abnormal-drop/without_skill/outputs"
x = np.arange(len(rows))
cr_base = np.mean([r["cr"] for r in rows[:4]])
ret_base = np.mean([r["ret"] for r in rows[:4]])
exp = [r["uv"] * cr_base / 100 for r in rows]
gap = [e - r["success"] for e, r in zip(exp, rows)]

def style_ax(ax, ylabel, ymax=None):
    ax.set_facecolor(SURFACE)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(BASELINE)
    ax.tick_params(colors=INK_MUT, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel, color=INK_SEC, fontsize=9.5)
    if ymax:
        ax.set_ylim(0, ymax)
    ax.tick_params(axis="x", which="both", length=0)

def ad_band(ax):
    ax.axvspan(3.5, 5.5, color=WARN_BAND, alpha=0.16, zorder=0)

def xlabels(ax):
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r['label']}\n{r['dow']}" for r in rows], color=INK_MUT, fontsize=8.5)

# ================= 图 1：核心指标小倍数 =================
fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.6), sharex=True,
                         facecolor=SURFACE, dpi=160)
fig.subplots_adjust(hspace=0.32, wspace=0.22, left=0.075, right=0.97, top=0.9, bottom=0.08)
fig.text(0.5, 0.965, "签到核心指标日趋势（8/1-8/10）", ha="center", fontsize=14,
         color=INK_PRI, weight="bold")
fig.text(0.5, 0.935, "浅黄区间 = 开屏广告在线（8/5-8/6）", ha="center", fontsize=10,
         color=INK_SEC)

# A 转化率
ax = axes[0][0]
ad_band(ax)
style_ax(ax, "转化率 %", ymax=60)
ax.plot(x, [r["cr"] for r in rows], color=S1, lw=2, marker="o",
        markersize=5, markerfacecolor=SURFACE, markeredgewidth=1.5, zorder=3)
ax.axhline(cr_base, color=INK_MUT, lw=1, ls="--", zorder=2)
ax.text(0.0, cr_base + 1.2, f"基线均值 {cr_base:.1f}%", color=INK_MUT, fontsize=8.5)
for i, key in [(3, "44.7"), (4, "20.2"), (5, "22.5"), (6, "38.2"), (8, "45.2")]:
    ax.annotate(key, (i, rows[i]["cr"] + 2.6), ha="center", color=INK_PRI, fontsize=9)
ax.set_title("签到页转化率", color=INK_PRI, fontsize=11, loc="left", pad=6)

# B 成功签到数 + 预期线
ax = axes[0][1]
ad_band(ax)
style_ax(ax, "成功签到数")
ax.bar(x, [r["success"] for r in rows], width=0.6, color=S2, zorder=3)
ax.plot(x, exp, color=INK_MUT, lw=1.2, ls="--", zorder=4,
        label="按基线转化率外推")
for i, key in [(3, "39,523"), (4, "17,740"), (5, "16,792"), (8, "36,258")]:
    ax.annotate(key, (i, rows[i]["success"] + 1400), ha="center", color=INK_PRI, fontsize=9)
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
ax.set_title("每日成功签到数", color=INK_PRI, fontsize=11, loc="left", pad=6)

# C 签到页 UV 与新增签到用户
ax = axes[1][0]
ad_band(ax)
style_ax(ax, "用户数")
w = 0.38
ax.bar(x - w / 2, [r["uv"] for r in rows], width=w, color=INK_MUT, zorder=3,
       label="签到页 UV")
ax.bar(x + w / 2, [r["new"] for r in rows], width=w, color=S3, zorder=3,
       label="新增签到用户")
for i, key in [(3, "88,419"), (4, "87,821"), (4.35, "36,528")]:
    if isinstance(i, float):
        ax.annotate(key, (i, rows[4]["new"] + 2000), ha="center", color=INK_PRI, fontsize=9)
    else:
        ax.annotate(key, (i, rows[i]["uv"] + 2200), ha="center", color=INK_PRI, fontsize=9)
ax.annotate("UV 持平（-0.7%）\n新增 +41%", (4, 57000), ha="center", color=INK_SEC, fontsize=8.5)
ax.legend(frameon=False, fontsize=8.5, loc="upper right", ncol=2)
ax.set_title("签到页 UV 与新增签到用户", color=INK_PRI, fontsize=11, loc="left", pad=6)

# D 次日留存
ax = axes[1][1]
ad_band(ax)
style_ax(ax, "次日签到留存 %")
ax.axhline(ret_base, color=INK_MUT, lw=1, ls="--", zorder=2)
ax.text(0.0, ret_base + 1.0, f"基线均值 {ret_base:.1f}%", color=INK_MUT, fontsize=8.5)
ax.plot(x, [r["ret"] for r in rows], color=S4, lw=2, marker="o",
        markersize=5, markerfacecolor=SURFACE, markeredgewidth=1.5, zorder=3)
for i, key in [(4, "59.0"), (5, "65.6")]:
    ax.annotate(key, (i, rows[i]["ret"] - 2.6), ha="center", color=INK_PRI, fontsize=9)
ax.set_ylim(50, 72)
ax.set_title("签到用户次日留存", color=INK_PRI, fontsize=11, loc="left", pad=6)
ax.text(4.05, 53.5, "异常期留存未恶化", color=INK_SEC, fontsize=8.5)

for a in axes.flat:
    xlabels(a)
fig.savefig(f"{OUT}/chart1_trends.png", facecolor=SURFACE)
plt.close(fig)

# ================= 图 2：成功签到缺口 =================
fig, ax = plt.subplots(figsize=(12.6, 8.6), facecolor=SURFACE, dpi=160)
fig.subplots_adjust(left=0.075, right=0.97, top=0.68, bottom=0.28)
fig.text(0.5, 0.95, "每日成功签到缺口（预期 - 实际）", ha="center", fontsize=13,
         color=INK_PRI, weight="bold")
fig.text(0.5, 0.9, "预期 = 当日 UV x 基线转化率 46.1%；浅黄区间 = 开屏广告在线（8/5-8/6）",
         ha="center", fontsize=9.5, color=INK_SEC)
fig.text(0.5, 0.045, "8/5-8/8 累计少签到 51,894 次，其中 8/5-8/6 两个异常日占 40,358 次（78%）",
         ha="center", fontsize=10, color=CRIT)

ax.axvspan(3.5, 5.5, color=WARN_BAND, alpha=0.16, zorder=0)
ax.axhline(0, color=BASELINE, lw=1, zorder=2)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    ax.spines[s].set_color(BASELINE)
ax.tick_params(colors=INK_MUT, labelsize=9)
ax.yaxis.grid(True, color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
ax.set_facecolor(SURFACE)
ax.set_ylabel("缺口（次）", color=INK_SEC, fontsize=9.5)

colors = [CRIT if g < 0 else INK_MUT for g in gap]
bars = ax.bar(x, gap, width=0.6, color=colors, zorder=3)
def fmt_g(g):
    return f"{g:+,.0f}".replace("−", "-")

for i, g in enumerate(gap):
    if g < -3000:
        ax.annotate(fmt_g(g), (i, g - 1800), ha="center", color=CRIT, fontsize=9.5)
    else:
        ax.annotate(fmt_g(g), (i, g + 1500), ha="center", color=INK_MUT, fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels([f"{r['label']}\n{r['dow']}" for r in rows], color=INK_MUT, fontsize=8.5)
ax.tick_params(axis="x", which="both", length=0)
ax.text(4.3, 24500, "缺口最大两日", color=CRIT, fontsize=9)
fig.savefig(f"{OUT}/chart2_lost_signins.png", facecolor=SURFACE)
plt.close(fig)

print("charts saved")
