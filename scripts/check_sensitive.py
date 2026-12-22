#!/usr/bin/env python3
"""扫描仓库受版本管理文件中的敏感信息（令牌、私钥、真实邮箱电话、本机绝对路径）。

用法：
  python3 check_sensitive.py [根目录]   默认当前仓库根（脚本的上级目录）

命中即退出码 1。设计为 CI / 合并前检查：提交前在本地跑一遍，
不要把命中行内容打印到公开日志以外的地方——输出只给文件与行号、模式名，不回显原文。
"""
import re
import subprocess
import sys
from pathlib import Path

PATTERNS = [
    ("private-key", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("local-absolute-path", re.compile(r"/(?:Volumes|Users|home)/[^\s\"'<>]+")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("cn-mobile", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("secret-assignment", re.compile(r"(?i)(password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*['\"][^'\"]{6,}['\"]")),
]
# 允许出现的占位/示例值（命中这些片段的行跳过对应模式由人工判断；这里只豁免 example.com 与纯模式说明行）
ALLOW_SUBSTRINGS = ("example.com", "example.org")


def tracked_files(root: Path):
    names = []
    for extra in ([], ["--others", "--exclude-standard"]):
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", *extra], capture_output=True, text=True, timeout=30,
        )
        if out.returncode == 0:
            names += out.stdout.splitlines()
    seen = set()
    files = []
    for n in names:
        if n not in seen:
            seen.add(n)
            files.append(root / n)
    return files or [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    hits = []
    for path in tracked_files(root):
        if path.suffix in (".gz", ".png", ".jpg", ".ico"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if any(a in line for a in ALLOW_SUBSTRINGS):
                continue
            for name, pat in PATTERNS:
                if pat.search(line):
                    hits.append((str(path.relative_to(root)), lineno, name))
                    break
    if hits:
        print(f"FAIL: 在 {len(hits)} 处发现疑似敏感信息（文件:行号 模式）：")
        for f, ln, name in hits[:30]:
            print(f"  {f}:{ln} [{name}]")
        return 1
    print("PASS: 未发现敏感信息命中")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
