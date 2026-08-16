#!/usr/bin/env python3
"""Programmatic assertion checker for post-launch-data-review-generator evals.
Usage: python3 check.py <run-dir> <eval-id>
Reads all *.md files under <run-dir>/outputs/ (merged) and any PNG files,
loads assertions for <eval-id> from evals.json, and writes <run-dir>/grading.json.
"""
import json
import re
import sys
from pathlib import Path

SKILL_EVALS = Path(__file__).resolve().parent.parent.parent / "post-launch-data-review-generator" / "evals" / "evals.json"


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


def has_png(run_dir: Path) -> bool:
    outputs = find_outputs_dir(run_dir)
    return bool(outputs.exists() and list(outputs.glob("*.png")))


def csv_numbers(eval_dir: Path) -> list:
    """All numeric cell values from the eval's input CSVs (exact-match targets)."""
    nums = set()
    inputs = Path(eval_dir).parent / "inputs"
    if inputs.exists():
        for f in inputs.glob("*.csv"):
            for line in f.read_text(encoding="utf-8").splitlines()[1:]:
                for cell in line.split(","):
                    cell = cell.strip()
                    if re.fullmatch(r"\d+(\.\d+)?", cell):
                        nums.add(cell)
    return sorted(nums, key=len, reverse=True)


# ---- check functions: each returns (passed: bool, evidence: str) ----

def outputs_contain_markdown(run_dir, _):
    outputs = find_outputs_dir(run_dir)
    mds = list(outputs.glob("*.md")) if outputs.exists() else []
    return bool(mds), f"md 文件: {[p.name for p in mds] or '无'}"


def has_executive_summary(text, _):
    ok = any(k in text for k in ["执行摘要", "摘要", "结论先行", "总结"])
    return ok, "包含摘要" if ok else "缺少摘要"


def output_contains_markdown_table(text, _):
    rows = [l for l in text.splitlines() if l.strip().startswith("|")]
    ok = len(rows) >= 2
    return ok, f"表格行数: {len(rows)}"


def table_has_target_and_achievement(text, _):
    ok = "达成率" in text or ("目标" in text and "实际" in text)
    return ok, "含目标/达成率对比" if ok else "缺少目标/达成率对比"


def h1_supported_with_evidence(text, _):
    ok = ("支持" in text and "4.1" in text)
    return ok, "H1 支持且有数据引用" if ok else "H1 结论或证据不足"


def h2_h3_concluded(text, _):
    ok = all(k in text for k in ["H2", "H3"]) and any(k in text for k in ["支持", "证伪", "部分支持", "无法验证"])
    return ok, "H2/H3 均给出结论" if ok else "H2/H3 结论不完整"


def h3_flagged_unverifiable(text, _):
    ok = ("无法验证" in text) or ("复购" in text and any(k in text for k in ["未到", "无法", "数据不足"]))
    return ok, "H3 标注无法验证/局限" if ok else "H3 可能编造数据或未标注局限"


def has_attribution_section(text, _):
    ok = "归因" in text
    return ok, "包含归因分析" if ok else "缺少归因分析"


def attribution_splits_internal_external(text, _):
    ok = ("内因" in text and "外因" in text) or ("功能" in text and any(k in text for k in ["大促", "活动", "外部", "噪音"]))
    return ok, "区分内因/外因" if ok else "未区分内因外因"


def has_prioritized_recommendations(text, _):
    ok = "建议" in text and any(k in text for k in ["Must", "Should", "优先级", "MoSCoW", "P0", "P1", "高优", "低优"])
    return ok, "建议按优先级划分" if ok else "建议缺少优先级划分"


def recommendations_actionable(text, _):
    ok = any(k in text for k in ["预期", "预计", "目标", "提升", "下一步", "验证"])
    return ok, "建议可执行" if ok else "建议缺乏可执行性"


def outputs_contain_png(run_dir, _):
    ok = has_png(run_dir)
    return ok, "存在 PNG" if ok else "无 PNG"


def report_embeds_chart_image(text, _):
    ok = bool(re.search(r"!\[[^\]]*\]\([^)]*\.png\)", text))
    return ok, "报告嵌入 PNG" if ok else "报告未嵌入 PNG"


def cites_actual_csv_numbers(text, eval_dir):
    nums = csv_numbers(eval_dir)
    hits = [n for n in nums if n in text]
    ok = len(hits) >= 3
    return ok, f"命中的 CSV 数值: {hits[:6]}{'...' if len(hits) > 6 else ''} ({len(hits)} 个)"


def has_clarifying_questions(text, _):
    question_markers = any(k in text for k in ["？", "?", "请提供", "需要补充", "Q1", "Q2", "澄清"])
    ok = any(k in text for k in ["目标", "基线"]) and question_markers
    return ok, "包含澄清提问" if ok else "缺少澄清提问"


def trend_calculation_correct(text, _):
    ok = all(k in text for k in ["2.8", "5.0", "2700"])
    return ok, "关键数值引用正确" if ok else "趋势数值引用有误"


