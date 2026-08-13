#!/usr/bin/env python3
"""Extract mermaid blocks from each eval output.md and render them to PNG.

Requires @mermaid-js/mermaid-cli installed at /tmp/mmdc-env.
Rendered PNGs land next to the output.md so the eval viewer displays them.
Rendering runs in parallel (mmdc cold-starts Node + headless Chromium per
call, so overlapped startup is the big win); a timeout on one diagram only
fails that diagram instead of aborting the whole batch.
"""
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

BASE = Path(__file__).parent
MMDC = "/tmp/mmdc-env/node_modules/.bin/mmdc"
TMP = Path("/tmp/mmdc-input")

RUNS = [
    ("eval-1-order-checkout", "with_skill"),
    ("eval-1-order-checkout", "without_skill"),
    ("eval-2-login-register", "with_skill"),
    ("eval-2-login-register", "without_skill"),
    ("eval-3-refund-refinement", "with_skill"),
    ("eval-3-refund-refinement", "without_skill"),
]


def render_one(png, mmd_path):
    """Render one diagram. Returns (png_name, error_or_None)."""
    try:
        r = subprocess.run(
            [MMDC, "-i", str(mmd_path), "-o", str(png), "-b", "white", "-s", "1.5"],
            capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return None, f"渲染超时（120s）"
    finally:
        # Temporary .mmd inputs are regenerated each run; don't leave them around.
        mmd_path.unlink(missing_ok=True)
    if r.returncode != 0:
        return None, r.stderr.strip()[:200]
    return png.name, None


def render(eval_name, condition):
    out_dir = BASE / eval_name / condition / "run-1" / "outputs"
    md = (out_dir / "output.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```mermaid\s*\n(.*?)```", md, re.DOTALL)
    tasks = []
    for i, block in enumerate(blocks, 1):
        mmd = TMP / f"{eval_name}-{condition}-{i}.mmd"
        mmd.write_text(block.strip() + "\n", encoding="utf-8")
        # A stale PNG from a previous run must never satisfy the success
        # check for this run: unlink before rendering.
        png = out_dir / f"diagram-{i}.png"
        png.unlink(missing_ok=True)
        tasks.append((png, mmd))

    rendered = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for result in pool.map(render_one, *zip(*tasks)):
            if result[1] is None:
                rendered.append(result[0])
            else:
                print(f"  FAIL {eval_name}/{condition} diagram: {result[1]}")
    return rendered


if __name__ == "__main__":
    TMP.mkdir(exist_ok=True)
    ok = True
    for eval_name, condition in RUNS:
        rendered = render(eval_name, condition)
        if rendered:
            print(f"OK   {eval_name}/{condition}: {rendered}")
        else:
            ok = False
    sys.exit(0 if ok else 1)
