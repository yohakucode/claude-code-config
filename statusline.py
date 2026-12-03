#!/usr/bin/env python3
"""Claude Code status line: model(effort) adv:advisor | context % | 5h limit % | dir | git branch.

長さが変わる dir と branch を末尾に置き、さらに上限幅で省略して、ctx / 5h が画面外に押し出されないようにする。
"""

import json
import os
import subprocess
import sys
import unicodedata
from typing import cast

JsonObj = dict[str, object]

# 表示幅の上限（半角換算。全角文字は 2 と数える）
DIR_MAX_WIDTH = 30
BRANCH_MAX_WIDTH = 24
ELLIPSIS = "…"


def obj(value: object) -> JsonObj:
    """JSON の値が object なら dict として返し、それ以外なら空の dict を返す。"""
    return cast(JsonObj, value) if isinstance(value, dict) else {}


def text(value: object) -> str:
    return value if isinstance(value, str) else ""


def number(value: object) -> float | None:
    return (
        float(value)
        if isinstance(value, (int, float)) and not isinstance(value, bool)
        else None
    )


def color(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m"


def level_color(pct: float) -> str:
    return "32" if pct < 50 else "33" if pct < 80 else "31"


def git_branch(cwd: str) -> str:
    try:
        out = subprocess.run(
            ["git", "--no-optional-locks", "-C", cwd, "branch", "--show-current"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1,
        )
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""


def advisor_model(project_dir: str) -> str:
    """advisorModel from settings files (not in the status line JSON).

    Precedence: project local > project shared > user, matching Claude Code's settings order.
    """
    candidates = [
        os.path.join(project_dir, ".claude", "settings.local.json"),
        os.path.join(project_dir, ".claude", "settings.json"),
        os.path.expanduser("~/.claude/settings.json"),
    ]
    for path in candidates:
        try:
            with open(path, encoding="utf-8") as f:
                value = obj(json.load(f)).get("advisorModel")
        except (OSError, ValueError):  # ファイルなし・読めない・JSON 不正
            continue
        if isinstance(value, str) and value:
            return value
    return ""


def shorten_home(path: str) -> str:
    """ホームディレクトリ配下を ~ で省略する（WSL の / 区切りと Windows の \\ 区切りの両方に対応）。"""
    home = os.path.expanduser("~").rstrip("\\/")
    # normcase: Windows では大文字小文字と / \ の違いを吸収し、Linux では何もしない
    norm = os.path.normcase
    if norm(path) == norm(home):
        return "~"
    prefix = home + os.sep
    if norm(path).startswith(norm(prefix)):
        return "~" + os.sep + path[len(prefix) :]
    return path


def display_width(s: str) -> int:
    """端末上の表示幅（全角は 2、それ以外は 1）。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def fit(s: str, max_width: int) -> str:
    """先頭側を残し、max_width を超える分を … に置き換える。"""
    if display_width(s) <= max_width:
        return s
    out = ""
    width = display_width(ELLIPSIS)
    for ch in s:
        width += display_width(ch)
        if width > max_width:
            break
        out += ch
    return out + ELLIPSIS


def shorten_dir(path: str, max_width: int) -> str:
    """長いパスは末尾側のディレクトリだけを残し、先頭を …/ で省略する。"""
    if display_width(path) <= max_width:
        return path
    sep = "\\" if "\\" in path else "/"
    names = [p for p in path.replace("\\", "/").split("/") if p]
    if not names:
        return fit(path, max_width)
    kept = names[-1]
    for name in reversed(names[:-1]):
        candidate = name + sep + kept
        if display_width(ELLIPSIS + sep + candidate) > max_width:
            break
        kept = candidate
    shortened = ELLIPSIS + sep + kept
    if display_width(shortened) > max_width:  # 末尾の 1 階層だけでも長すぎる
        return fit(names[-1], max_width)
    return shortened


def main() -> None:
    try:
        data = obj(json.load(sys.stdin))
    except (OSError, ValueError):  # 入力なし・JSON 不正
        data = {}

    model = text(obj(data.get("model")).get("display_name")) or "?"
    effort = text(obj(data.get("effort")).get("level"))
    if effort:
        model = f"{model}({effort})"

    workspace = obj(data.get("workspace"))
    cwd = text(workspace.get("current_dir")) or text(data.get("cwd")) or os.getcwd()
    project_dir = text(workspace.get("project_dir")) or cwd
    model_part = color("36", model)
    advisor = advisor_model(project_dir)
    if advisor:
        name = advisor if advisor.startswith("claude-") else advisor.capitalize()
        model_part += " " + color("35", f"adv:{name}")

    parts = [model_part]

    ctx = number(obj(data.get("context_window")).get("used_percentage"))
    if ctx is not None:
        parts.append(color(level_color(ctx), f"ctx {ctx:.0f}%"))

    five_hour = number(
        obj(obj(data.get("rate_limits")).get("five_hour")).get("used_percentage")
    )
    if five_hour is not None:
        parts.append(color(level_color(five_hour), f"5h {five_hour:.0f}%"))

    parts.append(color("34", shorten_dir(shorten_home(cwd), DIR_MAX_WIDTH)))

    branch = git_branch(cwd)
    if branch:
        parts.append(color("33", "⎇ " + fit(branch, BRANCH_MAX_WIDTH)))

    print(" | ".join(parts))


if __name__ == "__main__":
    main()
