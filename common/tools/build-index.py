#!/usr/bin/env python3
"""build-index.py — 索引の生成部分を作る（Phase 1 ルール7の試作）

使い方:
  python3 build-index.py [repo_root]           # index.json の生成部分を更新
  python3 build-index.py [repo_root] --check   # 差分があれば終了コード1（repo-check用）
  python3 build-index.py [repo_root] --stdout  # 生成JSONを表示のみ

手書き部分（folders の説明・canonical_files・配置規則など）は保持し、
"generated" キー配下（件数・フォルダ別件数・生成日時・HEAD）だけを書き換える。
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def collect(root: Path) -> dict:
    files = [p for p in root.rglob("*")
             if p.is_file() and ".git" not in p.parts]
    by_top = {}
    for p in files:
        top = p.relative_to(root).parts[0] if len(p.relative_to(root).parts) > 1 else "(root)"
        by_top[top] = by_top.get(top, 0) + 1
    try:
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        head = ""
    return {
        "tracked_files_total": len(files),
        "files_by_top_dir": dict(sorted(by_top.items())),
        "head": head,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generator": "common/tools/build-index.py",
    }


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    root = Path(args[0] if args else ".").resolve()
    index_path = root / "index.json"
    current = {}
    if index_path.exists():
        current = json.loads(index_path.read_text(encoding="utf-8"))
    elif "--check" not in argv and "--stdout" not in argv:
        index_path.write_text("{}\n", encoding="utf-8")  # 件数に自分を含めるため先に作る
    generated = collect(root)
    if "--stdout" in argv:
        print(json.dumps(generated, ensure_ascii=False, indent=2))
        return 0
    if "--check" in argv:
        old = {k: v for k, v in current.get("generated", {}).items()
               if k != "generated_at"}
        new = {k: v for k, v in generated.items() if k != "generated_at"}
        if old != new:
            print("index.json 生成部分にずれあり: build-index.py を実行して更新すること")
            return 1
        print("index.json 生成部分: ずれなし")
        return 0
    current["generated"] = generated
    index_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
    print(f"index.json 更新: 追跡 {generated['tracked_files_total']} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
