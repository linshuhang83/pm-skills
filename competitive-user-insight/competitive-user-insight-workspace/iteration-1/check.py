#!/usr/bin/env python3
"""Programmatic assertion checker for competitive-user-insight iteration-1.

Reads each eval's eval_metadata.json, checks its assertions against the
outputs/ of each run directory (with_skill/run-*, without_skill/run-*),
and writes grading.json into each run directory.
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

CN_RE = re.compile(r"[㐀-鿿]")
# Matches the skill's canonical forms: [竞品实际功能] style brackets and
# （推理分析：依据…） — the closing delimiter may carry a basis clause.
SOURCE_MARK_RE = re.compile(r"\[(竞品实际功能|用户原话|公开市场数据|推理分析)\]|（推理分析")
USER_QUOTE_MARK = re.compile(r"\[用户原话\]")


def load_files(run_dir):
    out = os.path.join(run_dir, "outputs")
    if not os.path.isdir(out):
        return {}
    docs = {}
    for f in os.listdir(out):
        if f.endswith((".md", ".markdown", ".txt")):
            path = os.path.join(out, f)
            with open(path, encoding="utf-8", errors="ignore") as fh:
                docs[f] = fh.read()
    return docs


def _pick_docs(docs, name_kw, content_kw):
    """Prefer files whose name matches the report name (skill convention);
    fall back to the best content-scoring file so baselines with English
    filenames are judged fairly. Returns a dict so callers can join values."""
    named = {k: v for k, v in docs.items() if name_kw in k}
    if named:
        return named
    best = max(
        docs.items(),
        key=lambda kv: sum(kv[1].count(w) for w in content_kw),
        default=(None, ""),
    )
    if best[0] is None or sum(best[1].count(w) for w in content_kw) == 0:
        return {}
    return {best[0]: best[1]}


def competitor_doc(docs):
    return _pick_docs(docs, "竞品分析", ("竞品", "对手", "市场"))


def user_doc(docs):
    return _pick_docs(docs, "用户洞察", ("用户", "画像", "痛点"))


def check(name, docs, meta):
    merged = "\n".join(docs.values())
    text = [a["text"] for a in meta["assertions"] if a["name"] == name]
    label = text[0] if text else name

    def result(passed, evidence):
        return {"text": label, "passed": bool(passed), "evidence": evidence}

    # ---- shared ----
    if name == "two-reports-both-output":
        return result(
            competitor_doc(docs) and user_doc(docs),
            f"files={list(docs.keys())}",
        )
    if name == "source-attributions-present":
        n = len(SOURCE_MARK_RE.findall(merged))
        return result(n >= 5, f"source marks found={n}")
    if name == "simplified-chinese-output":
        cn = len(CN_RE.findall(merged))
        non_space = len(re.sub(r"\s", "", merged))
        ratio = cn / max(non_space, 1)
        return result(ratio >= 0.2, f"han ratio={ratio:.2f}")

    # ---- eval-0 ----
    if name == "competitor-info-from-web-search":
        c = competitor_doc(docs)
        cm = "\n".join(c.values())
        has_both = ("PetDesk" in cm or "petdesk" in cm.lower()) and (
            "11pets" in cm.lower() or "11 pets" in cm.lower()
        )
        has_market = "[公开市场数据]" in merged
        has_provenance = any(k in cm for k in ("来源", "官网", "评测", "应用商店", "http"))
        return result(
            has_both and has_market and has_provenance,
            f"both competitors={has_both}, public-market mark={has_market}, provenance={has_provenance}",
        )
    if name == "user-side-inferred-not-fabricated":
        u = "\n".join(user_doc(docs).values())
        has_inference = "推理分析" in u
        quotes = len(USER_QUOTE_MARK.findall(u))
        # Quotes from public channels are acceptable if their provenance is
        # declared; fabricated quotes pretending to be first-hand interviews are not.
        has_declared_source = any(k in u for k in ("来源", "公开渠道", "公开评价", "渠道"))
        ok = has_inference and (quotes == 0 or has_declared_source)
        return result(
            ok,
            f"inference-marked={has_inference}, user-quotes={quotes}, source-declared={has_declared_source}",
        )

    # ---- eval-1 ----
    if name == "user-quotes-attributed":
        u = "\n".join(user_doc(docs).values())
        marks = len(USER_QUOTE_MARK.findall(u))
        has_quotes = "「" in u or '"' in u
        return result(
            marks >= 3 and has_quotes,
            f"[用户原话] marks={marks}, quote-chars={has_quotes}",
        )
    if name == "motivation-translation-beyond-quotes":
        u = "\n".join(user_doc(docs).values())
        has_motivation = "动机" in u
        has_translation = any(k in u for k in ("→", "深层", "原话"))
        return result(
            has_motivation and has_translation,
            f"motivation={has_motivation}, translation-signals={has_translation}",
        )
    if name == "competitor-cross-reference-added":
        c = competitor_doc(docs)
        if not c:
            return result(False, "no competitor report file")
        cm = "\n".join(c.values())
        has_ref = re.search(
            r"随手记|鲨鱼|钱迹|微信记账本|支付宝|一木|Timi|替代|换成|改用", cm
        )
        return result(bool(has_ref), f"cross-reference={has_ref.group(0) if has_ref else None}")

    # ---- eval-2 ----
    if name == "opportunity-list-with-evidence":
        c = "\n".join(competitor_doc(docs).values())
        lines = c.splitlines()
        hits = 0
        for i, line in enumerate(lines):
            if "机会" not in line:
                continue
            window = "\n".join(lines[max(0, i - 3): i + 4])
            if SOURCE_MARK_RE.search(window):
                hits += 1
        return result(hits >= 1, f"opportunity lines with nearby source mark={hits}")
    if name == "tradeoff-decision-analysis":
        c = "\n".join(competitor_doc(docs).values())
        found = re.search(r"未必该抄|不该抄|该不该抄|不抄|明确不做|不做|取舍判断", c)
        return result(bool(found), f"tradeoff phrase={found.group(0) if found else None}")
    if name == "assumptions-listed-for-validation":
        u = "\n".join(user_doc(docs).values())
        has_list = ("待验证假设" in u) or ("假设清单" in u) or (u.count("假设") >= 2)
        return result(has_list, f"assumption-list signals={has_list}, 假设 count={u.count('假设')}")

    return result(False, f"unknown assertion: {name}")


def main():
    failures = 0
    for entry in sorted(os.listdir(BASE)):
        eval_dir = os.path.join(BASE, entry)
        meta_path = os.path.join(eval_dir, "eval_metadata.json")
        if not os.path.isfile(meta_path):
            continue
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
        for config in ("with_skill", "without_skill"):
            config_dir = os.path.join(eval_dir, config)
            run_dirs = sorted(
                p for p in os.listdir(config_dir) if re.match(r"run-\d+$", p)
            )
            if not run_dirs:
                continue
            run_dir = os.path.join(config_dir, run_dirs[0])
            docs = load_files(run_dir)
            results = [check(a["name"], docs, meta) for a in meta["assertions"]]
            summary = {
                "passed": sum(1 for r in results if r["passed"]),
                "failed": sum(1 for r in results if not r["passed"]),
                "total": len(results),
            }
            summary["pass_rate"] = round(summary["passed"] / summary["total"], 2) if summary["total"] else 0
            grading = {"expectations": results, "summary": summary}
            out_path = os.path.join(run_dir, "grading.json")
            with open(out_path, "w", encoding="utf-8") as fh:
                json.dump(grading, fh, ensure_ascii=False, indent=2)
            status = "PASS" if summary["failed"] == 0 else "FAIL"
            print(f"[{status}] {entry}/{config}: {summary['passed']}/{summary['total']}")
            for r in results:
                if not r["passed"]:
                    print(f"    - {r['text'][:60]}... | {r['evidence']}")
                    failures += 1
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
