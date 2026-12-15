#!/usr/bin/env python3
"""代表値の機械集計（2026-12-15ユーザー指示）。

ルーティン報告（昼17時・夜翌6時）のまとめ工程で実行し、使用量1行と
並べて代表値を1〜2行で報告する。手で数えない。

数え方の定義:
- 未解決本体: unresolved-items-2026-12-09.md の表の識別番号（F-/T-）の
  ユニーク件数。重要度は同表の重要度欄（A/B/C）を数える。
- 保留: on-hold-sheet-2026-12-12.md の識別番号のユニーク件数。
- 推論候補（タネ）: inference-candidates.md の候補一覧表の行数（C-番号）。
  状態欄も併せて数える。
- 解決・卒業: resolved-*-conclusion-*.md（結論記録ファイル）の件数。
- 経験値（EXP）: experience-stock.json の entries 件数。想起可能は
  confidence >= 0.7 の件数。
- スキル: experience-stock.json の skills 件数。
- 較正台帳: inference-calibration.md の台帳表のデータ行数。
- サッカー知識リポジトリ: ~/workspace/git-work/slope03tomato-wq-dash の
  .git を除く全ファイルの総容量（バイト）と件数。
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
KNOWLEDGE = Path.home() / "workspace/git-work/slope03tomato-wq-dash"


def uniq_ids(text):
    return sorted(set(re.findall(r"\b[FT]-\d+\b", text)))


def main():
    unres = (BASE / "unresolved-items-2026-12-09.md").read_text()
    unres_ids = uniq_ids(unres)
    grades = {}
    for g in "ABC":
        grades[g] = len(re.findall(rf"\|\s*{g}\s*\|", unres))
    hold = uniq_ids((BASE / "on-hold-sheet-2026-12-12.md").read_text())

    cand_text = (BASE / "inference-candidates.md").read_text()
    cand_rows = [l for l in cand_text.splitlines() if re.match(r"\| C-\d+", l)]
    cand_states = {}
    for r in cand_rows:
        cells = [x.strip() for x in r.strip().strip("|").split("|")]
        state = cells[6] if len(cells) > 6 else "?"
        key = "見送り" if state.startswith("見送り") else state
        cand_states[key] = cand_states.get(key, 0) + 1

    resolved = sorted(BASE.glob("resolved-*-conclusion-*.md"))

    stock = json.loads((BASE / "experience-stock.json").read_text())
    entries = stock["entries"]
    recallable = sum(1 for e in entries if (e.get("confidence") or 0) >= 0.7)
    skills = stock["skills"]

    cal = (BASE / "inference-calibration.md").read_text()
    ledger = cal.split("## 台帳", 1)[1].split("##", 1)[0]
    cal_rows = [l for l in ledger.splitlines() if re.match(r"\| \d{4}-", l)]

    kfiles = [p for p in KNOWLEDGE.rglob("*") if p.is_file() and ".git" not in p.parts]
    kbytes = sum(p.stat().st_size for p in kfiles)
    kib = kbytes / 1024

    print(
        f"推論: 未解決{len(unres_ids)}件（A{grades['A']}・B{grades['B']}・C{grades['C']}）"
        f"／保留{len(hold)}件／候補（タネ）{len(cand_rows)}件"
        f"（{'・'.join(f'{k}{v}' for k, v in cand_states.items())}）"
        f"／解決・卒業{len(resolved)}件／EXP {len(entries)}件（想起可能{recallable}）"
        f"／スキル{len(skills)}件／較正{len(cal_rows)}件"
    )
    print(
        f"サッカー知識リポジトリ: {kbytes:,}バイト（約{kib:.1f} KiB）／{len(kfiles)}ファイル"
    )


if __name__ == "__main__":
    main()
