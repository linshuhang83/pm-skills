#!/usr/bin/env python3
"""Run trigger evaluation for a skill description.

Tests whether a skill's description causes Claude to trigger (read the skill)
for a set of queries. Outputs results as JSON.
"""

import argparse
import json
import os
import select
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, "/Users/linshuhang/.claude/skills/skill-creator")
from scripts.utils import parse_skill_md


def find_project_root() -> Path:
    """Find the project root by walking up from cwd looking for .claude/.

    Mimics how Claude Code discovers its project root, so the command file
    we create ends up where claude -p will look for it.
    """
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / ".claude").is_dir():
            return parent
    return current


def _scan_buffer(buffer, clean_name, accumulated_json):
    """Process complete lines in buffer. Returns (buffer, acc, result).

    result: True = triggered (stop), False = turn ended without trigger
    (stop), None = keep reading.
    """
    while "\n" in buffer:
        line, buffer = buffer.split("\n", 1)
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue

        # Early detection via stream events: any tool's input_json_delta may
        # carry the skill name (Skill call, Read of the command file, etc.).
        # No tool-name allowlist: a whitelist would miss triggers routed
        # through tools outside it. content_block_start resets accumulation
        # per block; blocks stream sequentially, so no interleaving is lost.
        if event.get("type") == "stream_event":
            se = event.get("event", {})
            se_type = se.get("type", "")
            if se_type == "content_block_start":
                accumulated_json = ""
            elif se_type == "content_block_delta":
                delta = se.get("delta", {})
                if delta.get("type") == "input_json_delta":
                    accumulated_json += delta.get("partial_json", "")
                    if clean_name in accumulated_json.lower():
                        return buffer, accumulated_json, True
            elif se_type == "content_block_stop":
                accumulated_json = ""
            # message_stop: end of one message, not of the turn — keep reading.

        # Fallback: full assistant message. The stream events above already
        # cover the input JSON, but keep this for robustness against CLI
        # versions whose stream shape differs.
        elif event.get("type") == "assistant":
            message = event.get("message", {})
            for content_item in message.get("content", []):
                if content_item.get("type") != "tool_use":
                    continue
                if clean_name in json.dumps(content_item.get("input", {}), ensure_ascii=False).lower():
                    return buffer, accumulated_json, True

        # result: the turn is over; no trigger was detected.
        elif event.get("type") == "result":
            return buffer, accumulated_json, False
    return buffer, accumulated_json, None


def run_single_query(
    query: str,
    clean_name: str,
    timeout: int,
    project_root: str,
    model: str | None = None,
) -> bool:
    """Run a single query and return whether the skill was triggered.

    The command file (named {skill_name}-skill-eval-{pid}.md) is created once
    by run_eval() with a fixed, run-unique name so parallel workers share it
    without colliding with a concurrent eval run, and removed after the whole
    eval finishes.
    """
    cmd = [
        "claude",
        "-p", query,
        "--output-format", "stream-json",
        "--verbose",
        "--include-partial-messages",
    ]
    if model:
        cmd.extend(["--model", model])

    # Remove CLAUDECODE env var to allow nesting claude -p inside a
    # Claude Code session. The guard is for interactive terminal conflicts;
    # programmatic subprocess usage is safe.
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=project_root,
        env=env,
    )

    start_time = time.time()
    buffer = ""
    accumulated_json = ""
    try:
        while True:
            # Process exited: drain remaining stdout with a bounded wait.
            # A plain read() here can hang forever if a grandchild (e.g.
            # a shell tool) still holds the write end of the pipe, and
            # this drain is outside the query timeout — so bound it.
            if process.poll() is not None:
                drain_deadline = time.time() + 5
                while time.time() < drain_deadline:
                    ready, _, _ = select.select([process.stdout], [], [], 0.5)
                    if not ready:
                        break
                    chunk = os.read(process.stdout.fileno(), 8192)
                    if not chunk:
                        break
                    buffer += chunk.decode("utf-8", errors="replace")
                break

            remaining = timeout - (time.time() - start_time)
            if remaining <= 0:
                break

            ready, _, _ = select.select([process.stdout], [], [], min(1.0, remaining))
            if not ready:
                continue

            chunk = os.read(process.stdout.fileno(), 8192)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")

            buffer, accumulated_json, result = _scan_buffer(
                buffer, clean_name, accumulated_json)
            if result is not None:
                return result
    finally:
        # Clean up process on any exit path (return, exception, timeout)
        if process.poll() is None:
            process.kill()
            process.wait()

    # Parse whatever the drain pulled in, then fall back to False.
    _, _, result = _scan_buffer(buffer, clean_name, accumulated_json)
    return bool(result)


