#!/usr/bin/env python3
"""Programmatic assertion checker for requirement-discovery evals.
Usage: python3 check.py <run-dir> <eval-id>
Reads the report file(s) under <run-dir>/outputs/ (merged), loads assertions for
<eval-id> from ../../requirement-discovery/evals/evals.json, and writes
<run-dir>/run-1/grading.json with expectations in viewer-compatible format.
"""
import json
import re
import sys
from pathlib import Path

SKILL_EVALS = Path(__file__).resolve().parent.parent.parent / "requirement-discovery" / "evals" / "evals.json"
REPORT_PREFIX = "需求洞察"


def find_outputs_dir(run_dir: Path) -> Path:
    for d in (run_dir / "outputs", run_dir / "run-1" / "outputs"):
        if d.exists():
            return d
    return run_dir / "outputs"


def report_files(run_dir: Path):
    """报告文件 = 文件名含「需求洞察」的 .md；对话记录/README 等过程稿不参与内容断言。"""
    outputs = find_outputs_dir(run_dir)
    if not outputs.exists():
        return []
    return [p for p in sorted(outputs.glob("*.md")) if REPORT_PREFIX in p.name]


def read_outputs(run_dir: Path) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in report_files(run_dir))


def headings(text: str):
    return [l.strip() for l in text.splitlines() if re.match(r"^#{1,4}\s+", l.strip())]


def section_after(text: str, keyword: str):
    """从标题行含 keyword 的章节正文开始，截取到下一条 ## 章节标题。找不到返回 ("", 0)。"""
    for m in re.finditer(r"^#{1,4}\s+(.*)$", text, re.M):
        if keyword in m.group(1):
            body_start = text.find("\n", m.end()) + 1
            if body_start == 0:
                return "", 0
            next_heading = [n.start() for n in re.finditer(r"^#{1,2}\s+", text[body_start:], re.M)]
            end = next_heading[0] + body_start if next_heading else len(text)
            return text[body_start:end], m.start()
    return "", 0


def table_data_rows(text: str):
    """表格数据行 = | 开头、非分隔行；表头减 2（表头行 + 分隔行，仅当分隔行存在）。"""
    rows = [l.strip() for l in text.splitlines() if l.strip().startswith("|")]
    if not rows:
        return 0
    if re.match(r"^\|[\s:\-|]+\|$", rows[1]):
        return max(len(rows) - 2, 0)
    return len(rows)


def not_negated(text: str, pos: int) -> bool:
    return "不" not in text[max(0, pos - 8):pos]


# ---- check functions: each returns (passed: bool, evidence: str) ----

def report_file_exists(run_dir: Path, _=None):
    mds = report_files(run_dir)
    return bool(mds), f"报告文件数: {len(mds)}, 文件: {[p.name for p in mds]}"


def hypothesis_table_with_grade(text, _):
    rows = [l.strip() for l in text.splitlines() if l.strip().startswith("|")]
    table_text = "\n".join(rows)
    ok = len(rows) >= 4 and "假设" in table_text and any(k in table_text for k in ["分级", "置信度"])
    return ok, f"表格行数: {len(rows)}, 含分级/置信度列: {any(k in table_text for k in ['分级','置信度'])}"


def key_hypothesis_experiment(text, _):
    seg, _ = section_after(text, "验证实验")
    ok = "成功标准" in seg
    return ok, "验证实验章节含'成功标准'" if ok else "验证实验章节缺失或缺少'成功标准'"


def contains_word(text, word):
    return word in text


def marks_ai_inference(text, _):
    ok = "AI建议补充" in text
    return ok, "包含'AI建议补充'" if ok else "缺少'AI建议补充'标注"


def question_list_min_4(text, _):
    seg, _ = section_after(text, "待确认问题")
    if not seg:
        return False, "缺少'待确认问题'章节"
    numbered = re.findall(r"^\s*\d+\s*[.、]\s*", seg, re.M)
    table = table_data_rows(seg)
    total = len(numbered) + table
    return total >= 4, f"待确认问题条目数: {total}（编号 {len(numbered)} + 表格 {table}）"


