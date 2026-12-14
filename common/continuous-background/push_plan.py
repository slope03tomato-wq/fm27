#!/usr/bin/env python3
"""GitHubプッシュ直前再集計と分割計画（配置・除外規則の正本は本ファイル冒頭）。

2026-12-11 夜ルーティン決定4・承認束23/24で新規作成。ミラー
`github-export/fm27/` との内容差分（バイト列の完全比較）で、新規・変更ファイルを
件数・バイト数・コミット分割まで出す。**プッシュ・削除・ミラーへの同期は一切しない**
（読み取り専用。実行は承認の後）。

再実行方法（05:00コンテンツ凍結後の最終確定は統括がこれを1回回す）:
    python3 files/continuous-background/push_plan.py            # 人が読む表
    python3 files/continuous-background/push_plan.py --json     # 機械可読（標準出力）
    python3 files/continuous-background/push_plan.py --baseline 2026-12-11T21:28+09:00
依存は標準ライブラリのみ。ルートは本ファイルの位置から決める（cwd不問）。
束本文がほぼ固まった後に回し、束自身は「本書込みで◯件」で吸収する（会議決定6）。
今夜（2026-12-11夜）の途中数字は暫定で、最終値は凍結後の実行結果が正。

== 配置規則（2026-12-11時点の既存ミラー配置と承認束23/24から読み取ったもの）==
正本ルート files/ → ミラー github-export/fm27/
1. data/2029-30/**              → seasons/2029-30/data/**     （承認束23の訂正済み読み方）
2. continuous-background/**     → common/continuous-background/** （前例なし、承認束24の推奨配置）
3. analysis-data-index.md/.json → seasons/2029-30/             （同上）
4. assets/**, football-technique-map/** → common/ 配下の同名   （既存ミラーどおり）
5. templates/ は common/templates/ へ一本化（2026-12-12ユーザー指示で変更）:
   - テンプレート類は全て common/templates/ に置く（football-language*、
     agent-roster、各 *-template.md）。
   - seasons/2029-30/templates/ 側の同一内容の重複5件（agent-roster、
     match-sheet-template、presentation-template、report-template、
     team-sheet-template）は削除計画に入る（削除は承認後）。
     seasons側 football-language.md は移転案内スタブで正本ではない
     （スタブの扱い自体も削除承認と一緒に決める）。
   - 例外: game-model.md、game-model-analysis.md、game-model-verification.md は
     テンプレートではなく今季のゲームモデル文書で、参照が多数あるため
     当面 seasons/2029-30/templates/ に残す（置き場所の移動は承認束で扱う）。
   - どちらにも無い新しい templates/ ファイルは推測せず「未分類」へ
6. 直下の共通文書 → common/: FORMAT.md、ROUTINE.md、overnight-routine.md、
   football-analysis-perspectives.md、small-tasks-procedures.md、
   token-usage-management.md、work-time-estimates.md、trend-training-*.md
   （既存ミラー common/ 直下9件と一致）
7. 直下のその他のテキスト → seasons/2029-30/
   （既存ミラーで直下246件対 common 9件。分析・報告・台帳はシーズン側、が前例。
     承認束23の旧い未収載4件＝beleza-u06-comparison-2026-12-10.md／
     beleza-u06-comparison.py／beleza-u06-comparison.json／
     fmlens-facing-angle-investigation-2026-12-10.md もここに入る。
     注: 承認束23の表記は「.md／.py／.json」だが実物の .py/.json に日付は付いていない）
8. SEASON_DIRS に列挙した既存ディレクトリ（matches/、meetings/、teams/、
   unresolved-reports-2026-12-10/、各 *-visuals/ 等、ミラーに同名が実在するもの）
   → seasons/2029-30/<同名>/**
9. 上のどれにも当たらないもの（未知の新ディレクトリ、data/2029-30/ 以外の data/、
   未知の拡張子、新しい templates/ ファイル）は**推測配置せず「未分類」一覧**に出す。
   配置案として承認束で承認を取ってから、本ファイルの規則へ足す。
10. 5MB級を超える明細JSONは、原典 .json をそのまま入れず、gzip圧縮→base64
    テキスト化した `.json.gz.b64` を正方式で収載する（2026-12-12承認D-1）。
    配置は原典 .json と同じ規則（直下なら seasons/2029-30/）。復元は
    continuous-background/large-json-restore.py（復号→展開→SHA-256照合）で、
    原典SHA-256の台帳は large-json-transfer-2026-12-12.md。
11. エージェント別やり方シート（templates/ の *-sheet.md、2026-12-13ユーザー
    指示で新設）は common/templates/ へ置く（規則5の一本化の内数）。
12. voronoi-all-matches/ は seasons/2029-30/voronoi-all-matches/ へ置く
    （2026-12-13ユーザー指示「全資料をGitHubへ」）。ただし配下の
    replay-json/*.json（1件約10MBのリプレイJSON）は、仙台戦リプレイJSONの
    従来扱い（2026-12-13承認束・件2）と同じくローカル正本のまま保持し、
    GitHubへ載せない（.fmlensから再生成可能）。stats/・deep/ の集計JSON、
    分析md、集計スクリプト、ログ類は通常どおり収載する。
13. q147-logs/ は seasons/2029-30/q147-logs/ へ置く（2026-12-15ユーザー指示で
    配置を確定。Q-147再実行ログ12件は検算証跡として成果物と同じシーズン側に
    収載する。移動案M-1の候補B（保管側への移動）は採らない）。

== 除外規則 ==
- バイナリ（ローカル正本、ROUTINE.md「PDF・画像・mp4・.fmlens等のバイナリはローカルが正」）:
  .png .pdf .mp4 .webp .jpg .jpeg .gif .fmlens .pptx .pyc
- 生成メタデータJSON: media-generation-*.json（2026-12-11承認の恒久除外。分析明細JSONとは別）
- football-technique-map/parts/ の中間物5件（承認束23。ローカル削除は含めない）
- .queue.lock、__pycache__/ 配下
- mod-watch-2026-12-08.md（archive側と同一内容のため二重に入れない、承認束23）

== 削除計画（別枠。本スクリプトは実行しない）==
内容が完全一致するミラー重複4件（承認束23）。実行のたびに「ミラーに実在するか／
正本側と今も完全一致するか」を機械確認して出す。一致しなくなっていたら削除前に要再確認。

加えて、恒久除外なのに既収載の media-generation-*.json（C-06、2026-12-12朝の
承認束B-11で削除承認済み。実行は統括のプッシュ工程で扱い、ローカル正本は消さない）:
ミラー seasons 側の12件・7,573バイトが削除対象（下記
MEDIA_GENERATION_MIRROR_DELETIONS が正本リスト。2026-12-12に実在とバイト数を
機械確認済み）。ミラー archive/deleted-goal-files/ 側の同じ12件は「削除済み
ファイルの保管」という場所の性格上**残置**とし、以後「除外なのにミラーにある」
として再浮上させない。
  seasons/2029-30/templates/game-model-template.md            （正本 common/templates/）
  seasons/2029-30/templates/postmatch-presentation-template.md（正本 common/templates/）
  seasons/2029-30/data/2029-30/angle-ledger/build_cross_ledger.py（正本 data/angle-ledger/）
  seasons/2029-30/data/2029-30/images/2029-10-27-sendai/MANIFEST.csv（正本 data/ 直下側）

== 分割 ==
413回避のため各コミット 3,400,000バイト以下目安。大きい順に、入る中で一番埋まっている
コミットへ詰める決定的な貪欲法（同じ入力なら同じ分割）。単体で上限を超えるファイルは
分割では解けないので、単独コミット＋「上限超過」として明示する（承認束で扱いを決めること。
例: 画像base64埋め込みの統合HTML）。
削除4件は容量に数えず、別枠で出す。

== 検算の相手（2026-12-11 21:28値）==
承認束24「プッシュ件数と容量」: 本書（approval-bundle-2026-12-11-evening.md）を除く
74ファイル・15,141,822バイト（新規48・変更26。JSON 13件 8,485,748／HTML 8件 5,264,928／
Markdown 34件 約0.93MB／Python 19件 約0.46MB）。--baseline を渡すと、その時刻より後に
更新された対象ファイルを分けて出すので、差分の説明に使える。
"""
import argparse
import datetime
import json
import pathlib
import sys
from collections import Counter

