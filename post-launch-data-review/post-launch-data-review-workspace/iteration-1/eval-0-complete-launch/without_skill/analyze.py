# -*- coding: utf-8 -*-
"""新人券上线数据复盘：统计分析 + 图表生成"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyArrowPatch
import pandas as pd
import numpy as np
from scipy import stats

plt.rcParams["font.sans-serif"] = ["Hiragino Sans GB", "PingFang HK", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

BASE = "/Users/linshuhang/Desktop/AI coding/PM skills/post-launch-data-review/post-launch-data-review-workspace/iteration-1/eval-0-complete-launch"
OUT = BASE + "/without_skill/outputs"

df = pd.read_csv(BASE + "/inputs/new_user_data.csv")
df["date"] = pd.to_datetime("2024/" + df["date"], format="%Y/%m/%d")
df = df.sort_values("date").reset_index(drop=True)

def phase(d):
    if d <= pd.Timestamp("2024-06-30"):
        return "baseline"
    if d <= pd.Timestamp("2024-07-07"):
        return "launch"
    return "promo"

df["phase"] = df["date"].apply(phase)

stats_all = {}
for name, key in [("基线期\n(6/17-6/30)", "baseline"), ("上线后·促销前\n(7/1-7/7)", "launch"), ("暑期大促期\n(7/8-7/14)", "promo")]:
    sub = df[df["phase"] == key]
    s = sub[["new_users", "first_order_cr_pct", "next_day_retention_pct", "new_user_gmv_wan"]].mean()
    stats_all[key] = s
    print(f"== {name} (n={len(sub)}天) ==")
    print(f"  新客数日均 {s['new_users']:.0f} | 首单转化率 {s['first_order_cr_pct']:.2f}% | 次日留存 {s['next_day_retention_pct']:.2f}% | 新客GMV日均 {s['new_user_gmv_wan']:.1f}万元")
    print(f"  转化率范围 {sub['first_order_cr_pct'].min():.1f}-{sub['first_order_cr_pct'].max():.1f} | 留存范围 {sub['next_day_retention_pct'].min():.1f}-{sub['next_day_retention_pct'].max():.1f}")

# 上线后整体（7/1-7/14，混合大促）
post = df[df["phase"].isin(["launch", "promo"])]
print("\n== 上线后整体 (7/1-7/14, n=14天) ==")
for c in ["new_users", "first_order_cr_pct", "next_day_retention_pct", "new_user_gmv_wan"]:
    print(f"  {c}: 均值 {post[c].mean():.2f} (基线 {df[df['phase']=='baseline'][c].mean():.2f})")

# t 检验（每日指标作为样本）
for c, label, target, base_t in [("first_order_cr_pct", "首单转化率", 8.0, 4.1), ("next_day_retention_pct", "次日留存", 35.0, 30.0)]:
    base = df[df["phase"] == "baseline"][c]
    la = df[df["phase"] == "launch"][c]  # 促销前，纯净归因
    t_stat, p = stats.ttest_ind(la, base)
    lift = (la.mean() - base.mean()) / base.mean() * 100
    print(f"\nH检验 {label}: 基线 {base.mean():.2f} -> 促销前 {la.mean():.2f}, 提升 {lift:+.1f}%, t={t_stat:.2f}, p={p:.4f}, 目标 {target}, 达成率 {la.mean()/target*100:.0f}%")

# 单日对比上线前最后一个基线日
last_base = df[df["phase"] == "baseline"].iloc[-1]
print(f"\n6/30(上线前最后一天): 转化率 {last_base['first_order_cr_pct']}, 留存 {last_base['next_day_retention_pct']}")
first_la = df[df["phase"] == "launch"].iloc[0]
print(f"7/1(上线首日): 转化率 {first_la['first_order_cr_pct']}, 留存 {first_la['next_day_retention_pct']}")

# 大促期 vs 促销前
promo = df[df["phase"] == "promo"]
la = df[df["phase"] == "launch"]
for c in ["new_users", "first_order_cr_pct", "next_day_retention_pct", "new_user_gmv_wan"]:
    print(f"大促vs促销前 {c}: {promo[c].mean():.2f} vs {la[c].mean():.2f}")

# 人均 GMV 估算（转化率*留存无法直接算 GMV/人，直接用 GMV/新客）
base_gmv_per = df[df["phase"]=="baseline"]["new_user_gmv_wan"].sum()*10000 / df[df["phase"]=="baseline"]["new_users"].sum()
la_gmv_per = df[df["phase"]=="launch"]["new_user_gmv_wan"].sum()*10000 / df[df["phase"]=="launch"]["new_users"].sum()
promo_gmv_per = df[df["phase"]=="promo"]["new_user_gmv_wan"].sum()*10000 / df[df["phase"]=="promo"]["new_users"].sum()
print(f"\n新客人均GMV(元): 基线 {base_gmv_per:.1f} | 促销前 {la_gmv_per:.1f} | 大促期 {promo_gmv_per:.1f}")

# H3 说明：次月复购需要 7 月注册用户在 8 月的数据，窗口外
print("\nH3 次月复购率: 数据窗口截至 7/14，7月新客的次月(8月)复购数据不可用 -> 无法验证")

# ============ 图表 ============
LAUNCH = pd.Timestamp("2024-07-01")
PROMO_START = pd.Timestamp("2024-07-08")
DATES = df["date"]

# ---- 图1：双轴：转化率 + 留存 ----
fig, ax1 = plt.subplots(figsize=(11, 5.2))
ax1.plot(DATES, df["first_order_cr_pct"], color="#d62728", marker="o", ms=4, lw=2, label="新客首单转化率 (%)")
ax1.axhline(4.1, color="#d62728", ls="--", lw=1, alpha=0.5)
ax1.text(DATES.iloc[1], 4.25, "基线均值 4.1%", color="#d62728", fontsize=9)
ax1.axhline(8.0, color="#d62728", ls=":", lw=1, alpha=0.6)
ax1.text(DATES.iloc[1], 8.05, "目标 8%", color="#d62728", fontsize=9)
ax1.set_ylabel("首单转化率 (%)", color="#d62728")
ax1.set_ylim(2, 10.5)
ax1.tick_params(axis="y", labelcolor="#d62728")

ax2 = ax1.twinx()
ax2.plot(DATES, df["next_day_retention_pct"], color="#1f77b4", marker="s", ms=4, lw=2, label="新客次日留存 (%)")
ax2.axhline(30.0, color="#1f77b4", ls="--", lw=1, alpha=0.5)
ax2.text(DATES.iloc[1], 30.25, "基线均值 30%", color="#1f77b4", fontsize=9)
ax2.axhline(35.0, color="#1f77b4", ls=":", lw=1, alpha=0.6)
ax2.text(DATES.iloc[1], 35.05, "目标 35%", color="#1f77b4", fontsize=9)
ax2.set_ylabel("次日留存 (%)", color="#1f77b4")
ax2.set_ylim(20, 40)
ax2.tick_params(axis="y", labelcolor="#1f77b4")

ax1.axvline(LAUNCH, color="gray", ls="-", lw=1.2)
ax1.text(LAUNCH, 2.3, "7/1 新人券全量上线", rotation=0, fontsize=9, ha="left", color="gray")
ax1.axvspan(PROMO_START, DATES.max(), color="#ffd54f", alpha=0.18)
ax1.text(PROMO_START + pd.Timedelta(days=0.3), 2.6, "暑期大促期 7/8-7/14", fontsize=9, color="#b8860b")

ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
ax1.set_xlabel("日期")
ax1.set_title("新客首单转化率与次日留存日度趋势（6/17-7/14）", fontsize=13)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="lower right", fontsize=9, framealpha=0.9)
fig.tight_layout()
fig.savefig(f"{OUT}/chart_trend_cr_retention.png", bbox_inches="tight")
plt.close(fig)

# ---- 图2：新客量与 GMV 柱状图 ----
fig, ax1 = plt.subplots(figsize=(11, 5.2))
w = 0.8
bars = ax1.bar(DATES, df["new_users"], width=0.8, color="#4c78a8", alpha=0.85, label="当日新客数")
ax1.set_ylabel("新客数（人）", color="#4c78a8")
ax1.tick_params(axis="y", labelcolor="#4c78a8")
for i, (d, v) in enumerate(zip(DATES, df["new_users"])):
    ax1.text(d, v + 80, f"{v}", ha="center", fontsize=7.5, color="#333")
ax1.axvline(LAUNCH, color="gray", ls="-", lw=1.2)
ax1.text(LAUNCH, 8200, "7/1 上线", rotation=90, fontsize=9, ha="right", color="gray")
ax1.axvspan(PROMO_START, DATES.max(), color="#ffd54f", alpha=0.18)
ax1.text(PROMO_START + pd.Timedelta(days=0.3), 2000, "暑期大促 7/8-7/14", fontsize=9, color="#b8860b")

ax2 = ax1.twinx()
ax2.plot(DATES, df["new_user_gmv_wan"], color="#e45756", marker="^", ms=5, lw=1.8, label="新客 GMV（万元）")
ax2.set_ylabel("新客 GMV（万元）", color="#e45756")
ax2.set_ylim(0, 70)
ax2.tick_params(axis="y", labelcolor="#e45756")

ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
ax1.set_xlabel("日期")
ax1.set_title("新客量与新客 GMV 日度趋势（6/17-7/14）", fontsize=13)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9, framealpha=0.9)
fig.tight_layout()
fig.savefig(f"{OUT}/chart_volume_gmv.png", bbox_inches="tight")
plt.close(fig)

# ---- 图3：三阶段对比条形图 ----
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3))
stages = ["基线期", "上线后\n(促销前)", "大促期"]
keys = ["baseline", "launch", "promo"]
colors = ["#8d99ae", "#2a9d8f", "#e9c46a"]
metrics = [
    ("首单转化率 (%)", "first_order_cr_pct", 4.1, 8.0),
    ("次日留存 (%)", "next_day_retention_pct", 30.0, 35.0),
    ("新客日均量 / 人均GMV", None, None, None),
]
m1 = [stats_all[k]["first_order_cr_pct"] for k in keys]
m2 = [stats_all[k]["next_day_retention_pct"] for k in keys]
ax = axes[0]
bars = ax.bar(stages, m1, color=colors, width=0.55)
ax.axhline(8.0, color="#d62728", ls=":", lw=1.2)
ax.text(2.35, 8.05, "目标 8%", color="#d62728", fontsize=8.5, ha="right")
ax.axhline(4.1, color="#999", ls="--", lw=1)
for b, v in zip(bars, m1):
    ax.text(b.get_x() + b.get_width()/2, v + 0.12, f"{v:.1f}%", ha="center", fontsize=10, fontweight="bold")
ax.set_title("首单转化率", fontsize=11)
ax.set_ylim(0, 9.5)
ax.tick_params(axis="x", labelsize=9)
ax.grid(axis="y", ls=":", alpha=0.4)

ax = axes[1]
bars = ax.bar(stages, m2, color=colors, width=0.55)
ax.axhline(35.0, color="#1f77b4", ls=":", lw=1.2)
ax.text(2.35, 35.2, "目标 35%", color="#1f77b4", fontsize=8.5, ha="right")
ax.axhline(30.0, color="#999", ls="--", lw=1)
for b, v in zip(bars, m2):
    ax.text(b.get_x() + b.get_width()/2, v + 0.25, f"{v:.1f}%", ha="center", fontsize=10, fontweight="bold")
ax.set_title("次日留存", fontsize=11)
ax.set_ylim(0, 39)
ax.tick_params(axis="x", labelsize=9)
ax.grid(axis="y", ls=":", alpha=0.4)

ax = axes[2]
n_users = [df[df["phase"]==k]["new_users"].mean() for k in keys]
gmv_pu = [df[df["phase"]==k]["new_user_gmv_wan"].sum()*10000/df[df["phase"]==k]["new_users"].sum() for k in keys]
bars = ax.bar([s.replace("\n", " ") + "\n新客量" for s in stages], n_users, color="#4c78a8", width=0.45, alpha=0.75)
for b, v in zip(bars, n_users):
    ax.text(b.get_x() + b.get_width()/2, v + 100, f"{v:.0f}", ha="center", fontsize=9, fontweight="bold")
for i, v in enumerate(gmv_pu):
    ax.text(i*2 + (0 if False else i*0), 0, "", fontsize=1)
bars2 = ax.bar([s.replace("\n", " ") + "\n人均GMV(元)" for s in stages], gmv_pu, color="#e45756", width=0.45, alpha=0.75)
for b, v in zip(bars2, gmv_pu):
    ax.text(b.get_x() + b.get_width()/2, v + 1.2, f"{v:.0f}元", ha="center", fontsize=9, fontweight="bold")
ax.set_title("新客日均量 / 新客人均GMV", fontsize=11)
ax.tick_params(axis="x", labelsize=8)
ax.grid(axis="y", ls=":", alpha=0.4)

fig.suptitle("三阶段核心指标对比", fontsize=13, y=1.02)
fig.tight_layout()
fig.savefig(f"{OUT}/chart_phase_compare.png", bbox_inches="tight")
plt.close(fig)

print("\n图表已生成:", ["chart_trend_cr_retention.png", "chart_volume_gmv.png", "chart_phase_compare.png"])
