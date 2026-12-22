#!/usr/bin/env python3
"""校验公共笔记包：字段完整性 + 锚点对着 books-zh 的 search-index 逐条核对。

用法：
  python3 validate_pack.py <pack.json> <books-zh 目录>

pack 结构见 docs/schema.md。退出码 0 = 全部通过，1 = 有错误。
"""
import json
import sys
from pathlib import Path

COLORS = {"amber", "rose", "sage", "sky", "lilac"}
SENSITIVE_KEYS = {"phone", "email", "password", "token", "secret"}


def load_index(books_dir: Path):
    idx_path = books_dir / "data" / "search-index.json"
    data = json.loads(idx_path.read_text(encoding="utf-8"))
    paras = {}
    for book in data["books"]:
        for ed in book["editions"]:
            for ch in ed["chapters"]:
                paras[(book["id"], ed["id"], ch["n"])] = ch["paragraphs"]
    return paras


def check_contributor(entry, label, errors):
    c = entry.get("contributor") or {}
    if not isinstance(c.get("id"), str) or not c["id"].strip():
        errors.append(f"{label}: contributor.id 缺失（署名身份必填）")
    if not isinstance(c.get("name"), str) or not c["name"].strip():
        errors.append(f"{label}: contributor.name 缺失")
    for k in entry:
        if k.lower() in SENSITIVE_KEYS:
            errors.append(f"{label}: 条目含敏感字段 {k}（不予公开）")


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    pack_path, books_dir = Path(argv[1]), Path(argv[2])
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    paras = load_index(books_dir)
    errors = []
    seen_ids = set()

    for a in pack.get("annotations", []):
        label = a.get("id", "<no-id>")
        for f in ("id", "bookId", "editionId", "chapter", "paragraph", "start", "end", "exact", "note", "color"):
            if f not in a:
                errors.append(f"{label}: 缺字段 {f}")
        if a.get("id") in seen_ids:
            errors.append(f"{label}: id 重复")
        seen_ids.add(a.get("id"))
        check_contributor(a, label, errors)
        if a.get("color") not in COLORS:
            errors.append(f"{label}: color 不在五色枚举内：{a.get('color')}")
        key = (a.get("bookId"), a.get("editionId"), a.get("chapter"))
        chapter_paras = paras.get(key)
        if chapter_paras is None:
            errors.append(f"{label}: 书/版本/章节不存在 {key}")
            continue
        p = a.get("paragraph")
        if not isinstance(p, int) or not (0 <= p < len(chapter_paras)):
            errors.append(f"{label}: paragraph 越界 {p}")
            continue
        text = chapter_paras[p]
        if text[a.get("start", -1):a.get("end", -1)] != a.get("exact"):
            errors.append(f"{label}: 锚点不匹配 paragraph[{a.get('start')}:{a.get('end')}] != exact（按 books-zh 当前索引）")
        excerpt = a.get("excerpt")
        if excerpt is not None and (not isinstance(excerpt, str) or not excerpt.strip() or excerpt not in text):
            errors.append(f"{label}: excerpt 必须是该段原文的子串")

    for b in pack.get("bookmarks", []):
        label = b.get("id", "<no-id>")
        for f in ("id", "bookId", "editionId", "chapter", "paragraph", "text"):
            if f not in b:
                errors.append(f"{label}: 缺字段 {f}")
        if b.get("id") in seen_ids:
            errors.append(f"{label}: id 重复")
        seen_ids.add(b.get("id"))
        check_contributor(b, label, errors)
        key = (b.get("bookId"), b.get("editionId"), b.get("chapter"))
        chapter_paras = paras.get(key)
        if chapter_paras is None:
            errors.append(f"{label}: 书/版本/章节不存在 {key}")
            continue
        p = b.get("paragraph")
        if not isinstance(p, int) or not (0 <= p < len(chapter_paras)):
            errors.append(f"{label}: paragraph 越界 {p}")

    n_ann = len(pack.get("annotations", []))
    n_bm = len(pack.get("bookmarks", []))
    if errors:
        print(f"FAIL {pack_path.name}: {len(errors)} 个错误（annotations={n_ann}, bookmarks={n_bm}）")
        for e in errors:
            print("  -", e)
        return 1
    print(f"PASS {pack_path.name}: annotations={n_ann}, bookmarks={n_bm}，锚点全部核对通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
