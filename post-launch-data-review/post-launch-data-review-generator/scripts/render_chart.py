#!/usr/bin/env python3
"""Render line/bar charts for post-launch data review reports.

Usage:
    render_chart.py <data.json> -o <output.png> --type line|bar

JSON schemas:
  line: {"title": str, "series": [{"name": str, "x": [labels], "y": [numbers], "baseline": number|None}]}
        baseline draws a dashed reference line across that series.
  bar:  {"title": str, "target_label": str|None,
         "items": [{"name": str, "target": number|None, "actual": number}]}
        target is the comparison reference (usually the expected goal); use null
        when there is no target for an item. target_label renames the reference
        series (e.g. "正常期基线") when comparing against a baseline instead of
        a goal. Invalid data exits with code 2 and an error message.
"""
import argparse
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm


def find_cjk_font():
    candidates = ["PingFang SC", "PingFang HK", "Hiragino Sans GB", "Songti SC",
                  "Heiti SC", "Microsoft YaHei", "Noto Sans CJK SC", "SimHei",
                  "Arial Unicode MS"]
    installed = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            return name
    return None


def validate_line(data):
    series = data.get("series")
    if not isinstance(series, list) or not series:
        return "line: 'series' 必须是包含至少一个系列的非空数组"
    for i, s in enumerate(series):
        if not isinstance(s, dict):
            return f"line: series[{i}] 必须是对象"
        x, y = s.get("x"), s.get("y")
        if not isinstance(x, list) or not isinstance(y, list):
            return f"line: series[{i}] 需要 x 与 y 数组"
        if not x or len(x) != len(y):
            return f"line: series[{i}] 的 x/y 不能为空且长度必须一致"
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in y):
            return f"line: series[{i}] 的 y 必须是数字数组"
        b = s.get("baseline")
        if b is not None and (not isinstance(b, (int, float)) or isinstance(b, bool)):
            return f"line: series[{i}] 的 baseline 必须是数字或 null"


def validate_bar(data):
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return "bar: 'items' 必须是包含至少一个指标的非空数组"
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            return f"bar: items[{i}] 必须是对象"
        if not isinstance(it.get("name"), str) or not it.get("name"):
            return f"bar: items[{i}] 需要非空 name"
        actual = it.get("actual")
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            return f"bar: items[{i}] 的 actual 必须是数字"
        target = it.get("target")
        if target is not None and (not isinstance(target, (int, float)) or isinstance(target, bool)):
            return f"bar: items[{i}] 的 target 必须是数字或 null"
    tl = data.get("target_label")
    if tl is not None and not isinstance(tl, str):
        return "bar: target_label 必须是字符串或 null"
    return None


def render_line(data, output):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    markers = ["o", "s", "^", "D"]
    for i, s in enumerate(data["series"]):
        x = s["x"]
        y = s["y"]
        label = s.get("name", f"系列{i+1}")
        ax.plot(x, y, marker=markers[i % len(markers)], linewidth=2, label=label)
        if s.get("baseline") is not None:
            ax.axhline(s["baseline"], linestyle="--", color=ax.lines[-1].get_color(),
                       alpha=0.6, linewidth=1.2,
                       label=f"{label} 基线 {s['baseline']}")
    ax.set_title(data.get("title", "指标趋势"))
    ax.set_xlabel("日期")
    ax.set_ylabel("数值")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


def render_bar(data, output):
    items = data["items"]
    names = [it["name"] for it in items]
    actuals = [it["actual"] for it in items]
    target_label = data.get("target_label") or "预期目标"
    x = range(len(items))
    width = 0.36
    fig, ax = plt.subplots(figsize=(9, 4.5))
    target_drawn = False
    for i, it in enumerate(items):
        target = it.get("target")
        if target is not None:
            ax.bar([i - width / 2], [target], width, color="#c9c9d3",
                   label=target_label if not target_drawn else None)
            target_drawn = True
        ax.bar([i + (0 if target is None else width / 2)], [it["actual"]],
               width, color="#4c78a8", label="实际值" if i == 0 else None)
    for i, v in enumerate(actuals):
        off = 0 if items[i].get("target") is None else width / 2
        ax.text(i + off, v, f"{v}", ha="center", va="bottom", fontsize=9)
    ax.set_title(data.get("title", "目标 vs 实际值"))
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    ax.set_ylabel("数值")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data", help="chart data JSON file")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--type", required=True, choices=["line", "bar"])
    args = parser.parse_args()

    font = find_cjk_font()
    if font:
        plt.rcParams["font.sans-serif"] = [font]
    else:
        print("warning: no CJK font found, chart labels may render as boxes",
              file=sys.stderr)
    plt.rcParams["axes.unicode_minus"] = False

    try:
        with open(args.data, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f"错误: 无法读取图表数据 JSON: {e}", file=sys.stderr)
        sys.exit(2)

    err = validate_line(data) if args.type == "line" else validate_bar(data)
    if err:
        print(f"错误: 图表数据格式不正确 — {err}", file=sys.stderr)
        print("参考 render_chart.py 顶部的 JSON schema 说明修正数据文件。",
              file=sys.stderr)
        sys.exit(2)

    if args.type == "line":
        render_line(data, args.output)
    else:
        render_bar(data, args.output)
    print(f"saved: {args.output}")


if __name__ == "__main__":
    main()
