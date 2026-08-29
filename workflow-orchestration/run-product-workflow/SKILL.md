---
name: run-product-workflow
description: 编排 AI 产品经理端到端工作流，把模糊想法或已有产品材料路由到需求发现、竞品与用户洞察、PRD、全局流程图、页面交互流程、HTML 原型、验收标准和上线数据复盘 8 个专业 Skill，并维护阶段状态、产物交接、确认门、追踪矩阵、回退重跑与断点续跑。当用户提出「从想法做到可交付」「完整产品流程」「端到端产品工作流」「继续上次的产品项目」「从已有 PRD 补齐流程图/原型/验收」「上线后继续复盘」或希望一次规划多个产品阶段时必须使用，即使用户没有说“编排”。如果用户只需要一个明确的单阶段产物，应直接使用对应专业 Skill，不要触发本技能。
compatibility: 需要文件系统读写权限，并能访问本项目中的 8 个专业 Skill。
---

# AI 产品端到端工作流编排器

## 目标与边界

本技能是控制层，不替代专业 Skill 的内容能力。它负责：

1. 识别用户当前处于产品流程的哪个阶段。
2. 只加载并执行当前阶段对应的专业 Skill。
3. 把已确认的上游产物作为下游输入，避免重复追问。
4. 维护可恢复的工作流状态、版本、决策和产物路径。
5. 在关键质量门暂停，获得用户确认后再继续。
6. 生成从假设到功能、页面、验收和指标的追踪矩阵。

本技能不执行真实发布、部署或上线操作。交付上线包后，若没有真实上线数据，状态必须停在 `waiting_user`；不得为了“跑完全流程”编造上线结果或业务数据。

## 依赖资源

开始前读取 [references/stage-contracts.md](references/stage-contracts.md)，了解各阶段输入、输出、质量门和追踪 ID。

状态文件通过 [scripts/workflow_state.py](scripts/workflow_state.py) 初始化、更新、校验和失效传播。状态结构见 [references/workflow-state.schema.json](references/workflow-state.schema.json)。

专业 Skill 的项目内默认路径：

| 阶段 | Skill | 项目根目录相对路径 |
|---|---|---|
| 需求发现 | `requirement-discovery` | `requirement-discovery/requirement-discovery-generator/SKILL.md` |
| 竞品与用户洞察 | `competitive-user-insight` | `competitive-user-insight/competitive-user-insight-generator/SKILL.md` |
| PRD | `prd-generator` | `prd/prd-generator/SKILL.md` |
| 全局流程设计 | `flowchart-sequence-generator` | `flowchart-sequence/flowchart-sequence-generator/SKILL.md` |
| 页面交互流程 | `interaction-flowchart-generator` | `interaction-flowchart/interaction-flowchart-generator/SKILL.md` |
| HTML 原型 | `prototype-generator` | `prototype/prototype-generator/SKILL.md` |
| 验收标准 | `acceptance-criteria-generator` | `acceptance-criteria/acceptance-criteria-generator/SKILL.md` |
| 上线数据复盘 | `post-launch-data-review-generator` | `post-launch-data-review/post-launch-data-review-generator/SKILL.md` |

每次只读取当前阶段的 `SKILL.md`，并完整遵循其专业规则。若项目路径不同，先按 Skill 名搜索；找不到依赖时将当前阶段标为 `blocked`，明确缺少的 Skill，不要自行复制其能力。

## 工作流阶段

固定阶段顺序：

```text
requirement-discovery
→ competitive-user-insight
→ prd
→ flowchart-sequence
→ interaction-flowchart
→ prototype
→ acceptance-criteria
→ post-launch-data-review
```

两个流程图阶段的职责不同：

- `flowchart-sequence` 负责面向研发的业务流程、交互概览和系统时序三图。
- `interaction-flowchart` 基于已确认的 PRD 和全局流程，精修页面级跳转关系并渲染 PNG，作为原型的直接输入。

## 统一入口

### 1. 判断运行模式

按以下优先级识别：

