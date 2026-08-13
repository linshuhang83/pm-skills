#!/usr/bin/env python3
"""Programmatic assertion checks for prototype-generator eval outputs.

Usage: python3 check_assertions.py <path-to-html-file>
Output: JSON with each check result. Checks not applicable (no html) are skipped.
"""
import json
import re
import sys
from pathlib import Path


def is_neutral(rgb):
    """Grayscale/white/black: low HSV saturation (relative spread between channels)."""
    mx, mn = max(rgb), min(rgb)
    if mx == 0:
        return True
    return (mx - mn) / mx <= 0.15


def parse_color(tok):
    tok = tok.strip()
    m = re.fullmatch(r'#([0-9a-fA-F]{6})', tok)
    if m:
        h = m.group(1)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    m = re.fullmatch(r'#([0-9a-fA-F]{3})', tok)
    if m:
        h = m.group(1)
        return tuple(int(c * 2, 16) for c in h)
    m = re.fullmatch(r'rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*[\d.]+)?\)', tok)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    return None


def checks(html: str) -> dict:
    style = ""
    m = re.search(r'<style[^>]*>(.*?)</style>', html, re.S)
    if m:
        style = m.group(1)

    # 1. External references: no http(s) urls, cdn, external link/script tags, url() imports
    ext = {
        "http_url": bool(re.search(r'https?://', html, re.I)),
        "cdn": bool(re.search(r'\bcdn\b|cdnjs|unpkg|jsdelivr|bootcdn|staticfile', html, re.I)),
        "link_href": bool(re.search(r'<link\s[^>]*href=', html, re.I)),
        "script_src": bool(re.search(r'<script\s[^>]*src=', html, re.I)),
        "url_import": bool(re.search(r'@import|url\(', html, re.I)),
    }
    external_refs = {k: v for k, v in ext.items() if v}
    ext_ok = len(external_refs) == 0

    # 2. Page count via unique data-page attribute values (nav references may repeat)
    page_count = len(set(re.findall(r'data-page=["\']([^"\']+)["\']', html)))

    # 3. Page switching logic (classList toggling of any show/hide class is equivalent)
    has_switch = bool(
        re.search(r'showPage\s*\(', html)
        or re.search(r'classList\.(?:toggle|add|remove)\(', html)
        or re.search(r'\.page\s*\{[^}]*display\s*:\s*none', html)
    )

    # 4. Phone simulation 375x812
    has_phone = ('375' in style or '375px' in style) and ('812' in style or '812px' in style)

    # 5. Edge states: at least 2 distinct feature families present
    state_features = {
        "empty": re.search(r'empty|暂无|还没有|空空', html, re.I),
        "loading": re.search(r'skeleton|spinner|加载|loading|simulateLoad', html, re.I),
        "error": re.search(r'error|错误|失败|出错了|error-banner', html, re.I),
    }
    present_states = [k for k, v in state_features.items() if v]
    states_ok = len(present_states) >= 2

    # 6. Primary colors: count colors in :root variable definitions
    #    (fallback: all literal non-neutral colors in CSS if no vars)
    # State colors (error/warning/success/etc.) are excluded from the primary count
    STATE_NAMES = re.compile(r'danger|error|warn|alert|success|info')
    root = re.search(r':root\s*\{(.*?)\}', style, re.S)
    var_colors = set()
    if root:
        for name, value in re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', root.group(1)):
            if STATE_NAMES.search(name):
                continue
            rgb = parse_color(value)
            if rgb and not is_neutral(rgb):
                var_colors.add(f'#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}')
        primary_count = len(var_colors)
    else:
        literals = set(re.findall(r'#[0-9a-fA-F]{3,6}\b|rgba?\([^)]*\)', style))
        non_neutral = set()
        for tok in literals:
            rgb = parse_color(tok)
            if rgb and not is_neutral(rgb):
                non_neutral.add(f'#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}')
        primary_count = len(non_neutral)
    colors_ok = primary_count <= 3

    # 7. Usage instructions text present
    has_usage = bool(re.search(r'使用说明|如何打开|打开方式|核心操作|操作路径', html, re.I))

    # 8. Mermaid diagram
    has_mermaid = bool(re.search(r'```mermaid|flowchart\s+(LR|TB|TD|RL|BT)|\bgraph\s+(LR|TB|TD|RL|BT)', html, re.I))

    # 9. Page list
    has_pagelist = bool(re.search(r'页面清单|优先级|P0|P1', html))

    # 10. iPhone-style status bar: .status-bar class + time + svg signal/battery icons
    sb_class = bool(re.search(r'class=["\'][^"\']*status-bar', html))
    sb_time = bool(re.search(r'9:41|sb-time|status-bar[^>]*>\s*<[^>]*>[0-9]{1,2}:[0-9]{2}', html))
    sb_icons = bool(re.search(r'<svg[^>]*viewBox="[^"]*"', html)) and bool(
        re.search(r'<svg[^>]*>.*?</svg>', html, re.S))
    has_status_bar = sb_class and sb_time and sb_icons

    return {
        "external_refs_ok": ext_ok,
        "external_refs_found": external_refs,
        "page_count": page_count,
        "has_switch_logic": has_switch,
        "has_phone_sim": has_phone,
        "edge_states_present": present_states,
        "edge_states_ok": states_ok,
        "primary_color_count": primary_count,
        "colors_ok": colors_ok,
        "has_usage_instructions": has_usage,
        "has_mermaid": has_mermaid,
        "has_page_list": has_pagelist,
        "status_bar_parts": {"class": sb_class, "time": sb_time, "svg_icons": sb_icons},
        "has_status_bar": has_status_bar,
    }


def main():
    path = Path(sys.argv[1])
    if not path.exists():
        print(json.dumps({"exists": False}, ensure_ascii=False))
        return
    content = path.read_text(encoding="utf-8", errors="ignore")
    result = checks(content)
    result["exists"] = True
    result["file"] = str(path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
