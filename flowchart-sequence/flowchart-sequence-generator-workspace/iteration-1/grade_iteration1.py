#!/usr/bin/env python3
"""Grade iteration-1 eval outputs for flowchart-sequence-generator skill.

Generates grading.json for each run directory. Rules were written after a
manual read of all 6 outputs; each assertion maps to a check function that
returns (passed, evidence).
"""
import functools
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent


@functools.lru_cache(maxsize=None)
def mermaid_blocks(text):
    return re.findall(r"```mermaid\s*\n(.*?)```", text, re.DOTALL)


def mermaid_block_matches(text):
    """(block_content, block_start, fence_end) per mermaid block, in order.

    fence_end is the position just past the closing ```, so callers can slice
    the text right after a block without relying on text.index() (which would
    find the first occurrence of identical block content and mis-slice).
    """
    return [(m.group(1), m.start(1), m.end()) for m in
            re.finditer(r"```mermaid\s*\n(.*?)```", text, re.DOTALL)]


def load_run(eval_name, condition):
    d = BASE / eval_name / condition / "run-1" / "outputs"
    output = (d / "output.md").read_text(encoding="utf-8")
    log = (d / "interaction-log.md").read_text(encoding="utf-8") if (d / "interaction-log.md").exists() else ""
    return output, log


# ---------------- assertion checkers (return passed, evidence) ----------------

def check_three_diagrams_ordered(text):
    blocks = mermaid_blocks(text)
    if len(blocks) < 3:
        return False, f"只有 {len(blocks)} 个 mermaid 代码块，需要 3 个"
    b1, b2, b3 = blocks
    ok1 = "flowchart" in b1.splitlines()[0] and "subgraph" in b1
    ok2 = "flowchart" in b2.splitlines()[0] and ('-- "' in b2 or '-->|' in b2)
    ok3 = b3.splitlines()[0].startswith("sequenceDiagram")
    if not (ok1 and ok2 and ok3):
        return False, (f"顺序/类型不符：块1 flowchart+subgraph={ok1}（业务），"
                       f"块2 flowchart+动作标注={ok2}（交互），块3 sequenceDiagram={ok3}（时序）")
    return True, "3 个代码块按 业务流程图→交互流程图→时序图 顺序出现，类型匹配"


def check_swimlanes(text):
    blocks = mermaid_blocks(text)
    subs = max((b.count("subgraph") for b in blocks), default=0)
    if subs < 2:
        return False, f"泳道分组不足：最大 subgraph 数 = {subs}，需要 ≥2"
    return True, f"存在 {subs} 个 subgraph 角色泳道分组"


def check_specific_exception(text):
    hits = [k for k in ("库存不足", "优惠券过期", "超时") if k in text]
    if not hits:
        return False, "未找到具体失败原因（库存不足/优惠券过期/超时）"
    return True, "异常路径落到具体原因：" + "、".join(hits)


def check_shapes(text):
    blocks = mermaid_blocks(text)
    if not blocks:
        return False, "无 mermaid 块"
    allb = "\n".join(blocks)
    diamond = "{" in allb
    rect = "[" in allb
    if not (diamond and rect):
        return False, f"节点形状缺失：菱形={{}}={diamond}，圆角矩形=[]={rect}"
    return True, "菱形判断节点与矩形操作节点均存在"


def _is_interaction_block(b):
    """A flowchart block whose nodes are pages/modals (vs business actions).

    Business flowcharts use role swimlanes (subgraph) and action nodes that
    merely mention a page ("打开商品详情页"); interaction flowcharts name
    pages/modals and have no swimlanes. So: modals/toasts anywhere, or >=2
    "页"-named nodes in a block WITHOUT subgraphs.
    """
    if not b.lstrip().startswith(("flowchart", "graph")):
        return False
    # 泳道业务图优先排除：其动作节点也可能提及 Toast/弹窗（如"提示失败原因（Toast）"）
    if "subgraph" in b:
        return False
    if re.search(r"(弹窗|浮层|Modal|Toast|页面跳转)", b):
        return True
    return len(re.findall(r"[^]]*页[^]]*]", b)) >= 2


def _bare_edges(block):
    """Edges without a quoted label or a |label| pipe label."""
    bare = []
    for line in block.splitlines():
        line = line.strip()
        if "-->" not in line and "---" not in line:
            continue
        if '"' in line or "'" in line or re.search(r"\|[^|]*\|", line):
            continue
        bare.append(line)
    return bare