FILES = pathlib.Path(__file__).resolve().parent.parent          # files/
MIRROR = FILES.parent / "github-export" / "fm27"
SEASON = "seasons/2029-30"
LIMIT = 3_400_000  # 各コミット3.4MB以下目安（バイトで固定）

TEXT_EXT = {".md", ".py", ".json", ".html", ".csv", ".js", ".css", ".svg", ".sha256", ".txt",
            ".log", ".sh"}
BINARY_EXT = {".png", ".pdf", ".mp4", ".webp", ".jpg", ".jpeg", ".gif",
              ".fmlens", ".pptx", ".pyc"}

COMMON_TOP = {
    "FORMAT.md", "ROUTINE.md", "overnight-routine.md",
    "football-analysis-perspectives.md", "small-tasks-procedures.md",
    "token-usage-management.md", "work-time-estimates.md",
}
COMMON_TEMPLATES = {  # 2026-12-12一本化: テンプレート類は全て common/templates/
    "football-language.md", "football-language.json", "football-language-terms.md",
    "football-language-build.py", "football-language-existing-terms-2026-12-11.json",
    "game-model-template.md", "postmatch-presentation-template.md",
    "agent-roster.md", "match-sheet-template.md", "presentation-template.md",
    "report-template.md", "team-sheet-template.md",
    # 2026-12-13新設: エージェント別やり方シート（規則11）
    "noel-sheet.md", "claude-sheet.md", "miel-sheet.md", "rutil-sheet.md",
    "lili-sheet.md",
    # 2026-12-15新設: ナレッジシート正本（旧・経験値ストック、ECC Instincts再現＋スキルストック）
    "knowledge-sheet.md",
    "experience-stock.md",  # 改名後は移行案内として残置
    # 2026-12-15新設: コンテキスト読み分け表（ECC流の読み込み分類）
    "context-loading-map.md",
    # 2026-12-15承認で配置確定: テンプレートゲート／未解決項目テンプレート／7段階ループ
    "template-gates.md", "unresolved-item-template.md", "work-loop-7steps.md",
}
SEASON_TEMPLATES = {  # 例外: テンプレートでなく今季のゲームモデル文書（当面残置）
    "game-model.md", "game-model-analysis.md", "game-model-verification.md",
}
# ミラー seasons/2029-30/ に同名が実在するディレクトリ（2026-12-11実測）。
# 新しいディレクトリはここへ勝手に足さず、未分類→承認→追記、の順。
SEASON_DIRS = {
    "2d-deepening-visuals", "angle-recheck-2026-12-10",
    "available-but-not-chosen-visuals", "block-exit-and-left-cross-far-post-visuals",
    "fm27-2d-analysis-presentation", "kitahara-hazekawa-viklund-visuals",
    "long-possession-visuals", "matches", "meetings",
    "phenomenon-02-visuals", "phenomenon-03-visuals", "phenomenon-04-visuals",
    "phenomenon-05-visuals", "phenomenon-06-visuals", "phenomenon-07-visuals",
    "phenomenon-08-visuals", "phenomenon-09-visuals", "phenomenon-10-visuals",
    "phenomenon-10-items-index-visuals", "phenomenon-candidates-integration-round2-visuals",
    "press-and-corner-visuals", "sasai-hazekawa-load-visuals", "team-icons", "teams",
    "unresolved-reports-2026-12-10", "wide-to-central-and-regain-distribution-visuals",
    "winger-brake-sb-acceleration-visuals",
    "voronoi-all-matches",  # 2026-12-13追加（規則12）
    "q147-logs",  # 2026-12-15追加（規則13）
}
EXCLUDED_FILES = {"mod-watch-2026-12-08.md"}  # archive側と同一（承認束23）
MEDIA_GENERATION_MIRROR_DELETIONS = [  # B-11（C-06）削除対象。seasons側12件のみ（各631〜632B、計7,573B）。archive側12件は残置
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-blue-cover-hero-1796704380.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-blue-defense-1796704385.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-blue-possession-1796704384.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-blue-transition-1796704382.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-cover-hero-1796703636.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-defense-central-1796703648.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-possession-wide-1796703644.json",
    f"{SEASON}/fm27-2d-analysis-presentation/.src/media/media-generation-stella-transition-counter-1796703642.json",
    f"{SEASON}/matches/2029-10-24-urawa/media-generation-cover-illustration-1796722840.json",
    f"{SEASON}/team-icons/media-generation-team-group-1796723561.json",
    f"{SEASON}/team-icons/media-generation-team-group-soccer-1796723619.json",
    f"{SEASON}/team-icons/media-generation-team-icons-1796723559.json",
]
DELETIONS = [  # (削除するミラーパス, 正本のミラーパス)
    # 2026-12-12 テンプレート一本化: seasons側の重複5件（削除は承認後）
    (f"{SEASON}/templates/agent-roster.md", "common/templates/agent-roster.md"),
    (f"{SEASON}/templates/match-sheet-template.md", "common/templates/match-sheet-template.md"),
    (f"{SEASON}/templates/presentation-template.md", "common/templates/presentation-template.md"),
    (f"{SEASON}/templates/report-template.md", "common/templates/report-template.md"),
    (f"{SEASON}/templates/team-sheet-template.md", "common/templates/team-sheet-template.md"),
    (f"{SEASON}/templates/game-model-template.md", "common/templates/game-model-template.md"),
    (f"{SEASON}/templates/postmatch-presentation-template.md",
     "common/templates/postmatch-presentation-template.md"),
    (f"{SEASON}/data/2029-30/angle-ledger/build_cross_ledger.py",
     f"{SEASON}/data/angle-ledger/build_cross_ledger.py"),
    (f"{SEASON}/data/2029-30/images/2029-10-27-sendai/MANIFEST.csv",
     f"{SEASON}/data/images/2029-10-27-sendai/MANIFEST.csv"),
]

