# PM Skills：AI 产品经理端到端工作流

一套面向产品经理真实工作场景设计的 Agent Skills，覆盖从需求发现、竞品与用户洞察，到 PRD、流程设计、交互原型、验收标准和上线数据复盘的完整产品流程。

项目不仅提供 Skill 本身，还为每个 Skill 保留了评测用例、无 Skill 基线、评分结果和迭代记录，用可复现的对照评测验证实际效果。

## 项目成果

- 设计并开发 **8 个 Agent Skills**，串联完整 AI 产品工作流
- 搭建 **24 个真实场景**的 with-skill / without-skill 对照评测体系
- 8 个 Skill 最新版本的评测通过率均达到 **100%**
- 相比无 Skill 基线，平均通过率提升约 **24 个百分点**
- 通过评测驱动迭代，持续优化任务拆解、信息澄清、范围控制和质量自检机制

## 工作流

```mermaid
flowchart LR
    A[需求发现] --> B[竞品与用户洞察]
    B --> C[PRD]
    C --> D[业务流程图 / 交互流程图 / 时序图]
    D --> E[HTML 交互原型]
    C --> F[验收标准]
    E --> F
    F --> G[上线]
    G --> H[数据复盘]
```

## Skills 一览

| Skill | 解决的问题 | 核心产出 |
|---|---|---|
| [Requirement Discovery](requirement-discovery/requirement-discovery-generator/SKILL.md) | 将模糊想法、用户痛点或业务机会转化为可验证的问题 | 问题陈述、关键假设、验证实验 |
| [Competitive & User Insight](competitive-user-insight/competitive-user-insight-generator/SKILL.md) | 在需求定义前完成市场、竞品和目标用户分析 | 竞品分析、用户洞察、产品机会 |
| [PRD Generator](prd/prd-generator/SKILL.md) | 通过渐进式问答创建或迭代产品需求文档 | 结构化 PRD、优先级、指标与验收要求 |
| [Flowchart & Sequence Generator](flowchart-sequence/flowchart-sequence-generator/SKILL.md) | 将需求转化为研发和测试可直接使用的流程表达 | 业务流程图、交互流程图、时序图 |
| [Interaction Flowchart Generator](interaction-flowchart/interaction-flowchart-generator/SKILL.md) | 梳理页面关系、触发动作和跳转逻辑 | Mermaid 页面交互流程图 |
| [Prototype Generator](prototype/prototype-generator/SKILL.md) | 将 PRD 或需求描述落地为可演示界面 | 无外部依赖的单文件 HTML 交互原型 |
| [Acceptance Criteria Generator](acceptance-criteria/acceptance-criteria-generator/SKILL.md) | 将需求转化为明确、可执行、可测试的验收条件 | Given-When-Then 验收清单 |
| [Post-Launch Data Review](post-launch-data-review/post-launch-data-review-generator/SKILL.md) | 验证上线目标并定位实际数据中的问题 | 假设验证、异常诊断、优化建议 |

## 最新评测结果

每个 Skill 使用 3 个不同信息完整度和任务难度的真实场景进行对照测试，分别记录使用 Skill 与不使用 Skill 时的输出，并依据预先定义的断言进行评分。

| Skill | With Skill | Without Skill | 提升 |
|---|---:|---:|---:|
| [Requirement Discovery](requirement-discovery/requirement-discovery-workspace/iteration-1/benchmark.json) | 100% | 46% | +54 pp |
| [Competitive & User Insight](competitive-user-insight/competitive-user-insight-workspace/iteration-1/benchmark.json) | 100% | 69% | +31 pp |
| [PRD Generator](prd/prd-generator-workspace/iteration-2/benchmark.json) | 100% | 92% | +8 pp |
| [Flowchart & Sequence Generator](flowchart-sequence/flowchart-sequence-generator-workspace/iteration-1/benchmark.json) | 100% | 78% | +22 pp |
| [Interaction Flowchart Generator](interaction-flowchart/interaction-flowchart-workspace/iteration-3/benchmark.json) | 100% | 100% | 0 pp |
| [Prototype Generator](prototype/prototype-generator-workspace/iteration-2/benchmark.json) | 100% | 61% | +39 pp |
| [Acceptance Criteria Generator](acceptance-criteria/acceptance-criteria-generator-workspace/iteration-1/benchmark.json) | 100% | 61% | +39 pp |
| [Post-Launch Data Review](post-launch-data-review/post-launch-data-review-workspace/iteration-1/benchmark.json) | 100% | 100% | 0 pp |
| **平均** | **100%** | **约 76%** | **约 +24 pp** |