def notes_missing_baseline_limitation(text, _):
    ok = "基线" in text and any(k in text for k in ["局限", "无法", "缺乏", "缺失", "不能"])
    return ok, "说明缺参照系局限" if ok else "未说明缺参照系局限"


def has_recommendations(text, _):
    ok = "建议" in text
    return ok, "包含建议" if ok else "缺少建议"


def inferences_marked(text, _):
    ok = "推断" in text
    return ok, "推断已标注" if ok else "推断未标注"


def chart_png_or_explained(text, run_dir):
    if has_png(run_dir):
        return True, "存在 PNG"
    ok = any(k in text for k in ["不足以", "无法渲染", "数据不足", "无法生成", "未渲染"])
    return ok, "无 PNG 但解释了原因" if ok else "无 PNG 且未解释"


def identifies_abnormal_drop(text, _):
    ok = any(k in text for k in ["骤降", "异常", "暴跌", "骤跌"]) and "20" in text
    return ok, "识别异常点" if ok else "未识别 8/5 异常"


def attributes_to_ad_timing(text, _):
    ok = any(k in text for k in ["开屏", "广告"]) and "8/5" in text and "8/7" in text
    return ok, "归因对齐广告时间" if ok else "未对齐开屏广告时间线"


def gives_primary_cause(text, _):
    ok = any(k in text for k in ["主因", "主要", "嫌疑最大", "首要"])
    return ok, "给出主因判断" if ok else "未给出主因判断"


def attribution_has_evidence_chain(text, _):
    ok = any(k in text for k in ["对齐", "吻合", "重合", "时间"]) and any(k in text for k in ["机制", "导致", "因为", "误触", "遮挡"])
    return ok, "含证据链" if ok else "证据链不足"


def has_verification_plan(text, _):
    ok = "验证" in text and any(k in text for k in ["拆分", "分组", "对比", "曝光", "对照"])
    return ok, "含验证方法" if ok else "缺少验证方法"


CHECKS = {
    "outputs_contain_markdown": lambda t, p, rd: outputs_contain_markdown(rd, p),
    "has_executive_summary": lambda t, p, rd: has_executive_summary(t, p),
    "output_contains_markdown_table": lambda t, p, rd: output_contains_markdown_table(t, p),
    "table_has_target_and_achievement": lambda t, p, rd: table_has_target_and_achievement(t, p),
    "h1_supported_with_evidence": lambda t, p, rd: h1_supported_with_evidence(t, p),
    "h2_h3_concluded": lambda t, p, rd: h2_h3_concluded(t, p),
    "h3_flagged_unverifiable": lambda t, p, rd: h3_flagged_unverifiable(t, p),
    "has_attribution_section": lambda t, p, rd: has_attribution_section(t, p),
    "attribution_splits_internal_external": lambda t, p, rd: attribution_splits_internal_external(t, p),
    "has_prioritized_recommendations": lambda t, p, rd: has_prioritized_recommendations(t, p),
    "recommendations_actionable": lambda t, p, rd: recommendations_actionable(t, p),
    "outputs_contain_png": lambda t, p, rd: outputs_contain_png(rd, p),
    "report_embeds_chart_image": lambda t, p, rd: report_embeds_chart_image(t, p),
    "cites_actual_csv_numbers": lambda t, p, rd: cites_actual_csv_numbers(t, rd),
    "has_clarifying_questions": lambda t, p, rd: has_clarifying_questions(t, p),
    "trend_calculation_correct": lambda t, p, rd: trend_calculation_correct(t, p),
    "notes_missing_baseline_limitation": lambda t, p, rd: notes_missing_baseline_limitation(t, p),
    "has_recommendations": lambda t, p, rd: has_recommendations(t, p),
    "inferences_marked": lambda t, p, rd: inferences_marked(t, p),
    "chart_png_or_explained": lambda t, p, rd: chart_png_or_explained(t, rd),
    "identifies_abnormal_drop": lambda t, p, rd: identifies_abnormal_drop(t, p),
    "attributes_to_ad_timing": lambda t, p, rd: attributes_to_ad_timing(t, p),
    "gives_primary_cause": lambda t, p, rd: gives_primary_cause(t, p),
    "attribution_has_evidence_chain": lambda t, p, rd: attribution_has_evidence_chain(t, p),
    "has_verification_plan": lambda t, p, rd: has_verification_plan(t, p),
}


def main():
    run_dir = Path(sys.argv[1])
    eval_id = int(sys.argv[2])
    evals = json.loads(SKILL_EVALS.read_text(encoding="utf-8"))["evals"]
    assertions = next(e for e in evals if e["id"] == eval_id)["assertions"]

    text = read_outputs(run_dir)
    expectations = []
    for a in assertions:
        fn = CHECKS.get(a["check"])
        if fn is None:
            expectations.append({"text": a["name"], "passed": None, "evidence": f"未知检查: {a['check']}"})
            continue
        passed, evidence = fn(text, a.get("param"), run_dir)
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
