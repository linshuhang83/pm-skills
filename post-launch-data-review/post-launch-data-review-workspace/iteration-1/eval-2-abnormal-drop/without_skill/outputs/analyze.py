# -*- coding: utf-8 -*-
"""分析会员日签到 8/5-8/6 转化率异常：计算关键统计量 + 生成图表。"""
import csv
from datetime import date

CSV_PATH = "/Users/linshuhang/Desktop/AI coding/PM skills/post-launch-data-review/post-launch-data-review-workspace/iteration-1/eval-2-abnormal-drop/inputs/checkin_data.csv"

rows = []
with open(CSV_PATH, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows.append({
            "date": r["date"],
            "dow": date(2026, int(r["date"].split("/")[0]), int(r["date"].split("/")[1])).strftime("%a"),
            "uv": int(r["sign_page_uv"]),
            "cr": float(r["sign_cr_pct"]),
            "success": int(r["success_signins"]),
            "new": int(r["new_checkin_users"]),
            "ret": float(r["next_day_signin_retention_pct"]),
        })

def avg(key, idxs):
    return sum(r[key] for r in [rows[i] for i in idxs]) / len(idxs)

base = [0, 1, 2, 3]          # 8/1-8/4 基线
anom = [4, 5]                # 8/5-8/6 广告在线
recov = [6, 7]               # 8/7-8/8 广告下线后过渡
full = [8, 9]                # 8/9-8/10 恢复

print("=== 各期均值 ===")
for name, idxs in [("基线 8/1-8/4", base), ("异常期 8/5-8/6", anom),
                   ("过渡期 8/7-8/8", recov), ("恢复期 8/9-8/10", full)]:
    print(f"{name}: UV={avg('uv', idxs):,.0f}  CR={avg('cr', idxs):.1f}%  success={avg('success', idxs):,.0f}  new={avg('new', idxs):,.0f}  ret={avg('ret', idxs):.1f}%")

cr_base = avg("cr", base)
print(f"\n基线 CR = {cr_base:.1f}%")

print("\n=== 每日：预期成功签到 vs 实际（基线 CR 外推） ===")
tot_lost = 0
for r in rows:
    exp = r["uv"] * cr_base / 100
    lost = exp - r["success"]
    tot_lost += lost
    flag = " <-- 异常" if lost > 3000 else ""
    print(f"{r['date']} ({r['dow']}): 实际={r['success']:,} 预期={exp:,.0f} 差={lost:+,.0f}{flag}")
print(f"8/5-8/8 累计少签到: {sum(max(0, r['uv']*cr_base/100-r['success']) for r in rows[4:8]):,.0f}")
print(f"8/5-8/6 少签到: {sum(max(0, r['uv']*cr_base/100-r['success']) for r in rows[4:6]):,.0f}")

print("\n=== 流量构成：UV 变化 vs 新增用户变化 ===")
uv4, n4 = rows[3]["uv"], rows[3]["new"]     # 8/4
for i in [4, 5, 6, 7, 8, 9]:
    r = rows[i]
    print(f"{r['date']}: UV vs 8/4 = {r['uv']-uv4:+,} ({((r['uv']-uv4)/uv4)*100:+.1f}%) | 新增 vs 8/4 = {r['new']-n4:+,} ({((r['new']-n4)/n4)*100:+.1f}%) | 存量访问(UV-new)={r['uv']-r['new']:,}")

print("\n=== 存量用户转化率情景估算（假设新增用户转化率） ===")
# 情景A：新增用户转化率=0；情景B：新增=基线 CR（46.1%）
for i in [3, 4, 5, 6, 7, 8, 9]:
    r = rows[i]
    stock = r["uv"] - r["new"]
    if stock <= 0:
        continue
    crA = r["success"] / stock * 100
    new_conv = cr_base / 100 * r["new"]
    if r["success"] - new_conv > 0:
        crB = (r["success"] - new_conv) / stock * 100
    else:
        crB = float("nan")
    print(f"{r['date']}: 存量访问={stock:,} 情景A(新增转化0%): 存量CR={crA:.1f}% 情景B(新增转化=基线): 存量CR={crB:.1f}%" if crB == crB else f"{r['date']}: 存量访问={stock:,} 情景A: {crA:.1f}% 情景B: 不可行(新增按基线转化已超总成功数)")

print("\n=== 异常点标注 ===")
print(f"8/5 CR 20.2% vs 8/4 44.7%: 降幅 {44.7-20.2:.1f}pp")
print(f"8/5 成功签到 vs 8/4: {(rows[4]['success']/rows[3]['success']-1)*100:+.1f}%")
print(f"8/5 UV vs 8/4: {(rows[4]['uv']/rows[3]['uv']-1)*100:+.1f}%")
print(f"若仅分母膨胀解释 8/5 CR 从44.7%→20.2% 且成功数不变, UV 需达到 {rows[4]['success']/0.202:,.0f} (实际 {rows[4]['uv']:,})")