def run_eval(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    num_workers: int,
    timeout: int,
    project_root: Path,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
    model: str | None = None,
) -> dict:
    """Run the full eval set and return results."""
    results = []

    # One command file per run_eval invocation, named with this process's pid
    # so a concurrent eval (or the upstream script) cannot unlink it and
    # parallel workers all see the same registered skill. The name doubles as
    # the trigger signature: {name}-skill-eval-{pid}.md.
    clean_name = f"{skill_name}-skill-eval-{os.getpid()}"
    project_commands_dir = Path(project_root) / ".claude" / "commands"
    project_commands_dir.mkdir(parents=True, exist_ok=True)
    command_file = project_commands_dir / f"{clean_name}.md"
    if command_file.exists():
        # A previous SIGKILLed run may have left this pid-named file behind.
        command_file.unlink()
    indented_desc = "\n  ".join(description.split("\n"))
    command_file.write_text(
        f"---\n"
        f"description: |\n"
        f"  {indented_desc}\n"
        f"---\n\n"
        f"# {skill_name}\n\n"
        f"(trigger signature; see frontmatter description)\n"
    )
    try:
        with ProcessPoolExecutor(max_workers=num_workers) as executor:
            future_to_info = {}
            for item in eval_set:
                for run_idx in range(runs_per_query):
                    future = executor.submit(
                        run_single_query,
                        item["query"],
                        clean_name,
                        timeout,
                        str(project_root),
                        model,
                    )
                    future_to_info[future] = (item, run_idx)

            query_triggers: dict[str, list[bool]] = {}
            query_items: dict[str, dict] = {}
            for future in as_completed(future_to_info):
                item, _ = future_to_info[future]
                query = item["query"]
                query_items[query] = item
                if query not in query_triggers:
                    query_triggers[query] = []
                try:
                    query_triggers[query].append(future.result())
                except Exception as e:
                    print(f"Warning: query failed: {e}", file=sys.stderr)
                    query_triggers[query].append(False)

        for query, triggers in query_triggers.items():
            item = query_items[query]
            trigger_rate = sum(triggers) / len(triggers)
            should_trigger = item["should_trigger"]
            if should_trigger:
                did_pass = trigger_rate >= trigger_threshold
            else:
                did_pass = trigger_rate < trigger_threshold
            results.append({
                "query": query,
                "should_trigger": should_trigger,
                "trigger_rate": trigger_rate,
                "triggers": sum(triggers),
                "runs": len(triggers),
                "pass": did_pass,
            })

        passed = sum(1 for r in results if r["pass"])
        total = len(results)

        return {
            "skill_name": skill_name,
            "description": description,
            "results": results,
            "summary": {
                "total": total,
                "passed": passed,
                "failed": total - passed,
            },
        }
    finally:
        if command_file.exists():
            command_file.unlink()


def main():
    parser = argparse.ArgumentParser(description="Run trigger evaluation for a skill description")
    parser.add_argument("--eval-set", required=True, help="Path to eval set JSON file")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override description to test")
    parser.add_argument("--num-workers", type=int, default=10, help="Number of parallel workers")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per query in seconds")
    parser.add_argument("--runs-per-query", type=int, default=3, help="Number of runs per query")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold")
    parser.add_argument("--model", default=None, help="Model to use for claude -p (default: user's configured model)")
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    eval_set = json.loads(Path(args.eval_set).read_text())
    skill_path = Path(args.skill_path)

    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        sys.exit(1)

    name, original_description, content = parse_skill_md(skill_path)
    description = args.description or original_description
    project_root = find_project_root()

    if args.verbose:
        print(f"Evaluating: {description}", file=sys.stderr)

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        num_workers=args.num_workers,
        timeout=args.timeout,
        project_root=project_root,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
    )

    if args.verbose:
        summary = output["summary"]
        print(f"Results: {summary['passed']}/{summary['total']} passed", file=sys.stderr)
        for r in output["results"]:
            status = "PASS" if r["pass"] else "FAIL"
            rate_str = f"{r['triggers']}/{r['runs']}"
            print(f"  [{status}] rate={rate_str} expected={r['should_trigger']}: {r['query'][:70]}", file=sys.stderr)

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
