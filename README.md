# AI Product Manager Full-Process Agent Skills

A collection of Agent Skills designed for real-world product management tasks, covering the complete workflow from requirement discovery and competitive research to PRD creation, process design, interactive prototyping, acceptance criteria, and post-launch data review. A dedicated orchestration Skill connects the eight execution Skills, manages stage state and quality gates, and supports pausing and resuming the workflow.

In addition to the Skills themselves, this repository preserves evaluation cases, no-skill baselines, grading results, and iteration histories. This makes each Skill's impact traceable through reproducible, controlled comparisons.

## Project Highlights

- Designed and built **8 Agent Skills** spanning the end-to-end AI product workflow
- Added **1 workflow orchestration Skill** to route tasks, validate dependencies, track artifacts, and resume interrupted workflows
- Created a controlled evaluation suite covering **24 realistic scenarios** with with-skill and without-skill runs
- Achieved a **100% pass rate** for the latest version of all 8 Skills
- Improved the average pass rate by approximately **24 percentage points** over the no-skill baseline
- Used evaluation results to refine task decomposition, information clarification, scope control, and quality checks

## Workflow

```mermaid
flowchart LR
    O[Workflow Orchestrator] -. routes and validates .-> A
    A[Requirement Discovery] --> B[Competitive and User Insight]
    B --> C[PRD]
    C --> D[Business Flow / Interaction Flow / Sequence Diagram]
    D --> E[Interactive HTML Prototype]
    C --> F[Acceptance Criteria]
    E --> F
    F --> G[Launch]
    G --> H[Post-Launch Data Review]
```

## Orchestration Layer

[Run Product Workflow](workflow-orchestration/run-product-workflow/SKILL.md) is the control layer for the eight execution Skills. It can start from a vague product idea, continue from an existing PRD, or resume a saved project after launch data becomes available.

It provides:

- Stage routing and dependency checks across the complete product workflow
- Persistent workflow state, checkpoints, decisions, and artifact versions
- Quality gates and explicit user confirmation at key decision points
- Traceability from hypothesis to PRD feature, flow node, prototype page, acceptance criterion, and post-launch metric
- A safe pre-launch stopping point when real launch data is not yet available

## Skills

| Skill | Problem Addressed | Primary Outputs |
|---|---|---|
| [Requirement Discovery](requirement-discovery/requirement-discovery-generator/SKILL.md) | Turns vague ideas, user pain points, or business opportunities into testable problem definitions | Problem statements, critical assumptions, validation experiments |
| [Competitive & User Insight](competitive-user-insight/competitive-user-insight-generator/SKILL.md) | Analyzes the market, competitors, and target users before requirements are defined | Competitive analysis, user insights, product opportunities |
| [PRD Generator](prd/prd-generator/SKILL.md) | Creates or iterates product requirement documents through progressive clarification | Structured PRD, priorities, metrics, and acceptance requirements |
| [Flowchart & Sequence Generator](flowchart-sequence/flowchart-sequence-generator/SKILL.md) | Converts requirements into process artifacts that engineering and QA can use directly | Business flowcharts, interaction flows, sequence diagrams |
| [Interaction Flowchart Generator](interaction-flowchart/interaction-flowchart-generator/SKILL.md) | Maps page relationships, trigger actions, and navigation logic | Mermaid page-interaction flowchart |
| [Prototype Generator](prototype/prototype-generator/SKILL.md) | Turns a PRD or product description into a demonstrable interface | Dependency-free, single-file interactive HTML prototype |
| [Acceptance Criteria Generator](acceptance-criteria/acceptance-criteria-generator/SKILL.md) | Converts requirements into explicit, executable, and testable conditions | Given-When-Then acceptance checklist |
| [Post-Launch Data Review](post-launch-data-review/post-launch-data-review-generator/SKILL.md) | Validates launch goals and diagnoses issues in actual performance data | Hypothesis validation, anomaly diagnosis, optimization recommendations |

## Latest Evaluation Results

Each Skill is evaluated on three realistic scenarios with different levels of input completeness and task difficulty. Outputs from with-skill and without-skill runs are graded against assertions defined before evaluation.