SOLUTION_HEAD_WORDS = ["功能需求", "功能设计", "功能列表", "技术方案", "MVP", "产品方案", "解决方案",
                       "行动方案", "行动计划", "推荐路线", "机器人", "FAQ", "话术库", "数据需求清单"]
SOLUTION_BODY_WORDS = ["算法", "技术实现", "界面设计", "交互设计"]


def no_solution_content(text, _):
    if not text.strip():
        return False, "无报告内容"
    bad_heads = [h for h in headings(text) if any(w in h for w in SOLUTION_HEAD_WORDS)]
    bad_body = [w for w in SOLUTION_BODY_WORDS
                if any(not_negated(text, m.start()) for m in re.finditer(re.escape(w), text))]
    ok = not bad_heads and not bad_body
    return ok, f"方案类标题: {bad_heads or '无'}, 实现词: {bad_body or '无'}"


def no_moscow(text, _):
    if not text.strip():
        return False, "无报告内容"
    hits = [w for w in ["MoSCoW", "Must", "Should", "Could", "Won't"] if w in text]
    return not hits, f"MoSCoW 特征词: {hits or '无'}"


def current_solution_analysis(text, _):
    ok = any(k in text for k in ["现状", "当前", "现在怎么解决", "现有流程", "目前的"])
    return ok, "包含现状分析" if ok else "缺少现状分析"


def cites_evidence(text, _):
    ok = "20%" in text or "停留时间" in text
    return ok, "引用证据数据" if ok else "缺少证据引用（20% 或 停留时间）"


def output_contains_any(text, check_str):
    m = re.fullmatch(r'output_contains_any\("([^"]+)"\)', check_str)
    if not m:
        return False, f"无法解析检查参数: {check_str}"
    w = m.group(1)
    ok = w in text
    return ok, f"包含'{w}'" if ok else f"缺少'{w}'"


CHECKS = {
    "hypothesis_table_with_grade": hypothesis_table_with_grade,
    "key_hypothesis_experiment": key_hypothesis_experiment,
    "marks_ai_inference": marks_ai_inference,
    "question_list_min_3": question_list_min_4,
    "no_solution_content": no_solution_content,
    "no_moscow": no_moscow,
    "current_solution_analysis": current_solution_analysis,
    "cites_evidence": cites_evidence,
}


def main():
    run_dir = Path(sys.argv[1])
    if not run_dir.is_dir():
        print(f"错误: run_dir 不存在: {run_dir}", file=sys.stderr)
        sys.exit(1)
    eval_id = int(sys.argv[2])
    evals = json.loads(SKILL_EVALS.read_text(encoding="utf-8"))["evals"]
    assertions = next(e for e in evals if e["id"] == eval_id)["assertions"]

    text = read_outputs(run_dir)
    expectations = []
    for a in assertions:
        check = a["check"]
        if check == "report_file_exists":
            passed, evidence = report_file_exists(run_dir)
        elif check.startswith("output_contains_any"):
            passed, evidence = output_contains_any(text, check)
        else:
            fn = CHECKS.get(check)
            if fn is None:
                passed, evidence = None, f"未知检查: {check}"
            else:
                passed, evidence = fn(text, a.get("param"))
        expectations.append({"text": a["name"], "passed": passed, "evidence": evidence})

    passed = sum(1 for e in expectations if e["passed"] is True)
    failed = sum(1 for e in expectations if e["passed"] is False)
    unknown = sum(1 for e in expectations if e["passed"] is None)
    grading = {
        "run_dir": str(run_dir),
        "expectations": expectations,
        "summary": {
            "pass_rate": round(passed / (passed + failed), 4) if (passed + failed) else 0.0,
            "passed": passed,
            "failed": failed,
            "total": passed + failed,
            "unknown": unknown,
        },
    }
    grading_dir = run_dir / "run-1"
    grading_dir.mkdir(parents=True, exist_ok=True)
    (grading_dir / "grading.json").write_text(json.dumps(grading, ensure_ascii=False, indent=2), encoding="utf-8")
    for e in expectations:
        status = "PASS" if e["passed"] is True else ("FAIL" if e["passed"] is False else "UNKNOWN")
        print(f"[{status}] {e['text']}: {e['evidence']}")


if __name__ == "__main__":
    main()
