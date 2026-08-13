#!/usr/bin/env python3
"""Programmatic assertion checker for interaction-flowchart-generator evals.
Usage: python3 check.py <run-dir> <eval-id>
Reads all *.md files under <run-dir>/outputs/ (merged), loads assertions for
<eval-id> from ../../interaction-flowchart/evals/evals.json, and writes
<run-dir>/grading.json with expectations in viewer-compatible format.
"""
import json
import re
import sys
from pathlib import Path

SKILL_EVALS = Path(__file__).resolve().parent.parent.parent / "interaction-flowchart-generator" / "evals" / "evals.json"


def find_outputs_dir(run_dir: Path) -> Path:
    for d in (run_dir / "outputs", run_dir / "run-1" / "outputs"):
        if d.exists():
            return d
    return run_dir / "outputs"


def read_outputs(run_dir: Path) -> str:
    outputs = find_outputs_dir(run_dir)
    if not outputs.exists():
        return ""
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(outputs.glob("*.md")))


def extract_mermaid(text: str) -> str:
    match = re.search(r"```mermaid\s*\n(.*?)```", text, re.S)
    return match.group(1) if match else ""


# ---- check functions: each returns (passed: bool, evidence: str) ----

def output_contains_markdown_table(text, _):
    rows = [l for l in text.splitlines() if l.strip().startswith("|")]
    ok = len(rows) >= 2 and "页面" in "\n".join(rows)
    return ok, f"表格行数: {len(rows)}"


def output_contains_mermaid_block(text, _):
    ok = bool(extract_mermaid(text))
    return ok, "找到 mermaid 代码块" if ok else "未找到 ```mermaid 代码块"


def mermaid_declares_flowchart_td(text, _):
    m = extract_mermaid(text)
    first = m.strip().splitlines()[0] if m.strip() else ""
    ok = bool(re.match(r"^\s*(flowchart|graph)\s+TD\b", first))
    return ok, f"首行: {first.strip()}"


def has_action_labels_min(text, _):
    m = extract_mermaid(text)
    n = len(re.findall(r"-->?\||\.->\||==>\|", m))
    return n >= int(_), f"带标签连线数: {n}"


def covers_payment_failure(text, _):
    ok = "支付失败" in text
    return ok, "包含'支付失败'" if ok else "缺少'支付失败'"


def has_return_or_cancel_path(text, _):
    ok = any(k in text for k in ["返回", "取消", "上一页"])
    return ok, f"返回/取消关键词命中: {[k for k in ['返回','取消','上一页'] if k in text]}"


def has_login_branch(text, _):
    ok = "未登录" in text and "登录" in text
    return ok, "包含登录分支" if ok else "缺少登录分支"


def covers_empty_state(text, _):
    ok = any(k in text for k in ["空状态", "为空", "空提示", "没有商品", "空空如也"])
    return ok, "包含空状态" if ok else "缺少空状态"


def mermaid_labels_no_bare_quotes(text, _):
    m = extract_mermaid(text)
    labels = re.findall(r"\|([^|\n]*)\|", m)
    bad = []
    for l in labels:
        inner = l.strip()
        if len(inner) >= 2 and inner[0] in "\"'" and inner[-1] == inner[0]:
            inner = inner[1:-1]
        if '"' in inner or "'" in inner:
            bad.append(l)
    return not bad, f"问题标签: {bad or '无'}"


def mermaid_brackets_balanced(text, _):
    m = extract_mermaid(text)
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    ok = True
    depth = 0
    in_label = False
    for ch in m:
        if ch == "|":
            in_label = not in_label
        if in_label:
            continue
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack.pop() != pairs[ch]:
                ok = False
                break
    if stack:
        ok = False
    return ok, f"括号配对: {'平衡' if ok else '不平衡'}, 剩余深度 {len(stack)}"


def node_count_between(text, _):
    # 只统计方括号页面/弹窗节点；stadium 起止节点与菱形决策节点不是界面单元
    m = extract_mermaid(text)
    m = re.sub(r"^\s*subgraph\s+.*$", "", m, flags=re.M)
    m = re.sub(r"\|[^|]*\|", "", m)
    ids = set(re.findall(r"\b([A-Za-z_]\w*)\s*\[[^\]]*\]", m))
    ids -= {"flowchart", "graph", "subgraph", "end", "TD", "TB"}
    lo, hi = (int(x) for x in _.split("-"))
    n = len(ids)
    return lo <= n <= hi, f"页面节点数: {n}"