def classify(rel: pathlib.PurePosixPath):
    """(種別, ミラーパスまたは理由) を返す。種別: place / excluded / unclassified"""
    parts = rel.parts
    name = rel.name
    if "__pycache__" in parts or name == ".queue.lock":
        return "excluded", "キャッシュ／ロック"
    if parts[:2] == ("football-technique-map", "parts"):
        return "excluded", "技術マップ中間物（承認束23）"
    if str(rel) in EXCLUDED_FILES:
        return "excluded", "archive側と同一内容（承認束23）"
    if name.startswith("media-generation-") and rel.suffix == ".json":
        return "excluded", "生成メタデータJSON（恒久除外）"
    if parts[:2] == ("voronoi-all-matches", "replay-json"):
        return "excluded", "リプレイJSON（ローカル正本、規則12）"
    if str(rel).endswith(".json.gz.b64"):
        pass  # 規則10: 明細JSONの圧縮テキスト化はテキストとして通常配置へ通す
    if rel.suffix in BINARY_EXT:
        return "excluded", "バイナリ（ローカル正本）"
    if rel.suffix not in TEXT_EXT and not str(rel).endswith(".json.gz.b64"):
        return "unclassified", f"未知の拡張子 {rel.suffix or '(なし)'}"

    if len(parts) == 1:
        if name in COMMON_TOP or (name.startswith("trend-training-") and rel.suffix == ".md"):
            return "place", f"common/{name}"
        return "place", f"{SEASON}/{name}"   # analysis-data-index.* もここ（規則3と同着）
    head = parts[0]
    rest = "/".join(parts[1:])
    if head == "data":
        if parts[1] == "2029-30" and len(parts) > 2:
            return "place", f"{SEASON}/data/{'/'.join(parts[2:])}"
        return "unclassified", "data/2029-30/ 以外の data/"
    if head in ("continuous-background", "assets", "football-technique-map"):
        return "place", f"common/{head}/{rest}"
    if head == "templates":
        if len(parts) == 2 and name in COMMON_TEMPLATES:
            return "place", f"common/templates/{name}"
        if len(parts) == 2 and name in SEASON_TEMPLATES:
            return "place", f"{SEASON}/templates/{name}"
        return "unclassified", "templates/ の新しいファイル（common か seasons か未定）"
    if head in SEASON_DIRS:
        return "place", f"{SEASON}/{head}/{rest}"
    return "unclassified", f"未知のディレクトリ {head}/"

