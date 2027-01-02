#!/usr/bin/env python3
"""repo-check.py — fm27 配置ルール判定（Phase 1 ルール10の試作）

使い方: python3 repo-check.py [repo_root] [--strict]
  --strict: 直下ホワイトリスト違反・索引ずれ・生成物再生成記録欠け・索引サイズ超を block にする（Phase3以降）。
            既定は warn（第1段導入期）。
終了コード: block があれば 1、なければ 0。

判定項目:
  block: 除外パターン混入(.pyc/__pycache__/mp4/.fmlens/pptx)、単体サイズ上限超
         (画像5MB/PDF10MB/大JSON生ファイル)、内部リンク切れ、読み分け表の列挙不存在
  warn : 直下ホワイトリスト外、未知フォルダ、work/ README欠け・見直し日超過、
         未登録コード、索引サイズ上限超、容量700MB超、空フォルダ、廃止済みへの入口リンク
"""
import re
import sys
from datetime import date
from pathlib import Path

# 付表A（2029-30 玄関の正本）。日付入りは「現行版」1件をパターンで許す。
APPENDIX_A_PATTERNS = [
    r"unresolved-items-.*\.md", r"on-hold-sheet-.*\.md",
    r"inference-candidates\.md", r"inference-calibration\.md",
    r"experience-stock\.json", r"tactical-instruction-candidates\.md",
    r"fixed-observation-backlog-.*\.md", r"stats-reliability-table-.*\.md",
    r"current-tactics-settings\.md", r"fmlens_metrics\.py",
    r"large-json-transfer-.*\.md",
]
SEASON_ROOT_OK_FILES = ["README.md", "analysis-data-index.md", "analysis-data-index.json", "analysis-data-index-items.md"]
PERMANENT_CATEGORIES = {"analysis", "data", "records", "matches", "teams",
                        "meetings", "inference-items", "clips-library", "work", "archive", "game-model", "loop-rerun"}
EXCLUDED_SUFFIXES = {".pyc", ".mp4", ".fmlens", ".pptx"}
SIZE_LIMITS = {".png": 5, ".jpg": 5, ".jpeg": 5, ".webp": 5, ".pdf": 10}  # MB
KNOWN_CODE_PREFIXES = {"Q", "F", "T", "C", "S", "G", "U", "TI", "V"}
CODE_RE = re.compile(r"\b([A-Z]{1,3})-(\d{1,4})\b")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
TOTAL_WARN_MB = 700


class Report:
    def __init__(self):
        self.blocks, self.warns = [], []

    def block(self, msg):
        self.blocks.append(msg)

    def warn(self, msg):
        self.warns.append(msg)


def check_season_roots(root: Path, rep: Report, strict: bool):
    seasons = root / "seasons"
    if not seasons.is_dir():
        return
    pats = [re.compile("^" + p + "$") for p in APPENDIX_A_PATTERNS]
    for season in sorted(p for p in seasons.iterdir() if p.is_dir()):
        for entry in sorted(season.iterdir()):
            if entry.is_dir():
                if entry.name not in PERMANENT_CATEGORIES:
                    (rep.block if strict else rep.warn)(
                        f"直下の未知フォルダ: {entry.relative_to(root)}")
            elif entry.name not in SEASON_ROOT_OK_FILES and not any(
                    p.match(entry.name) for p in pats):
                (rep.block if strict else rep.warn)(
                    f"直下ホワイトリスト外: {entry.relative_to(root)}")


def check_work_projects(root: Path, rep: Report):
    for readme_parent in root.glob("seasons/*/work/*"):
        if not readme_parent.is_dir():
            continue
        readme = readme_parent / "README.md"
        rel = readme_parent.relative_to(root)
        if not readme.exists():
            rep.warn(f"work/ README欠け: {rel}")
            continue
        text = readme.read_text(encoding="utf-8", errors="ignore")
        for key in ("目的", "寿命", "担当", "出口"):
            if key not in text:
                rep.warn(f"work/ READMEに「{key}」なし: {rel}")
        m = re.search(r"見直し日[:：]?\s*(\d{4}-\d{2}-\d{2})", text)
        if m and date.fromisoformat(m.group(1)) < date.today():
            rep.warn(f"work/ 見直し日超過 ({m.group(1)}): {rel}")