def has_clarifying_or_suggestion_note(text, _):
    ok = any(k in text for k in ["请确认", "建议补充", "需要补充", "补充页面", "是否", "？", "?"])
    return ok, "包含澄清提问或建议标注" if ok else "缺少澄清提问/建议标注"


def has_exception_path(text, _):
    ok = any(k in text for k in ["错误", "失败", "超时", "空状态", "为空"])
    return ok, "包含异常路径" if ok else "缺少异常路径"


def covers_all_draft_pages(text, _):
    pages = ["首页", "搜索结果页", "分类商品页", "商品详情页", "预约确认弹窗", "预约成功页", "我的预约列表页", "预约详情页", "取消确认弹窗"]
    missing = [p for p in pages if p not in text]
    return not missing, f"缺失页面: {missing or '无'}"


def has_cancel_path(text, _):
    ok = "取消" in text
    return ok, "包含取消路径" if ok else "缺少取消路径"


def outputs_contain_png(run_dir: Path, _=None):
    d = find_outputs_dir(run_dir)
    pngs = list(d.glob("*.png"))
    return bool(pngs), f"PNG 文件数: {len(pngs)}"


def has_core_path_section(text, _):
    ok = any(k in text for k in ["核心路径", "主要路径", "路径说明"])
    return ok, "包含核心路径说明" if ok else "缺少核心路径说明"


def has_notes_section(text, _):
    ok = "注意事项" in text
    return ok, "包含注意事项" if ok else "缺少注意事项"


CHECKS = {
    "output_contains_markdown_table": output_contains_markdown_table,
    "output_contains_mermaid_block": output_contains_mermaid_block,
    "mermaid_declares_flowchart_td": mermaid_declares_flowchart_td,
    "has_action_labels_min_5": lambda t, _: has_action_labels_min(t, "5"),
    "has_action_labels_min_3": lambda t, _: has_action_labels_min(t, "3"),
    "has_action_labels_min_8": lambda t, _: has_action_labels_min(t, "8"),
    "covers_payment_failure": covers_payment_failure,
    "has_return_or_cancel_path": has_return_or_cancel_path,
    "has_login_branch": has_login_branch,
    "covers_empty_state": covers_empty_state,
    "mermaid_brackets_balanced": mermaid_brackets_balanced,
    "node_count_between_3_and_15": lambda t, _: node_count_between(t, "3-15"),
    "has_clarifying_or_suggestion_note": has_clarifying_or_suggestion_note,
    "has_exception_path": has_exception_path,
    "covers_all_draft_pages": covers_all_draft_pages,
    "has_cancel_path": has_cancel_path,
    "mermaid_labels_no_bare_quotes": mermaid_labels_no_bare_quotes,
    "outputs_contain_png": outputs_contain_png,
    "has_core_path_section": has_core_path_section,
    "has_notes_section": has_notes_section,
}


def main():
    run_dir = Path(sys.argv[1])
    eval_id = int(sys.argv[2])
    evals = json.loads(SKILL_EVALS.read_text(encoding="utf-8"))["evals"]
    assertions = next(e for e in evals if e["id"] == eval_id)["assertions"]

    text = read_outputs(run_dir)
    expectations = []
    for a in assertions:
        if a["check"] == "outputs_contain_png":
            passed, evidence = outputs_contain_png(run_dir)
            expectations.append({"text": a["name"], "passed": passed, "evidence": evidence})
            continue
        fn = CHECKS.get(a["check"])
        if fn is None:
            expectations.append({"text": a["name"], "passed": None, "evidence": f"未知检查: {a['check']}"})
            continue
        passed, evidence = fn(text, a.get("param"))
        expectations.append({"text": a["name"], "passed": passed, "evidence": evidence})

    passed = sum(1 for e in expectations if e["passed"] is True)
    failed = sum(1 for e in expectations if e["passed"] is False)
    grading = {
        "run_dir": str(run_dir),
        "expectations": expectations,
        "summary": {
            "pass_rate": round(passed / len(expectations), 4) if expectations else 0.0,
            "passed": passed,
            "failed": failed,
            "total": len(expectations),
        },
    }
    parent = find_outputs_dir(run_dir).parent
    grading_dir = parent / "run-1" if (parent / "run-1").exists() else parent
    (grading_dir / "grading.json").write_text(json.dumps(grading, ensure_ascii=False, indent=2), encoding="utf-8")
    for e in expectations:
        status = "PASS" if e["passed"] else "FAIL"
        print(f"[{status}] {e['text']}: {e['evidence']}")


if __name__ == "__main__":
    main()