1. **恢复模式**：用户要求“继续、恢复、接着做”，或输入目录存在 `.workflow/workflow-state.json`。读取并校验状态，从首个 `pending`、`stale`、`failed` 或等待处理的阶段继续。
2. **已有材料模式**：用户提供 PRD、流程图、原型、AC、状态文件或上线数据。盘点材料并判断可信起点，不重复生成已确认产物。
3. **新项目模式**：只有想法、痛点或业务机会。从 `requirement-discovery` 开始。
4. **指定阶段模式**：用户明确只要求跑到某阶段。记录 `target_stage`，达到后暂停，不把后续阶段标为完成。

### 2. 新项目一次性收集

首次只收集编排层必需信息：

- 项目或产品名称
- 一句话目标/问题
- 已有材料及路径
- 期望终点（PRD、交付开发测试、或上线复盘）
- 输出目录；未指定时使用 `<产品名>-workflow/`

专业内容的澄清留给当前阶段 Skill。不要在编排层提前重复询问全部需求细节。

### 3. 盘点已有材料

对每份材料记录：文件路径、版本、是否经用户确认、可以覆盖哪个阶段、是否存在冲突。只有用户明确说明“已评审/已定稿”，或状态文件记录质量门通过的材料，才可作为已完成阶段跳过上游工作。

未确认材料只能作为输入，不能直接把阶段标成 `completed`。

## 初始化工作目录

创建以下结构；已有目录不得覆盖，新增版本文件：

```text
<output-dir>/
├── .workflow/workflow-state.json
├── 00-intake/project-brief.md
├── 01-discovery/
├── 02-insight/
├── 03-prd/
├── 04-flow-design/
├── 05-interaction-flow/
├── 06-prototype/
├── 07-acceptance/
├── 08-handoff/
└── 09-post-launch-review/
```

初始化状态：

```bash
python scripts/workflow_state.py init \
  --state <output-dir>/.workflow/workflow-state.json \
  --project "<产品名>" \
  --goal "<一句话目标>"
```

把输入材料清单、用户目标、运行模式和目标阶段写入 `00-intake/project-brief.md`。

## 阶段执行循环

每个阶段都按同一循环执行：

1. **读取状态**：运行 `workflow_state.py validate`，确认当前阶段和上游状态。
2. **检查输入契约**：只使用已确认且未失效的上游产物。缺输入时状态记为 `waiting_user`，列出最少必要问题。
3. **加载专业 Skill**：完整读取当前阶段 `SKILL.md`，按其规则执行；编排器只补充输出目录、文件名、上游路径和已确认事实。
4. **保存版本化产物**：默认不覆盖旧版本。首次使用规范文件名，重跑使用 `-v2`、`-v3`。
5. **执行质量门**：按 `stage-contracts.md` 检查。未通过先修复；无法修复则保持 `failed` 或 `blocked`，不得进入下游。
6. **请求确认**：专业 Skill 要求确认时必须暂停。可以合并相邻阶段的重复问题，但不能把未确认推断变成事实。
7. **更新状态**：记录输入、输出、质量门、确认结果、决定、未解决问题和下一步。
8. **进入下一阶段**：只在质量门通过且必要确认完成后推进。

示例更新：

```bash
python scripts/workflow_state.py update \
  --state <output-dir>/.workflow/workflow-state.json \
  --stage prd \
  --status completed \
  --gate passed \
  --approved true \
  --input 01-discovery/需求洞察-产品名.md \
  --input 02-insight/用户洞察-产品名.md \
  --output 03-prd/PRD-产品名.md \
  --next-action "生成全局流程图"
```

## 确认门

### G1：问题与机会确认

需求发现、竞品分析和用户洞察完成后，确认目标用户、核心问题、关键假设、证据和机会方向。未确认前不进入 PRD。

### G2：产品范围确认

PRD 完成后，确认 Must/Should/Could/Won't、成功指标、关键业务规则和暂缓项。未确认前不生成详细流程和原型。

### G3：流程与页面确认

全局流程和页面交互图完成后，确认页面清单、主流程、异常分支和跳转关系。若 PRD 未变化，已确认的页面级交互图可以满足 `prototype-generator` 的“流程图前置确认”，无需重新绘制；仍需让用户确认原型页面范围。

### G4：交付范围确认