> `pp` 表示百分点。表中数据取各 Skill 最新迭代版本，并四舍五入为整数；完整结果可在各模块的 `*-workspace/iteration-*/benchmark.json` 中查看。

其中，需求发现模块相对基线提升 54 个百分点；交互原型与验收标准模块均提升 39 个百分点。对于基线已达到 100% 的模块，仅看通过率无法体现 Skill 的增量，还需结合输出结构、耗时、Token 和跨场景一致性判断。

## 评测方法

```text
同一任务输入
├── With Skill：加载目标 SKILL.md 后执行
└── Without Skill：不加载 Skill，作为基线执行
        ↓
结构化断言评分
        ↓
汇总通过率、耗时、Token 与失败原因
        ↓
根据反馈迭代 Skill，再运行下一轮评测
```

每个评测目录通常包含：

- `eval_metadata.json`：任务和评测配置
- `with_skill/`：使用 Skill 的输出、评分和耗时
- `without_skill/`：无 Skill 基线输出、评分和耗时
- `benchmark.json` / `benchmark.md`：聚合结果与分析
- `feedback.json`：用于下一轮迭代的改进建议

## 设计原则

- **先澄清再生成**：信息不足时进行渐进式追问，减少无依据补全
- **阶段职责清晰**：需求发现、PRD、原型和验收标准各自保持明确边界
- **结构化交付**：每个 Skill 都定义固定产出结构，便于下游继续使用
- **结果可验证**：将质量要求转化为可判断通过或失败的评测断言
- **强制质量自检**：交付前检查完整性、异常场景、范围和格式规范
- **评测驱动迭代**：根据真实失败案例优化指令，而不是依赖主观判断

## 项目结构

```text
pm-skills/
├── requirement-discovery/       # 需求发现
├── competitive-user-insight/    # 竞品与用户洞察
├── prd/                         # PRD 创建与迭代
├── flowchart-sequence/          # 业务流程图、交互流程图与时序图
├── interaction-flowchart/       # 页面交互流程图
├── prototype/                   # HTML 交互原型
├── acceptance-criteria/         # 验收标准
└── post-launch-data-review/     # 上线数据复盘
```

每个业务目录主要由两部分组成：

- `*-generator/`：Skill 定义，以及相关的 `evals/`、`references/` 或 `scripts/`
- `*-workspace/`：历次评测数据、模型输出、评分结果和 benchmark

## 使用方式

1. 选择需要的 Skill，进入对应的 `*-generator/` 目录。
2. 将包含 `SKILL.md` 的完整目录复制或链接到支持 Agent Skills 的工具所要求的 skills 目录中。
3. 使用自然语言描述任务；当请求符合 `description` 中的触发条件时，Agent 会加载并执行对应 Skill。

示例请求：

```text
帮我分析一下宠物健康管理 App 这个想法值不值得做。
```

```text
根据这份 PRD 生成可点击的单文件 HTML 交互原型。
```

```text
把这个功能整理成 Given-When-Then 格式的验收标准。
```

## 说明

- 仓库中的评测结果来自特定模型、任务输入和评分断言，仅用于展示本项目的对照实验结果，不代表所有模型或场景下都能得到相同表现。
- 部分 workspace 保留多轮迭代记录，表格统一采用当前最新版本的数据。