def check_flow_trigger_labels(text):
    blocks = mermaid_blocks(text)
    inter = [b for b in blocks if _is_interaction_block(b)]
    if not inter:
        return False, "未识别出交互流程图块（应为 flowchart 且节点为页面/弹窗）"
    for b in inter:
        bare = _bare_edges(b)
        if bare:
            return False, f"交互流程图有 {len(bare)} 条未标注触发动作的连线，示例：{bare[0][:60]}"
    return True, f"{len(inter)} 个交互流程图块的每条连线均标注了触发动作"


def check_toast_modal(text):
    blocks = mermaid_blocks(text)
    inter = [b for b in blocks if _is_interaction_block(b)]
    target = "\n".join(inter) if inter else text
    has_toast = bool(re.search(r"(Toast|提示|弹窗)", target))
    has_state = bool(re.search(r"(停留|保持|返回|跳转|状态|消失)", target))
    if has_toast and has_state:
        return True, "交互流程图包含 Toast/弹窗 及提示后的状态变化（停留/返回/跳转）"
    return False, f"Toast/弹窗 状态变化缺失：toast={has_toast} 状态迁移={has_state}"


def check_back_navigation(text):
    blocks = mermaid_blocks(text)
    inter = [b for b in blocks if _is_interaction_block(b)]
    target = "\n".join(inter) if inter else text
    if re.search(r"返回|上一页|back", target, re.I):
        return True, "交互流程图包含返回/上一页路径"
    return False, "交互流程图未包含返回上一页路径"


def check_page_list(text):
    if "页面清单" in text or "页面/弹窗" in text:
        return True, "存在页面清单（页面/弹窗名称 + 说明）"
    return False, "未找到页面清单（页面清单/页面/弹窗 表）"


def _lifeline_role(t):
    """Classify one lifeline token (the name after participant/actor).

    Matches per-token (not substring over the joined text) so short aliases
    like FE/BE/DB/WX classify correctly without false hits.
    """
    t = t.lower().strip()
    if t in ("user", "fe", "frontend", "app", "client", "ui", "web", "用户") \
            or "客户端" in t or "前端" in t:
        return "client"
    if t in ("be", "backend", "server", "service", "api", "后端") \
            or "服务" in t:
        return "backend"
    if t in ("db", "database", "data", "mysql", "redis", "wx", "wechat",
             "pay", "third", "数据库", "存储", "第三方", "支付", "微信"):
        return "data"
    return None


def check_sequence_lifelines(text):
    blocks = mermaid_blocks(text)
    seqs = [b for b in blocks if b.lstrip().startswith("sequenceDiagram")]
    if not seqs:
        return False, "无 sequenceDiagram 块"
    lifelines = re.findall(r"^\s*(?:participant|actor)\s+([^\s:]+)", seqs[0], re.M)
    if len(lifelines) < 4:
        return False, f"生命线仅 {len(lifelines)} 条，需要 ≥4"
    roles = {_lifeline_role(t) for t in lifelines}
    has_client, has_backend, has_data = (
        "client" in roles, "backend" in roles, "data" in roles)
    if not (has_client and has_backend and has_data):
        return False, (f"生命线角色不全：客户端={has_client} 后端={has_backend} "
                       f"数据库/第三方={has_data}，现有：{'、'.join(lifelines)}")
    return True, f"生命线 {len(lifelines)} 条且覆盖 客户端/后端/数据第三方：{'、'.join(lifelines)}"


def check_api_paths(text):
    found = re.findall(r"(?:POST|GET|PUT|DELETE|PATCH)\s+/[^\s}]+", text)
    if not found:
        return False, "时序图消息未标注接口路径（无 POST/GET /xxx 形式）"
    return True, "标注接口路径与参数，示例：" + found[0]


def check_success_failure(text):
    blocks = mermaid_blocks(text)
    seqs = [b for b in blocks if b.lstrip().startswith("sequenceDiagram")]
    if not seqs:
        return False, "无时序图可检查成功/失败场景"
    for b in seqs:
        if "alt" in b and "else" in b:
            return True, "时序图用 alt/else 覆盖成功与失败场景"
    for b in seqs:
        if "opt" in b:
            return True, "时序图用 opt 块表达失败分支"
    if len(seqs) >= 2:
        return True, f"{len(seqs)} 张时序图分别表达成功与失败场景"
    return False, "时序图未用 alt/else 或 opt 或分图表达成功与失败场景"