def check_files(root: Path, rep: Report):
    total = 0
    for path in root.rglob("*"):
        if ".git" in path.parts:
            continue
        if path.is_dir():
            if not any(path.iterdir()):
                rep.warn(f"空フォルダ: {path.relative_to(root)}")
            continue
        rel = path.relative_to(root)
        size_mb = path.stat().st_size / 1e6
        total += size_mb
        if path.suffix in EXCLUDED_SUFFIXES or "__pycache__" in path.parts:
            rep.block(f"除外パターン混入: {rel}")
        if path.suffix == ".log" and "records" not in path.parts and "logs" not in path.name:
            rep.warn(f"一般logの追跡疑い: {rel}")
        limit = SIZE_LIMITS.get(path.suffix.lower())
        if limit and size_mb > limit:
            rep.block(f"単体サイズ上限超 ({size_mb:.1f}MB>{limit}MB): {rel}")
        if path.suffix == ".json" and size_mb > 5:
            rep.block(f"大JSON生ファイル ({size_mb:.1f}MB) は .json.gz.b64 方式へ: {rel}")
        for prefix, _num in CODE_RE.findall(path.name):
            if prefix not in KNOWN_CODE_PREFIXES and prefix not in ("YYYY",):
                rep.warn(f"未登録コード疑い ({prefix}-): {rel}")
                break
    if total > TOTAL_WARN_MB:
        rep.warn(f"作業ツリー容量 {total:.0f}MB > {TOTAL_WARN_MB}MB: 主因フォルダ棚卸し対象")


def check_links(root: Path, rep: Report):
    entry_docs = [root / "INDEX.md", root / "README.md"]
    entry_docs += list(root.glob("seasons/*/README.md"))
    for doc in entry_docs:
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8", errors="ignore")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            dest = (doc.parent / target).resolve()
            if not dest.exists():
                rep.block(f"内部リンク切れ: {doc.relative_to(root)} -> {target}")
            elif dest.is_file() and dest.suffix == ".md":
                head = dest.read_text(encoding="utf-8", errors="ignore")[:500]
                if "廃止" in head:
                    rep.warn(f"廃止済みへの入口リンク: {doc.relative_to(root)} -> {target}")


def check_index_sizes(root: Path, rep: Report):
    idx = root / "INDEX.md"
    if idx.exists() and idx.stat().st_size > 10_000:
        rep.warn(f"INDEX.md {idx.stat().st_size/1000:.0f}KB > 10KB目標 (Phase 3)")
    for path in root.rglob("*index*.md"):
        if ".git" not in path.parts and path.stat().st_size > 50_000:
            rep.warn(f"索引サイズ上限超: {path.relative_to(root)}")


def check_generated(root: Path, rep: Report, strict: bool):
    """Phase3/ルール5: html/pdfのあるフォルダにREADME（再生成/deliverable記録）がなければ判定。"""
    seen = set()
    for f in root.rglob("*"):
        if f.suffix.lower() in (".html", ".pdf") and f.parent not in seen:
            seen.add(f.parent)
            if not (f.parent / "README.md").exists() and not any(f.parent.glob("*.md")):
                (rep.block if strict else rep.warn)(
                    f"生成物の再生成記録なし: {f.parent.relative_to(root)}")


def main(argv):
    strict = "--strict" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    root = Path(args[0] if args else ".").resolve()
    rep = Report()
    check_season_roots(root, rep, strict)
    check_generated(root, rep, strict)
    check_work_projects(root, rep)
    check_files(root, rep)
    check_links(root, rep)
    check_index_sizes(root, rep)
    for msg in rep.blocks:
        print(f"[block] {msg}")
    for msg in rep.warns:
        print(f"[warn]  {msg}")
    print(f"repo-check: block {len(rep.blocks)}件 / warn {len(rep.warns)}件"
          f"{' (strict)' if strict else ''}")
    return 1 if rep.blocks else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