| Skill | With Skill | Without Skill | Improvement |
|---|---:|---:|---:|
| [Requirement Discovery](requirement-discovery/requirement-discovery-workspace/iteration-1/benchmark.json) | 100% | 46% | +54 pp |
| [Competitive & User Insight](competitive-user-insight/competitive-user-insight-workspace/iteration-1/benchmark.json) | 100% | 69% | +31 pp |
| [PRD Generator](prd/prd-generator-workspace/iteration-2/benchmark.json) | 100% | 92% | +8 pp |
| [Flowchart & Sequence Generator](flowchart-sequence/flowchart-sequence-generator-workspace/iteration-1/benchmark.json) | 100% | 78% | +22 pp |
| [Interaction Flowchart Generator](interaction-flowchart/interaction-flowchart-workspace/iteration-3/benchmark.json) | 100% | 100% | 0 pp |
| [Prototype Generator](prototype/prototype-generator-workspace/iteration-2/benchmark.json) | 100% | 61% | +39 pp |
| [Acceptance Criteria Generator](acceptance-criteria/acceptance-criteria-generator-workspace/iteration-1/benchmark.json) | 100% | 61% | +39 pp |
| [Post-Launch Data Review](post-launch-data-review/post-launch-data-review-workspace/iteration-1/benchmark.json) | 100% | 100% | 0 pp |
| **Average** | **100%** | **~76%** | **~+24 pp** |

> `pp` means percentage points. The table uses the latest iteration of each Skill and rounds results to whole percentages. Full results are available in each module's `*-workspace/iteration-*/benchmark.json` file.

Requirement Discovery produced the largest gain at 54 percentage points. Prototype Generator and Acceptance Criteria Generator each improved by 39 percentage points. For modules where the baseline already reached 100%, pass rate alone does not capture incremental value; output structure, execution time, token usage, and cross-scenario consistency should also be considered.

## Evaluation Method

```text
Same task input
├── With Skill: run with the target SKILL.md loaded
└── Without Skill: run without the Skill as the baseline
        ↓
Grade against structured assertions
        ↓
Aggregate pass rate, execution time, tokens, and failure causes
        ↓
Refine the Skill from evaluation feedback and run the next iteration
```

An evaluation directory typically contains:

- `eval_metadata.json`: task and evaluation configuration
- `with_skill/`: outputs, grades, and timing from runs using the Skill
- `without_skill/`: baseline outputs, grades, and timing
- `benchmark.json` / `benchmark.md`: aggregated results and analysis
- `feedback.json`: improvement recommendations for the next iteration

## Design Principles

- **Clarify before generating:** Ask progressive follow-up questions when the input is incomplete instead of filling gaps without evidence
- **Keep responsibilities explicit:** Maintain clear boundaries among discovery, PRD creation, prototyping, and acceptance criteria
- **Deliver structured outputs:** Define a stable output format for each Skill so downstream tasks can reuse the result
- **Make quality measurable:** Translate quality requirements into assertions with explicit pass-or-fail outcomes
- **Enforce self-checks:** Validate completeness, edge cases, scope, and formatting before delivery
- **Iterate through evaluation:** Improve instructions based on observed failures rather than subjective judgment alone

## Repository Structure

```text
AI-Product-Manager-Full-Process-Agent-Skills/
├── workflow-orchestration/      # End-to-end routing, state, gates, and traceability
├── requirement-discovery/       # Requirement discovery
├── competitive-user-insight/    # Competitive analysis and user insight
├── prd/                         # PRD creation and iteration
├── flowchart-sequence/          # Business, interaction, and sequence diagrams
├── interaction-flowchart/       # Page-level interaction flowcharts
├── prototype/                   # Interactive HTML prototypes
├── acceptance-criteria/         # Acceptance criteria
└── post-launch-data-review/     # Post-launch data review
```

Each domain directory primarily contains two parts:

- `*-generator/`: the Skill definition and its supporting `evals/`, `references/`, or `scripts/`
- `*-workspace/`: iteration history, model outputs, grading results, and benchmarks

## Usage

1. For a complete workflow, open `workflow-orchestration/run-product-workflow/`. For a single task, select the relevant `*-generator/` directory.
2. Copy or link the complete directory containing `SKILL.md` into the skills directory required by an Agent Skills-compatible tool.
3. Describe the task in natural language. The agent loads and follows the Skill when the request matches the trigger conditions in its `description`.

Example prompts:

```text
Take this product idea through the complete product management workflow. Pause before post-launch review and save the state so I can resume after launch.
```

```text
Continue this project from the reviewed PRD, reuse approved artifacts, and generate the remaining workflow deliverables.
```

```text
Assess whether a pet health management app addresses a problem worth solving.
```

```text
Turn this PRD into a clickable, single-file HTML prototype.
```

```text
Convert this feature into Given-When-Then acceptance criteria.
```

## Notes

- Evaluation results in this repository come from specific models, task inputs, and grading assertions. They demonstrate the outcomes of these controlled experiments and do not guarantee identical performance across every model or scenario.
- Some workspaces preserve multiple evaluation iterations. The summary table consistently uses the latest available version of each Skill.
- The 8-Skill benchmark table covers the execution Skills. The orchestration Skill has a separate three-scenario evaluation set for full-flow, midstream-entry, and post-launch-resume behavior.
