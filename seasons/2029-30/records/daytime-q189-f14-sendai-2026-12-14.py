#!/usr/bin/env python3
"""Q-189: F-14（旧U-14）仙台戦ビハインド局面の同定義切り出しと照合。

既存生成経路の成果物だけを使う（新規抽出はしない）:
- f14-score-state-table-2026-12-11.json … 公式表（9試合・相手942局面）
- f14-rows-forwardness-2026-12-11.json … Q-147で round2 を再実行済みの現行明細
  （相手1,051行・自軍鏡像1,041行。仙台分を含む）
- fixedobs-sendai-bundle-2026-12-13.json … Q-147の日付つき束（仙台分のみ）

定義: セットプレー除外・除外区間方式（FORMAT.md第9節4）、xGはシュート単位
帰属（第9節1）、スコア状態はノジマ基準・局面開始時点。
判定・支持度・卒業条件は変更しない。公式表と項目レポートは書き換えない。
"""
import collections
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
SENDAI = "2029-10-27"
SCORES = ("ビハインド", "同点", "リード")


def agg(rows, shots_key):
    out = {}
    for sc in SCORES:
        sel = [r for r in rows if r["score"] == sc]
        shots = [s for r in sel for s in (r.get(shots_key) or [])]
        out[sc] = dict(
            n=len(sel),
            shot_phases=sum(1 for r in sel if r.get(shots_key)),
            shots=len(shots),
            xg=round(sum(s["xg"] for s in shots), 4),
            xg_per_phase=round(sum(s["xg"] for s in shots) / len(sel), 4) if sel else None,
            shot_rate=round(sum(1 for r in sel if r.get(shots_key)) / len(sel), 4) if sel else None,
            goals=sum(1 for s in shots if s.get("goal")),
            fwd_missing=sum(1 for r in sel if r.get("forwardness_moment") is None),
        )
    return out


