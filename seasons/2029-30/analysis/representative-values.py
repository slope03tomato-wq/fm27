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

副軸「ライフサイクルが前進した件数」の定義（2026-12-15ユーザー採用）:
前回集計時点の保存値（representative-values-state.json）との差分で数える。
  前進 = 候補の新規登録（候補台帳の総数の増分。行は消えないため正確）
       + 進級（候補の状態が「進級」の件数の増分）
       + 判定の記録（較正台帳の増分。再判定・独立判定・進級判定の結論は
         較正へ記録される決まりのため、ここに現れる）
       + 解決・卒業（結論記録ファイルの増分）
       + 保管の登録（EXP の増分 + スキルの増分）
機械で数えられない前進が2つあり、前進件数には含めない:
  - 型Bの測定完了そのもの（候補の書き換え・閉じは、台帳の総数にも
    状態別件数にも現れない変化のため）。議事録と報告の実績行で別に示す。
  - 保管判定のうち「登録しない」判定（結論記録の欄には残るが、
    EXP・スキルの件数に現れない）。
実行のたびに今回値を状態ファイルへ保存し、次回の増分の基準にする。
そのため実行は、まとめ工程での報告用集計に限る（途中で実行すると
増分の区切りがずれる）。
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
KNOWLEDGE = Path.home() / "workspace/git-work/slope03tomato-wq-dash"
STATE = BASE / "representative-values-state.json"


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
        if state.startswith("見送り"):
            key = "見送り"
        elif state.startswith("進級"):
            key = "進級"
        else:
            key = state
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

    # 副軸: ライフサイクルが前進した件数（前回集計との差分。定義は冒頭）
    current = {
        "candidates": len(cand_rows),
        "promoted": cand_states.get("進級", 0),
        "calibration": len(cal_rows),
        "resolved": len(resolved),
        "exp": len(entries),
        "skills": len(skills),
    }
    if STATE.exists():
        prev = json.loads(STATE.read_text())
        d_cand = current["candidates"] - prev.get("candidates", 0)
        d_prom = current["promoted"] - prev.get("promoted", 0)
        d_cal = current["calibration"] - prev.get("calibration", 0)
        d_res = current["resolved"] - prev.get("resolved", 0)
        d_store = (current["exp"] - prev.get("exp", 0)) + (
            current["skills"] - prev.get("skills", 0)
        )
        total = d_cand + d_prom + d_cal + d_res + d_store
        print(
            f"推論の前進（前回集計比）: 合計{total}件"
            f"（候補+{d_cand}・進級+{d_prom}・判定記録+{d_cal}"
            f"・解決+{d_res}・保管+{d_store}）"
            "※測定完了（型B）は機械集計の対象外（定義は冒頭）"
        )
    else:
        print("推論の前進（前回集計比）: 基準なし（初回集計。増分は次回から）")
    STATE.write_text(json.dumps(current, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
