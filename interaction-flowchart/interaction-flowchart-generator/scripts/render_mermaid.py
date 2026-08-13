#!/usr/bin/env python3
"""Render Mermaid flowchart code to a PNG image via mermaid.ink.

Usage:
    python3 render_mermaid.py <input.md> [-o output.png]

Input is a Markdown file containing fenced ```mermaid blocks (or a plain
.mmd file). Every mermaid block is rendered (one PNG per block; with
multiple blocks and -o out.png, outputs are out-1.png, out-2.png...).
Before rendering, bare ASCII quotes inside |...| edge labels are replaced
with full-width quotes (「」), because mermaid fails to parse bare quotes
in labels. Also prints a Mermaid Live editor link as a browser fallback.

Requires network access. The mermaid code is sent to mermaid.ink for
rendering — do not use for sensitive content; offer the Live link instead.
"""
import base64
import re
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

MERMAID_INK = "https://mermaid.ink/img/"


def extract_mermaid_blocks(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".mmd":
        return [text.strip()]
    blocks = re.findall(r"```mermaid\s*\n(.*?)```", text, re.S)
    if not blocks:
        sys.exit(f"错误: {path} 中未找到 ```mermaid 代码块")
    return [b.strip() for b in blocks]


def sanitize(code: str) -> str:
    def fix_label(m):
        return "|" + m.group(1).replace('"', "「").replace("'", "『") + "|"

    return re.sub(r"\|([^|\n]*)\|", fix_label, code)


def encode(code: str) -> str:
    return base64.urlsafe_b64encode(code.encode("utf-8")).decode("ascii").rstrip("=")


def pako_encode(code: str) -> str:
    raw = zlib.compressobj(wbits=-15)
    data = raw.compress(code.encode("utf-8")) + raw.flush()
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def fetch(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "interaction-flowchart-generator/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read(), resp.headers.get("Content-Type", "")


def convert_jpeg_to_png(data: bytes, out: Path) -> None:
    # mermaid.ink 的 /img/ 接口有时返回 JPEG 内容，扩展名却是 .png；
    # 用 macOS 自带 sips 转成真 PNG，保证严格查看器能正常解析
    tmp = out.with_suffix(".tmp.jpg")
    tmp.write_bytes(data)
    try:
        subprocess.run(["sips", "-s", "format", "png", str(tmp), "--out", str(out)],
                       check=True, capture_output=True)
    except Exception:
        out.write_bytes(data)
        print("警告: mermaid.ink 返回 JPEG 内容且转换失败，已按原样保存（扩展名仍为 .png）")
    finally:
        tmp.unlink(missing_ok=True)


def render(code: str, out: Path) -> None:
    code = sanitize(code)
    url = MERMAID_INK + encode(code)
    try:
        data, ctype = fetch(url)
    except Exception as e:
        live = "https://mermaid.live/edit#pako:" + pako_encode(code)
        sys.exit(f"渲染失败（Mermaid 语法可能有误）: {e}\n请在浏览器打开查看: {live}")
    if "jpeg" in ctype or "jpg" in ctype:
        convert_jpeg_to_png(data, out)
    else:
        out.write_bytes(data)
    live = "https://mermaid.live/edit#pako:" + pako_encode(code)
    print(f"图片已保存: {out}")
    print(f"Mermaid Live 编辑链接: {live}")


def main():
    args = sys.argv[1:]
    src = None
    out = None
    i = 0
    while i < len(args):
        if args[i] == "-o" and i + 1 < len(args):
            out = Path(args[i + 1])
            i += 2
        else:
            src = Path(args[i])
            i += 1
    if src is None:
        sys.exit(__doc__)
    blocks = extract_mermaid_blocks(src)
    multi = len(blocks) > 1
    for idx, code in enumerate(blocks, start=1):
        if multi:
            target = out or src.with_name(src.stem + ".png")
            target = target.with_name(target.stem + f"-{idx}" + target.suffix)
        else:
            target = out or src.with_name(src.stem + ".png")
        render(code, target)


if __name__ == "__main__":
    main()