def collect():
    items, excluded, unclassified = [], Counter(), []
    placed_mirror = set()
    for path in sorted(FILES.rglob("*")):
        if not path.is_file():
            continue
        rel = pathlib.PurePosixPath(path.relative_to(FILES).as_posix())
        kind, dest = classify(rel)
        if kind == "excluded":
            excluded[dest] += 1
            continue
        if kind == "unclassified":
            unclassified.append({"path": str(rel), "bytes": path.stat().st_size, "why": dest})
            continue
        placed_mirror.add(dest)
        mirror_path = MIRROR / dest
        data = path.read_bytes()
        if not mirror_path.is_file():
            status = "新規"
        elif mirror_path.read_bytes() != data:
            status = "変更"
        else:
            continue  # 内容一致＝プッシュ不要
        items.append({
            "path": str(rel), "mirror": dest, "status": status,
            "bytes": len(data), "ext": rel.suffix,
            "mtime": datetime.datetime.fromtimestamp(
                path.stat().st_mtime, datetime.timezone(datetime.timedelta(hours=9))
            ).isoformat(timespec="seconds"),
        })
    return items, excluded, unclassified, placed_mirror

def mirror_only(placed_mirror):
    """ミラーにあって現行規則の配置先に無いテキスト（archive除く）。スタブ・重複・取り残しの点検用。"""
    out = []
    for path in sorted(MIRROR.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(MIRROR).as_posix()
        if rel.startswith("archive/") or path.suffix in BINARY_EXT:
            continue
        if rel not in placed_mirror:
            out.append({"mirror": rel, "bytes": path.stat().st_size})
    return out

def deletions():
    out = []
    for dup, canon in DELETIONS:
        d, c = MIRROR / dup, MIRROR / canon
        out.append({
            "delete": dup, "canonical": canon,
            "exists": d.is_file(), "canonical_exists": c.is_file(),
            "identical": bool(d.is_file() and c.is_file() and d.read_bytes() == c.read_bytes()),
            "bytes": d.stat().st_size if d.is_file() else None,
        })
    return out

def split(items):
    """大きい順に、入る中で一番埋まっているコミットへ。単体上限超過は単独＋印。"""
    bins, oversize = [], []
    for it in sorted(items, key=lambda x: (-x["bytes"], x["mirror"])):
        if it["bytes"] > LIMIT:
            oversize.append(it)
            continue
        fits = [b for b in bins if b["bytes"] + it["bytes"] <= LIMIT]
        if fits:
            b = max(fits, key=lambda b: b["bytes"])
        else:
            b = {"bytes": 0, "files": []}
            bins.append(b)
        b["bytes"] += it["bytes"]
        b["files"].append(it["mirror"])
    commits = [{"n": len(b["files"]), "bytes": b["bytes"], "files": sorted(b["files"])}
               for b in bins]
    commits += [{"n": 1, "bytes": it["bytes"], "files": [it["mirror"]],
                 "oversize_single_file": True} for it in oversize]
    return commits

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="機械可読JSONを標準出力へ")
    ap.add_argument("--baseline", help="ISO時刻。これより後に更新された対象を分けて出す"
                                       "（例 2026-12-11T21:28+09:00）")
    args = ap.parse_args()

    items, excluded, unclassified, placed = collect()
    commits = split(items)
    result = {
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="seconds"),
        "files_root": str(FILES), "mirror": str(MIRROR), "limit_bytes": LIMIT,
        "total_files": len(items), "total_bytes": sum(i["bytes"] for i in items),
        "by_status": dict(Counter(i["status"] for i in items)),
        "by_ext": {e: {"n": sum(1 for i in items if i["ext"] == e),
                       "bytes": sum(i["bytes"] for i in items if i["ext"] == e)}
                   for e in sorted({i["ext"] for i in items})},
        "items": sorted(items, key=lambda x: x["mirror"]),
        "commits": commits, "deletions": deletions(),
        "unclassified": unclassified, "excluded_counts": dict(excluded),
        "mirror_only_text": mirror_only(placed),
    }
    if args.baseline:
        base = datetime.datetime.fromisoformat(args.baseline)
        after = [i for i in items if datetime.datetime.fromisoformat(i["mtime"]) > base]
        result["baseline"] = {
            "at": args.baseline,
            "updated_after": sorted(after, key=lambda x: x["mtime"]),
            "updated_after_files": len(after),
            "updated_after_bytes": sum(i["bytes"] for i in after),
            "not_updated_after_files": len(items) - len(after),
            "not_updated_after_bytes": result["total_bytes"] - sum(i["bytes"] for i in after),
        }
    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=1)
        print()
        return

    r = result
    print(f"プッシュ直前再集計 {r['generated_at']}（読み取り専用。プッシュ・削除はしていない）")
    print(f"対象 {r['total_files']}ファイル・{r['total_bytes']:,}バイト "
          f"（{'／'.join(f'{k}{v}' for k, v in sorted(r['by_status'].items()))}）")
    print("拡張子別: " + "／".join(f"{e} {v['n']}件 {v['bytes']:,}B"
                                   for e, v in r["by_ext"].items()))
    print(f"\n分割: {len(commits)}コミット（各{LIMIT:,}バイト以下目安、削除は別枠）")
    for i, c in enumerate(commits, 1):
        mark = "  ※単体で上限超過（分割では解けない。要承認）" if c.get("oversize_single_file") else ""
        print(f"  コミット{i}: {c['n']}件・{c['bytes']:,}バイト{mark}")
        for f in c["files"]:
            it = next(x for x in items if x["mirror"] == f)
            print(f"      [{it['status']}] {f}  {it['bytes']:,}B  更新 {it['mtime']}")
    print("\n削除計画（別枠・未実行）:")
    for d in r["deletions"]:
        print(f"  {d['delete']} ({d['bytes']}B) 実在={d['exists']} "
              f"正本と完全一致={d['identical']} 正本={d['canonical']}")
    print(f"\n未分類 {len(unclassified)}件（推測配置していない。配置案として承認を取る）:")
    for u in unclassified:
        print(f"  {u['path']}  {u['bytes']:,}B  {u['why']}")
    print("\n除外件数: " + "／".join(f"{k} {v}件" for k, v in sorted(r["excluded_counts"].items())))
    print(f"\nミラーにだけあるテキスト {len(r['mirror_only_text'])}件"
          "（スタブ・削除計画の重複・取り残しの点検用。archiveとバイナリは除く）:")
    for m in r["mirror_only_text"]:
        print(f"  {m['mirror']}  {m['bytes']:,}B")
    if "baseline" in r:
        b = r["baseline"]
        print(f"\n基準時刻 {b['at']} より後に更新された対象: "
              f"{b['updated_after_files']}件・{b['updated_after_bytes']:,}バイト／"
              f"それ以前のまま: {b['not_updated_after_files']}件・"
              f"{b['not_updated_after_bytes']:,}バイト")
        for i in b["updated_after"]:
            print(f"  {i['mtime']} [{i['status']}] {i['mirror']}  {i['bytes']:,}B")

if __name__ == "__main__":
    main()