def main():
    table = json.loads((BASE / "f14-score-state-table-2026-12-11.json").read_text(encoding="utf-8"))
    cur = json.loads((BASE / "f14-rows-forwardness-2026-12-11.json").read_text(encoding="utf-8"))
    bundle = json.loads((BASE / "fixedobs-sendai-bundle-2026-12-13.json").read_text(encoding="utf-8"))

    opp_all = cur["rows_opponent"]
    own_all = cur["rows_own_mirror"]
    opp_sendai = [r for r in opp_all if r["date"] == SENDAI]
    own_sendai = [r for r in own_all if r["date"] == SENDAI]
    opp_base = [r for r in opp_all if r["date"] != SENDAI]
    own_base = [r for r in own_all if r["date"] != SENDAI]

    checks = {}

    # 1) Q-147束のF-14行が、現行明細の仙台スライスと完全一致するか
    b_opp = bundle["sources"]["F-14 相手行"]
    b_own = bundle["sources"]["F-14 自軍鏡像"]
    checks["bundle_f14_opp_equals_current_sendai_slice"] = b_opp["rows"] == opp_sendai
    checks["bundle_f14_own_equals_current_sendai_slice"] = b_own["rows"] == own_sendai
    checks["bundle_baseline_rows"] = dict(
        opponent=b_opp["baseline_rows"], own_mirror=b_own["baseline_rows"],
        expected_opponent=942, expected_own_mirror=931,
        match=(b_opp["baseline_rows"] == 942 and b_own["baseline_rows"] == 931),
    )

    # 2) Q-147束のF-14相手行とF-13（除外後）相手行が同じ局面集合か
    #    （F-13行には seq_id が無いため minute/score/dur の並びで照合）
    f13_sendai = bundle["sources"]["F-13 相手保持(除外後)"]["rows"]
    checks["f14_opp_same_phases_as_f13_sendai"] = (
        [(r["minute"], r["score"], r["dur"]) for r in b_opp["rows"]]
        == [(r["minute"], r["score"], r["dur"]) for r in f13_sendai]
    )

    # 3) 仙台を除いた既存分が公式表（f14-score-state-table）を再現するか
    repro_opp = agg(opp_base, "shots")
    repro_own = agg(own_base, "open_shots")
    exp_opp = {k: (v["n"], v["shots"], v["xg_total"]) for k, v in table["opponent"]["by_score"].items()}
    exp_own = {k: (v["n"], v["shots"], v["xg_total"]) for k, v in table["own_mirror"]["by_score"].items()}
    checks["baseline_reproduces_official_table"] = all(
        (repro_opp[sc]["n"], repro_opp[sc]["shots"], repro_opp[sc]["xg"]) == exp_opp[sc] for sc in SCORES
    ) and all(
        (repro_own[sc]["n"], repro_own[sc]["shots"], repro_own[sc]["xg"]) == exp_own[sc] for sc in SCORES
    )

    # 4) 仙台ビハインド局面の開始分が、失点23:58〜同点33:30の区間内か
    behind = [r for r in opp_sendai if r["score"] == "ビハインド"]
    checks["sendai_behind_start_minutes"] = [r["minute"] for r in behind]
    checks["sendai_behind_all_start_within_23_58_to_33_30"] = all(
        23 + 58 / 60 <= r["minute"] < 33 + 30 / 60 for r in behind
    )
    checks["sendai_behind_bands"] = dict(collections.Counter(r["band"] for r in behind))

    result = dict(
        title="Q-189 F-14（旧U-14）仙台戦ビハインド局面の同定義切り出し（2026-12-14昼）",
        definition=("セットプレー除外・除外区間方式（FORMAT.md第9節4）、xGはシュート単位帰属"
                    "（第9節1）、スコア状態はノジマ基準・局面開始時点。"
                    "土台は F-13C.rows（相手保持・除外後）と T-16 open_exists（自軍鏡像）で、"
                    "公式表 f14-score-state-table-2026-12-11 と同一母数。"),
        sources=[
            "f14-score-state-table-2026-12-11.json（公式表・9試合）",
            "f14-rows-forwardness-2026-12-11.json（現行明細・Q-147で仙台分を追加済み）",
            "fixedobs-sendai-bundle-2026-12-13.json（Q-147束・仙台分のみ）",
            "data-stock-q009-round2-2026-12-11.py（F-14行の生成経路）",
        ],
        checks=checks,
        sendai_opponent=agg(opp_sendai, "shots"),
        sendai_own_mirror=agg(own_sendai, "open_shots"),
        sendai_behind_rows=[
            dict(seq_id=r["seq_id"], minute=r["minute"], band=r["band"], dur=r["dur"],
                 shots=r["shots"], xg=r["xg"], shot=r["shot"],
                 forwardness_missing=r.get("forwardness_moment") is None)
            for r in behind
        ],
        combined_reference_only=dict(
            note=("定義一致を確認したため機械的には合算可能だが、公式表・項目レポートへの"
                  "反映は承認待ち。本節は合算した場合の参考値であり、採用値ではない。"
                  "判定・支持度・卒業条件（ビハインド相手局面200回超で再集計）は変更しない。"),
            opponent=agg(opp_all, "shots"),
            own_mirror=agg(own_all, "open_shots"),
        ),
        caveats=[
            "現行明細 f14-rows-forwardness の definitions/confound/reproduction.by_score は"
            "既存9試合分（ベースライン）の文面・照合のままで、仙台分を含む行数"
            "（相手1,051・自軍1,041）と文面がずれている。行そのものは本スクリプトの検算で"
            "公式表を再現する既存分＋仙台分に分離できることを確認済み。",
            "仙台ビハインドの独立な観測はこの1試合のみ追加。合算してもビハインドは"
            "2試合（ベレーザ2029-10-20・仙台2029-10-27）で、交絡は解けない。",
        ],
    )
    out = BASE / "daytime-q189-f14-sendai-2026-12-14.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(checks, ensure_ascii=False, indent=1))
    print("sendai opponent:", json.dumps(result["sendai_opponent"], ensure_ascii=False))
    print("combined behind (reference):", json.dumps(result["combined_reference_only"]["opponent"]["ビハインド"], ensure_ascii=False))


if __name__ == "__main__":
    main()