def check_no_plantuml(text):
    if "PlantUML" in text or "plantuml" in text.lower():
        return False, "出现了 PlantUML 相关内容"
    return True, "全部为 Mermaid 语法，无 PlantUML"


def check_text_after_each(text):
    matches = mermaid_block_matches(text)
    for i, (_, _, fence_end) in enumerate(matches):
        window = text[fence_end:fence_end + 400]
        if not any(k in window for k in ("核心路径", "说明", "清单", "关键交互")):
            return False, f"第 {i+1} 张图后 400 字内无配套文字说明"
    return True, f"{len(matches)} 张图均有配套文字说明（核心路径/页面清单/关键交互）"


def check_renderable(text):
    """Static fence/bracket checks plus a real mmdc render of every block.

    SKILL.md promises the diagrams paste-and-render as-is; only an actual
    render verifies that. Falls back to static checks when mmdc is absent.
    """
    if text.count("```") % 2 != 0:
        return False, f"代码围栏未闭合（``` 出现 {text.count('```')} 次）"
    blocks = mermaid_blocks(text)
    if not blocks:
        return False, "无 mermaid 块可渲染"
    for b in blocks:
        if b.count("{") != b.count("}"):
            return False, "mermaid 块内 {} 未配对"
    mmdc = Path("/tmp/mmdc-env/node_modules/.bin/mmdc")
    if not mmdc.exists():
        return True, "mmdc 未安装，仅静态检查（围栏闭合/括号配对）通过"
    tmp = Path("/tmp/mmdc-render-check")
    tmp.mkdir(exist_ok=True)
    for f in tmp.iterdir():
        f.unlink()
    for i, b in enumerate(blocks):
        src = tmp / f"b{i}.mmd"
        src.write_text(b.strip() + "\n", encoding="utf-8")
        try:
            r = subprocess.run(
                [str(mmdc), "-i", str(src), "-o", str(tmp / f"b{i}.png"), "-b", "white"],
                capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            return False, f"块{i+1} 渲染超时（120s）"
        if r.returncode != 0:
            return False, f"块{i+1} mmdc 渲染失败：{r.stderr.strip()[:150]}"
    return True, f"{len(blocks)} 个 mermaid 块全部通过 mmdc 实渲染"


def check_flowchart_syntax(text):
    blocks = mermaid_blocks(text)
    if not blocks:
        return False, "无 mermaid 块"
    first = blocks[0].lstrip()
    if not (first.startswith("flowchart") or first.startswith("graph")):
        return False, f"首块非 flowchart/graph：{first.splitlines()[0][:40]}"
    return True, "输出为 Mermaid flowchart 语法"


def check_key_steps(text, keys, timeout):
    missing = [k for k in keys if k not in text]
    if not any(v in text for v in timeout):
        missing.append(f"{timeout[0]}未处理")
    if missing:
        return False, f"草稿关键步骤缺失：{missing}"
    return True, f"草稿关键步骤全部保留（{'/'.join(keys)}/{timeout[0]}自动通过）"


def check_end_node(text):
    if "结束" in text or "完成" in text:
        return True, "包含结束/完成终止节点"
    return False, "未找到结束或完成节点"


def check_main_and_exception(text):
    if re.search(r"校验|错误|失败|不存在", text):
        return True, "包含主流程与异常路径（校验/错误/失败分支）"
    return False, "未找到异常路径（校验/错误/失败）"


def check_interaction_question(log):
    if not log:
        return False, "无 interaction-log.md，未向用户提问/确认推断"
    if re.search(r"请确认|确认|询问|问：|问题", log):
        return True, "interaction-log.md 记录了向用户确认推断并提问"
    return False, "interaction-log.md 存在但无提问内容"


# ---------------- per-eval assertion pipelines ----------------

PIPELINES = {
    "eval-1-order-checkout": [
        ("输出包含 3 张图：业务流程图、交互流程图、时序图，且按业务流程 → 交互流程 → 时序图的顺序排列", check_three_diagrams_ordered),
        ("业务流程图按角色分泳道（subgraph 分组），至少 2 个角色分组", check_swimlanes),
        ("业务流程图至少包含一条异常路径（库存不足/优惠券过期/支付超时任一），且异常原因具体到失败原因而非笼统\"失败\"", check_specific_exception),
        ("业务流程图使用菱形节点表示判断、圆角矩形表示操作", check_shapes),
        ("交互流程图中每个节点代表页面或弹窗，且每条连线标注了触发动作（如\"点击提交订单\"），无裸连线", check_flow_trigger_labels),
        ("交互流程图包含弹窗或 Toast 提示后的状态变化（如 Toast 后停留本页）", check_toast_modal),
        ("交互流程图包含返回上一页路径", check_back_navigation),
        ("交互流程图附页面清单（页面/弹窗名称 + 功能说明）", check_page_list),
        ("时序图使用 sequenceDiagram 语法，生命线至少包含用户/客户端、前端应用、后端服务、数据库/第三方，且角色语义完整", check_sequence_lifelines),
        ("时序图消息标注接口路径或关键参数（含 /api 或 POST/GET 等），而非空洞的\"请求数据\"", check_api_paths),
        ("时序图覆盖成功场景和失败场景（超时/校验不通过/库存不足任一）", check_success_failure),
        ("所有代码块为 Mermaid 语法（flowchart 或 sequenceDiagram），无 PlantUML", check_no_plantuml),
        ("每张图附带文字说明（核心路径说明或关键交互说明）", check_text_after_each),
        ("所有代码块严格遵守 Mermaid 语法，可直接复制渲染（mmdc 实渲染验证）", check_renderable),
    ],
    "eval-2-login-register": [
        ("一句话需求也要每类一张图：业务流程图（含泳道）、交互流程图（含动作标注）、时序图（sequenceDiagram），顺序与类型匹配", check_three_diagrams_ordered),
        ("图表覆盖登录或注册的主流程，且包含至少一条异常路径（密码错误/验证码错误/账号不存在等）", check_main_and_exception),
        ("交互流程图包含返回上一页路径", check_back_navigation),
        ("交互流程图附页面清单（页面/弹窗名称 + 功能说明）", check_page_list),
        ("输出中向用户提出了补充问题或确认推断（如询问第三方登录、验证码方式、失败重试等细节），而非直接产出完整方案", check_interaction_question, "log"),
        ("所有图表为 Mermaid 语法，无 PlantUML", check_no_plantuml),
        ("所有代码块可直接复制渲染（mmdc 实渲染验证）", check_renderable),
    ],
    "eval-3-refund-refinement": [
        ("输出使用 Mermaid flowchart 语法（flowchart 或 graph 开头）", check_flowchart_syntax),
        ("保留了草稿中的全部关键步骤：用户申请退款、客服审核、通过则打款、不通过则拒绝、7 天未处理自动通过", check_key_steps, "output",
         {"keys": ["申请", "审核", "打款", "拒绝"], "timeout": ["7 天", "7天"]}),
        ("决策点（客服审核、7 天未处理）使用菱形节点或等价判断结构", check_shapes),
        ("包含结束节点或终止状态", check_end_node),
        ("Mermaid 代码块结构完整且可直接渲染（mmdc 实渲染验证）", check_renderable),
    ],
}


def grade(eval_name, condition):
    try:
        output, log = load_run(eval_name, condition)
    except FileNotFoundError as e:
        run_dir = BASE / eval_name / condition / "run-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        summary = {"passed": 0, "failed": 0, "total": 0,
                   "pass_rate": 0.0, "error": str(e)}
        (run_dir / "grading.json").write_text(
            json.dumps({"expectations": [], "summary": summary}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return eval_name, condition, summary

    expectations = []
    for item in PIPELINES[eval_name]:
        text, fn = item[0], item[1]
        source = item[2] if len(item) > 2 else "output"
        kwargs = item[3] if len(item) > 3 else {}
        passed, evidence = fn(log if source == "log" else output, **kwargs)
        expectations.append({"text": text, "passed": passed, "evidence": evidence})
    total = len(expectations)
    passed_n = sum(1 for e in expectations if e["passed"])
    summary = {
        "passed": passed_n,
        "failed": total - passed_n,
        "total": total,
        "pass_rate": passed_n / total,
    }
    grading = {"expectations": expectations, "summary": summary}
    run_dir = BASE / eval_name / condition / "run-1"
    (run_dir / "grading.json").write_text(
        json.dumps(grading, ensure_ascii=False, indent=2), encoding="utf-8")
    return eval_name, condition, summary


if __name__ == "__main__":
    results = []
    for eval_name in PIPELINES:
        for condition in ("with_skill", "without_skill"):
            results.append(grade(eval_name, condition))
    print(f"{'eval':<26}{'condition':<14}{'passed':<8}{'total':<8}{'rate':<8}")
    for eval_name, condition, s in results:
        print(f"{eval_name:<26}{condition:<14}{s['passed']:<8}{s['total']:<8}{s['pass_rate']:.2f}")
