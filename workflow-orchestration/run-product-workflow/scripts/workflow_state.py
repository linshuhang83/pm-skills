#!/usr/bin/env python3
"""Create and maintain resumable state for the AI product workflow."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"

STAGES = [
    "requirement-discovery",
    "competitive-user-insight",
    "prd",
    "flowchart-sequence",
    "interaction-flowchart",
    "prototype",
    "acceptance-criteria",
    "post-launch-data-review",
]

STAGE_SKILLS = {
    "requirement-discovery": "requirement-discovery",
    "competitive-user-insight": "competitive-user-insight",
    "prd": "prd-generator",
    "flowchart-sequence": "flowchart-sequence-generator",
    "interaction-flowchart": "interaction-flowchart-generator",
    "prototype": "prototype-generator",
    "acceptance-criteria": "acceptance-criteria-generator",
    "post-launch-data-review": "post-launch-data-review-generator",
}

WORKFLOW_STATUSES = {
    "pending",
    "in_progress",
    "waiting_user",
    "completed",
    "failed",
    "blocked",
}

STAGE_STATUSES = WORKFLOW_STATUSES | {"skipped", "stale"}
GATE_STATUSES = {"not_run", "passed", "failed", "waived"}
CONFIRMATION_STATUSES = {
    "not_required",
    "pending",
    "approved",
    "rejected",
    "waived",
}

DIRECT_DEPENDENTS = {
    "requirement-discovery": {"competitive-user-insight", "prd"},
    "competitive-user-insight": {"prd"},
    "prd": {
        "flowchart-sequence",
        "interaction-flowchart",
        "prototype",
        "acceptance-criteria",
        "post-launch-data-review",
    },
    "flowchart-sequence": {"interaction-flowchart", "prototype", "acceptance-criteria"},
    "interaction-flowchart": {"prototype", "acceptance-criteria"},
    "prototype": {"acceptance-criteria"},
    "acceptance-criteria": set(),
    "post-launch-data-review": set(),
}


class StateError(ValueError):
    """Raised when workflow state is invalid."""


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"[^\w\-\u4e00-\u9fff]+", "", value)
    return value.strip("-") or "product-workflow"


def load_state(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            state = json.load(handle)
    except FileNotFoundError as exc:
        raise StateError(f"State file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise StateError(f"State file is not valid JSON: {exc}") from exc
    if not isinstance(state, dict):
        raise StateError("State root must be a JSON object")
    return state


def atomic_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        handle.write(payload)
        temp_name = handle.name
    os.replace(temp_name, path)


def empty_stage(stage: str, timestamp: str) -> dict[str, Any]:
    return {
        "skill": STAGE_SKILLS[stage],
        "status": "pending",
        "attempt": 0,
        "inputs": [],
        "outputs": [],
        "quality_gate": {"status": "not_run", "failed_checks": []},
        "confirmation": {"status": "not_required", "reason": ""},
        "notes": [],
        "error": None,
        "updated_at": timestamp,
    }


def create_state(
    project: str,
    goal: str,
    confirmation_mode: str,
    target_stage: str | None,
) -> dict[str, Any]:
    timestamp = now_iso()
    date_code = datetime.now().strftime("%Y%m%d")
    stages = {stage: empty_stage(stage, timestamp) for stage in STAGES}
    stages[STAGES[0]]["status"] = "in_progress"
    stages[STAGES[0]]["attempt"] = 1
    return {
        "schema_version": SCHEMA_VERSION,
        "workflow_id": f"{slugify(project)}-{date_code}",
        "project_name": project.strip(),
        "goal": goal.strip(),
        "status": "in_progress",
        "current_stage": STAGES[0],
        "target_stage": target_stage,
        "revision": 1,
        "policy": {
            "confirmation_mode": confirmation_mode,
            "preserve_versions": True,
        },
        "stages": stages,
        "decisions": [],
        "blockers": [],
        "next_action": "完成需求发现阶段",
        "checkpoint": {
            "resume_from": STAGES[0],
            "reason": "workflow_initialized",
        },
        "history": [
            {
                "at": timestamp,
                "action": "initialize",
                "stage": STAGES[0],
                "revision": 1,
                "details": "创建端到端产品工作流",
            }
        ],
        "created_at": timestamp,
        "updated_at": timestamp,
    }


def validate_relative_path(value: str, label: str, errors: list[str]) -> None:
    path = Path(value)
    if path.is_absolute():
        errors.append(f"{label} must use a workflow-relative path: {value}")
    if ".." in path.parts:
        errors.append(f"{label} must not escape the workflow directory: {value}")


def validate_state(
    state: dict[str, Any],
    state_path: Path | None = None,
    check_files: bool = False,
) -> list[str]:
    errors: list[str] = []
    required = {
        "schema_version",
        "workflow_id",
        "project_name",
        "goal",
        "status",
        "current_stage",
        "revision",
        "policy",
        "stages",
        "decisions",
        "blockers",
        "checkpoint",
        "history",
        "updated_at",
    }
    missing = sorted(required - state.keys())
    if missing:
        errors.append(f"Missing root fields: {', '.join(missing)}")

    if state.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if state.get("status") not in WORKFLOW_STATUSES:
        errors.append(f"Invalid workflow status: {state.get('status')}")
    current_stage = state.get("current_stage")
    if current_stage is not None and current_stage not in STAGES:
        errors.append(f"Invalid current_stage: {current_stage}")
    target_stage = state.get("target_stage")
    if target_stage is not None and target_stage not in STAGES:
        errors.append(f"Invalid target_stage: {target_stage}")
    if not isinstance(state.get("revision"), int) or state.get("revision", 0) < 1:
        errors.append("revision must be a positive integer")

    policy = state.get("policy", {})
    if policy.get("confirmation_mode") not in {"standard", "fast"}:
        errors.append("policy.confirmation_mode must be standard or fast")
    if policy.get("preserve_versions") is not True:
        errors.append("policy.preserve_versions must be true")

    stages = state.get("stages")
    if not isinstance(stages, dict):
        errors.append("stages must be an object")
        return errors
    missing_stages = [stage for stage in STAGES if stage not in stages]
    extra_stages = [stage for stage in stages if stage not in STAGES]
    if missing_stages:
        errors.append(f"Missing stages: {', '.join(missing_stages)}")
    if extra_stages:
        errors.append(f"Unknown stages: {', '.join(extra_stages)}")

    workflow_root = state_path.parent.parent if state_path else None
    seen_outputs: set[str] = set()
    for stage in STAGES:
        item = stages.get(stage)
        if not isinstance(item, dict):
            continue
        if item.get("skill") != STAGE_SKILLS[stage]:
            errors.append(f"{stage}.skill must be {STAGE_SKILLS[stage]}")
        status = item.get("status")
        if status not in STAGE_STATUSES:
            errors.append(f"Invalid status for {stage}: {status}")
        gate = item.get("quality_gate", {})
        if gate.get("status") not in GATE_STATUSES:
            errors.append(f"Invalid quality gate for {stage}: {gate.get('status')}")
        confirmation = item.get("confirmation", {})
        if confirmation.get("status") not in CONFIRMATION_STATUSES:
            errors.append(
                f"Invalid confirmation status for {stage}: {confirmation.get('status')}"
            )
        outputs = item.get("outputs", [])
        if status == "completed":
            if gate.get("status") not in {"passed", "waived"}:
                errors.append(f"Completed stage {stage} must pass or waive its quality gate")
            if not outputs:
                errors.append(f"Completed stage {stage} must record at least one output")
        for index, input_path in enumerate(item.get("inputs", [])):
            if not isinstance(input_path, str):
                errors.append(f"{stage}.inputs[{index}] must be a string")
                continue
            validate_relative_path(input_path, f"{stage}.inputs[{index}]", errors)
        for index, artifact in enumerate(outputs):
            if not isinstance(artifact, dict):
                errors.append(f"{stage}.outputs[{index}] must be an object")
                continue
            artifact_path = artifact.get("path")
            if not isinstance(artifact_path, str) or not artifact_path:
                errors.append(f"{stage}.outputs[{index}].path is required")
                continue
            validate_relative_path(artifact_path, f"{stage}.outputs[{index}].path", errors)
            if artifact_path in seen_outputs:
                errors.append(f"Duplicate output path: {artifact_path}")
            seen_outputs.add(artifact_path)
            if check_files and workflow_root and not (workflow_root / artifact_path).exists():
                errors.append(f"Recorded output does not exist: {artifact_path}")

    if state.get("status") == "completed":
        final_stage = stages.get("post-launch-data-review", {})
        if final_stage.get("status") != "completed":
            errors.append("Completed workflow requires completed post-launch-data-review")
    return errors


def save_mutation(
    path: Path,
    state: dict[str, Any],
    action: str,
    stage: str | None,
    details: str,
) -> None:
    state["revision"] = int(state.get("revision", 0)) + 1
    timestamp = now_iso()
    state["updated_at"] = timestamp
    state.setdefault("history", []).append(
        {
            "at": timestamp,
            "action": action,
            "stage": stage,
            "revision": state["revision"],
            "details": details,
        }
    )
    errors = validate_state(state, path, check_files=False)
    if errors:
        raise StateError("; ".join(errors))
    atomic_write(path, state)


def add_unique(values: list[str], additions: list[str]) -> list[str]:
    result = list(values)
    for value in additions:
        if value not in result:
            result.append(value)
    return result


def confirmation_from_cli(value: str | None) -> str | None:
    if value is None:
        return None
    return {
        "true": "approved",
        "false": "rejected",
        "pending": "pending",
        "waived": "waived",
        "not_required": "not_required",
    }[value]


def find_next_stage(state: dict[str, Any], after_stage: str) -> str | None:
    start = STAGES.index(after_stage) + 1
    for stage in STAGES[start:]:
        if state["stages"][stage]["status"] in {
            "pending",
            "stale",
            "failed",
            "blocked",
            "waiting_user",
        }:
            return stage
    return None


def transitive_dependents(stage: str) -> set[str]:
    result: set[str] = set()
    stack = list(DIRECT_DEPENDENTS[stage])
    while stack:
        item = stack.pop()
        if item in result:
            continue
        result.add(item)
        stack.extend(DIRECT_DEPENDENTS[item])
    return result


def cmd_init(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    if path.exists():
        raise StateError(f"Refusing to overwrite existing state: {path}")
    state = create_state(args.project, args.goal, args.confirmation_mode, args.target_stage)
    errors = validate_state(state, path)
    if errors:
        raise StateError("; ".join(errors))
    atomic_write(path, state)
    print(path)


def cmd_validate(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    errors = validate_state(load_state(path), path, check_files=args.check_files)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"VALID: {path}")


def cmd_update(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    state = load_state(path)
    stage_data = state["stages"][args.stage]

    if args.status == "skipped" and not args.note:
        raise StateError("A skipped stage requires --note with the reason")
    if args.status == "completed":
        effective_gate = args.gate or stage_data["quality_gate"]["status"]
        effective_outputs = stage_data["outputs"] or args.output
        if effective_gate not in {"passed", "waived"}:
            raise StateError("A completed stage requires --gate passed or --gate waived")
        if not effective_outputs:
            raise StateError("A completed stage requires at least one --output")

    stage_data["status"] = args.status
    if args.status == "in_progress":
        stage_data["attempt"] = int(stage_data.get("attempt", 0)) + 1
    stage_data["inputs"] = add_unique(stage_data.get("inputs", []), args.input)

    confirmation = confirmation_from_cli(args.approved)
    approved_output = confirmation in {"approved", "waived"}
    existing_paths = {item["path"] for item in stage_data.get("outputs", [])}
    for output_path in args.output:
        if output_path in existing_paths:
            continue
        stage_data.setdefault("outputs", []).append(
            {
                "type": args.output_type or args.stage,
                "path": output_path,
                "version": max(1, int(args.output_version)),
                "approved": approved_output,
            }
        )
        existing_paths.add(output_path)

    if args.gate:
        stage_data["quality_gate"]["status"] = args.gate
    if args.failed_check:
        stage_data["quality_gate"]["failed_checks"] = args.failed_check
    elif args.gate == "passed":
        stage_data["quality_gate"]["failed_checks"] = []
    if args.waiver_reason:
        stage_data["quality_gate"]["waiver_reason"] = args.waiver_reason
    if confirmation:
        stage_data["confirmation"]["status"] = confirmation
        stage_data["confirmation"]["reason"] = args.confirmation_reason or ""
        if confirmation in {"approved", "waived"}:
            for artifact in stage_data.get("outputs", []):
                artifact["approved"] = True
    stage_data["notes"] = add_unique(stage_data.get("notes", []), args.note)
    stage_data["error"] = args.error
    stage_data["updated_at"] = now_iso()
    state["next_action"] = args.next_action or state.get("next_action", "")

    if args.status == "completed":
        if args.stage == "post-launch-data-review":
            state["status"] = "completed"
            state["current_stage"] = None
            state["checkpoint"] = {"resume_from": None, "reason": "workflow_completed"}
            state["next_action"] = args.next_action or "工作流已完成"
        elif args.stage == "acceptance-criteria":
            state["status"] = "waiting_user"
            state["current_stage"] = "post-launch-data-review"
            state["checkpoint"] = {
                "resume_from": "post-launch-data-review",
                "reason": "waiting_for_launch_data",
            }
            state["next_action"] = (
                args.next_action or "等待真实上线数据后继续 post-launch-data-review"
            )
        else:
            next_stage = find_next_stage(state, args.stage)
            state["status"] = "in_progress"
            state["current_stage"] = next_stage
            state["checkpoint"] = {"resume_from": next_stage, "reason": "next_stage"}
            state["next_action"] = args.next_action or f"执行 {next_stage}"
    elif args.status == "skipped":
        next_stage = find_next_stage(state, args.stage)
        state["status"] = "in_progress" if next_stage else "completed"
        state["current_stage"] = next_stage
        state["checkpoint"] = {"resume_from": next_stage, "reason": "stage_skipped"}
        state["next_action"] = args.next_action or (
            f"执行 {next_stage}" if next_stage else "工作流已完成"
        )
    elif args.status == "waiting_user":
        state["status"] = "waiting_user"
        state["current_stage"] = args.stage
        state["checkpoint"] = {"resume_from": args.stage, "reason": "waiting_user"}
        state["next_action"] = args.next_action or f"等待用户确认 {args.stage}"
    elif args.status == "blocked":
        state["status"] = "blocked"
        state["current_stage"] = args.stage
        state["checkpoint"] = {"resume_from": args.stage, "reason": "blocked"}
        state["next_action"] = args.next_action or f"解除 {args.stage} 的阻塞项"
        if args.error:
            state["blockers"] = add_unique(state.get("blockers", []), [args.error])
    elif args.status in {"failed", "stale", "in_progress"}:
        state["status"] = "failed" if args.status == "failed" else "in_progress"
        state["current_stage"] = args.stage
        state["checkpoint"] = {"resume_from": args.stage, "reason": args.status}
        state["next_action"] = args.next_action or f"继续处理 {args.stage}"

    details = args.history_details or f"Set {args.stage} to {args.status}"
    save_mutation(path, state, "update_stage", args.stage, details)
    print(path)


def cmd_invalidate(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    state = load_state(path)
    affected = transitive_dependents(args.from_stage)
    ordered = [stage for stage in STAGES if stage in affected]
    timestamp = now_iso()
    for stage in ordered:
        item = state["stages"][stage]
        if item["status"] in {"completed", "skipped", "failed", "blocked", "waiting_user"}:
            item["status"] = "stale"
        item["notes"] = add_unique(item.get("notes", []), [f"失效原因：{args.reason}"])
        item["updated_at"] = timestamp
    if ordered:
        state["status"] = "in_progress"
        state["current_stage"] = ordered[0]
        state["checkpoint"] = {"resume_from": ordered[0], "reason": "upstream_changed"}
        state["next_action"] = f"从 {ordered[0]} 开始重跑受影响阶段"
    save_mutation(
        path,
        state,
        "invalidate_downstream",
        args.from_stage,
        f"{args.reason}; affected={','.join(ordered)}",
    )
    print("\n".join(ordered))


def cmd_decision(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    state = load_state(path)
    next_id = len(state.get("decisions", [])) + 1
    state.setdefault("decisions", []).append(
        {
            "id": f"D-{next_id:03d}",
            "stage": args.stage,
            "text": args.text,
            "source": args.source,
            "status": args.status,
            "at": now_iso(),
        }
    )
    save_mutation(path, state, "add_decision", args.stage, args.text)
    print(f"D-{next_id:03d}")


def cmd_status(args: argparse.Namespace) -> None:
    path = Path(args.state).resolve()
    state = load_state(path)
    errors = validate_state(state, path, check_files=False)
    if errors:
        raise StateError("; ".join(errors))
    print(f"Project: {state['project_name']}")
    print(f"Workflow: {state['workflow_id']}")
    print(f"Status: {state['status']}")
    print(f"Current stage: {state['current_stage'] or '-'}")
    print(f"Next action: {state.get('next_action') or '-'}")
    print("Stages:")
    for stage in STAGES:
        item = state["stages"][stage]
        print(
            f"  {stage:28} {item['status']:12} "
            f"gate={item['quality_gate']['status']:8} outputs={len(item['outputs'])}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new workflow state")
    init_parser.add_argument("--state", required=True)
    init_parser.add_argument("--project", required=True)
    init_parser.add_argument("--goal", required=True)
    init_parser.add_argument(
        "--confirmation-mode", choices=["standard", "fast"], default="standard"
    )
    init_parser.add_argument("--target-stage", choices=STAGES)
    init_parser.set_defaults(func=cmd_init)

    validate_parser = subparsers.add_parser("validate", help="Validate workflow state")
    validate_parser.add_argument("--state", required=True)
    validate_parser.add_argument("--check-files", action="store_true")
    validate_parser.set_defaults(func=cmd_validate)

    update_parser = subparsers.add_parser("update", help="Update one workflow stage")
    update_parser.add_argument("--state", required=True)
    update_parser.add_argument("--stage", choices=STAGES, required=True)
    update_parser.add_argument("--status", choices=sorted(STAGE_STATUSES), required=True)
    update_parser.add_argument("--gate", choices=sorted(GATE_STATUSES))
    update_parser.add_argument(
        "--approved", choices=["true", "false", "pending", "waived", "not_required"]
    )
    update_parser.add_argument("--confirmation-reason")
    update_parser.add_argument("--input", action="append", default=[])
    update_parser.add_argument("--output", action="append", default=[])
    update_parser.add_argument("--output-type")
    update_parser.add_argument("--output-version", type=int, default=1)
    update_parser.add_argument("--failed-check", action="append", default=[])
    update_parser.add_argument("--waiver-reason")
    update_parser.add_argument("--note", action="append", default=[])
    update_parser.add_argument("--error")
    update_parser.add_argument("--next-action")
    update_parser.add_argument("--history-details")
    update_parser.set_defaults(func=cmd_update)

    invalidate_parser = subparsers.add_parser(
        "invalidate", help="Mark transitive downstream stages as stale"
    )
    invalidate_parser.add_argument("--state", required=True)
    invalidate_parser.add_argument("--from-stage", choices=STAGES, required=True)
    invalidate_parser.add_argument("--reason", required=True)
    invalidate_parser.set_defaults(func=cmd_invalidate)

    decision_parser = subparsers.add_parser("decision", help="Record a workflow decision")
    decision_parser.add_argument("--state", required=True)
    decision_parser.add_argument("--stage", choices=STAGES, required=True)
    decision_parser.add_argument("--text", required=True)
    decision_parser.add_argument(
        "--source", choices=["user", "artifact", "ai_suggestion"], required=True
    )
    decision_parser.add_argument(
        "--status", choices=["confirmed", "assumed", "superseded"], required=True
    )
    decision_parser.set_defaults(func=cmd_decision)

    status_parser = subparsers.add_parser("status", help="Print a compact workflow summary")
    status_parser.add_argument("--state", required=True)
    status_parser.set_defaults(func=cmd_status)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except StateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