原型和 AC 完成后，核对所有非 Won't 功能是否有流程、页面、AC 和指标映射。生成 `traceability-matrix.md` 与 `launch-handoff.md`。

### G5：复盘输入确认

只有真实上线范围、时间、目标/假设、实际数据、基线或对照口径齐备后，才进入上线数据复盘。缺少次月等尚未成熟指标时标为“无法验证”，不得推算或编造。

用户明确要求快速模式时，可以合并确认轮次；任何强制确认的跳过都必须由用户明确授权，并在状态和交接报告中记录原因与风险。

## 产物交接与追踪

每个阶段结束时保留三类信息：

1. **事实**：用户确认或材料直接提供。
2. **证据**：用户原话、竞品实际功能、公开数据和文件路径。
3. **推断**：继续保留 `（AI建议补充）`、`[推理分析]` 等来源标记，未经确认不得升级为事实。

统一 ID：

- `H1...`：核心假设或机会
- `F1...`：PRD 功能
- `P1...`：页面/浮层
- `E1...`：埋点事件或指标
- `AC-F1-01...`：验收标准

在 `08-handoff/traceability-matrix.md` 生成：

```text
假设/机会 → PRD 功能 → 流程节点 → 页面/原型 → 验收标准 → 埋点/指标
```

任何 Must 功能存在断链都不能把 G4 标为通过。Should/Could 的断链可记录为明确豁免，但需写明负责人和补齐时点。

## 跳过、回退、重跑与续跑

### 跳过

- 需求发现或竞品与用户洞察只有在用户提供等价、已确认材料时可跳过。
- PRD 是流程、原型和 AC 的核心依赖，不得无条件跳过。
- 用户可豁免流程图，但必须在交接报告记录无法追踪的风险。
- 没有上线数据时跳过复盘不算完成，应进入 `waiting_user`。

### 回退与失效传播

上游变更后不删除旧产物，先标记下游为 `stale`：

```bash
python scripts/workflow_state.py invalidate \
  --state <output-dir>/.workflow/workflow-state.json \
  --from-stage prd \
  --reason "用户调整 Must 功能与核心流程"
```

PRD 变更通常使全局流程、页面交互、原型、AC、交接包和复盘失效。重新生成时创建新版本，并在 history 中保留原因。

### 断点续跑

续跑时：

1. 校验状态文件。
2. 检查记录的产物是否仍存在。
3. 找到最早的 `pending`、`stale`、`failed` 或等待用户处理的阶段。
4. 只执行该阶段及其后续必要阶段，不重跑已确认且未失效的上游。

## 失败处理

- 信息不足是 `waiting_user`，不是 `failed`。
- 专业 Skill、脚本或输入文件缺失是 `blocked`。
- 产物只生成一部分时阶段不能标为 `completed`。
- Mermaid/图表渲染失败按专业 Skill 的重试规则处理；仍失败则记录错误，不得假装已交付。
- 质量门失败不得静默跳过，只能修复或由用户明确豁免。
- 多份材料冲突时列出冲突、来源和影响，等待用户决定使用哪一版。

## 完成标准

### 上线前交付完成

- 需求、洞察、PRD、流程、页面交互、原型和 AC 已通过质量门或有用户明确豁免。
- Must 功能在追踪矩阵中无断链。
- `launch-handoff.md` 列出版本、产物、未决项、风险和上线后需采集的数据。
- 工作流状态为 `waiting_user`，检查点原因为 `waiting_for_launch_data`。

### 全流程完成

- 用户提供真实上线数据。
- 复盘报告及图表完成。
- 每条核心假设都有“支持、部分支持、证伪或无法验证”的结论。
- 优化建议回写为下一轮 PRD 决策，状态为 `completed`。

## 每次回复格式

进行中的回复保持简洁，固定包含：

```markdown
当前阶段：<阶段名>（<状态>）
已确认输入：<文件或事实>
本阶段产物：<路径；未生成则写“待生成”>
需要你确认：<最多 3 项；没有则写“无”>
下一步：<动作>
```

完成或暂停时追加工作流概览：每个阶段状态、主要产物、待补数据和恢复方式。
