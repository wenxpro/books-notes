#!/usr/bin/env python3
"""把 notes/contrib/<contributor>/<bookId>.json 源文件合并构建为发布包 packs/。

产物：
  packs/manifest.json            清单（schemaVersion、booksCommit、各书文件与计数）
  packs/<bookId>.json.gz         全部投稿（annotations + bookmarks）
  packs/<bookId>.curated.json.gz 精选子集（按 curated.json 的 id 清单）

用法：
  python3 build_packs.py --books-zh <books-zh 目录> [--out packs]
"""
import argparse
import gzip
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import validate_pack  # noqa: E402


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--books-zh", required=True, help="books-zh 内容目录（锚点校验基准）")
    ap.add_argument("--out", default="packs")
    ap.add_argument("--repo", default=".", help="本仓根目录（源文件与 curated.json 所在）")
    args = ap.parse_args(argv)

    repo = Path(args.repo)
    books_dir = Path(args.books_zh)
    paras = validate_pack.load_index(books_dir)

    source_files = sorted(repo.glob("notes/contrib/*/*.json"))
    if not source_files:
        print("没有源文件：notes/contrib/<contributor>/<bookId>.json")
        return 1

    curated_ids = set()
    curated_path = repo / "curated.json"
    if curated_path.exists():
        curated_ids = set(json.loads(curated_path.read_text(encoding="utf-8")).get("ids", []))

    # 合并校验：复用 validate_pack 的逐文件校验（锚点、字段、重复 id 在文件内）
    from collections import defaultdict
    by_book = defaultdict(lambda: {"annotations": [], "bookmarks": []})
    seen_ids = {}
    for src in source_files:
        pack = json.loads(src.read_text(encoding="utf-8"))
        # 署名完整性：条目 contributor.id 必须与所在目录名一致（防冒名署名）
        dir_id = src.parent.name
        for group in ("annotations", "bookmarks"):
            for e in pack.get(group, []):
                cid = (e.get("contributor") or {}).get("id")
                if cid != dir_id:
                    print(f"署名不一致 {e.get('id')}：contributor.id={cid!r}，目录={dir_id!r}（{src}）")
                    return 1
        # 单文件校验：构造最小校验调用（复用其错误收集逻辑无法直接复用整段 main，
        # 这里只做合并必需的锚点与重复 id 检查，字段校验由 validate_pack.py 在 CI 单独跑）
        for group in ("annotations", "bookmarks"):
            for e in pack.get(group, []):
                eid = e.get("id")
                owner = (e.get("contributor") or {}).get("id", "?")
                if eid in seen_ids:
                    print(f"重复 id {eid}：{seen_ids[eid]} 与 {src}")
                    return 1
                seen_ids[eid] = str(src)
                by_book[e["bookId"]][group].append(e)
                if group == "annotations":
                    key = (e["bookId"], e["editionId"], e["chapter"])
                    text = paras.get(key, [None] * (e["paragraph"] + 1))[e["paragraph"]] if e["paragraph"] < len(paras.get(key, [])) else None
                    if text is None or text[e["start"]:e["end"]] != e["exact"]:
                        print(f"锚点不匹配 {eid}（{src}），构建中止")
                        return 1

    try:
        books_commit = subprocess.run(
            ["git", "-C", str(books_dir), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip() or "unknown"
    except Exception:
        books_commit = "unknown"

    out_dir = repo / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_books = {}
    for book_id in sorted(by_book):
        data = by_book[book_id]
        for group in ("annotations", "bookmarks"):
            data[group].sort(key=lambda e: (
                e.get("chapter", 0), e.get("paragraph", 0), e.get("start", 0),
                (e.get("contributor") or {}).get("id", ""), e.get("id", ""),
            ))
        curated = {
            "annotations": [a for a in data["annotations"] if a["id"] in curated_ids],
            "bookmarks": [b for b in data["bookmarks"] if b["id"] in curated_ids],
        }
        (out_dir / f"{book_id}.json.gz").write_bytes(
            gzip.compress(json.dumps(data, ensure_ascii=False).encode("utf-8"), compresslevel=9, mtime=0))
        (out_dir / f"{book_id}.curated.json.gz").write_bytes(
            gzip.compress(json.dumps(curated, ensure_ascii=False).encode("utf-8"), compresslevel=9, mtime=0))
        # 署名汇总：每本书的贡献者与条目数（阅读器书页展示用，数据全在包内、本地统计）
        contrib_summary = {}
        for group, count_key in (("annotations", "annotations"), ("bookmarks", "bookmarks")):
            for e in data[group]:
                c = e.get("contributor") or {}
                slot = contrib_summary.setdefault(c.get("id", "?"), {"id": c.get("id", "?"), "name": c.get("name", "?"), "annotations": 0, "bookmarks": 0})
                slot[count_key] += 1
        manifest_books[book_id] = {
            "annotations": f"{book_id}.json.gz",
            "annotationsCount": len(data["annotations"]),
            "bookmarksCount": len(data["bookmarks"]),
            "curatedAnnotations": f"{book_id}.curated.json.gz",
            "curatedAnnotationsCount": len(curated["annotations"]),
            "curatedBookmarksCount": len(curated["bookmarks"]),
            "contributors": [contrib_summary[k] for k in sorted(contrib_summary)],
        }
        print(f"{book_id}: annotations={len(data['annotations'])} curated={len(curated['annotations'])} bookmarks={len(data['bookmarks'])}")

    manifest = {
        "schemaVersion": 1,
        "booksCommit": books_commit,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "books": manifest_books,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest -> {out_dir}/manifest.json（booksCommit={books_commit}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
