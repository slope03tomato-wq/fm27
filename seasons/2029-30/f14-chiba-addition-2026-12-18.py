#!/usr/bin/env python3
"""Q-441: F-14定点観測への千葉戦（2029-10-31）ビハインド局面の加算。

生成経路は data-stock-q009-round2-2026-12-11.py の build_sequences をそのまま
使い（定義・除外区間方式・スコア状態は変更しない）、千葉戦の相手保持
オープンプレー局面のうちスコア状態=ビハインドのものを切り出す。
シュートとxGは局面のオープン区間内の相手シュート（種別1〜5）と
シュート単位帰属（fmlens_metrics.assign_shot_xg、LP系形式）で付ける。
公式表 f14-score-state-table-2026-12-11.json 本体は書き換えず、加算分を
本ファイル（f14-chiba-addition-2026-12-18.json）に分離して記録し、
進捗（99+N / 200）は未解決シートと公式表mdの注記へ反映する。
出力: f14-chiba-addition-2026-12-18.json
"""
import importlib.util, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "round2", BASE / "data-stock-q009-round2-2026-12-11.py")
R2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R2)
LP = R2.LP
B = R2.B

DATE = "2029-10-31"


def build_chiba_sequences():
    """build_sequences と同一手順を千葉戦だけに適用する（全試合再構成を避ける）。"""
    m = [x for x in B.collect_matches() if x["date"] == DATE][0]
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    opp = "away" if noj == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    for e in events:
        e["_i"] = by_tick.get(e["tick"])
    events = sorted((e for e in events if e["_i"] is not None),
                    key=lambda e: (e["_i"], e["tick"]))
    ball_events = [e for e in events if e["eventType"] in FM.BALL_TYPES]
    seqs = []
    intervals = FM.setpiece_exclusion_intervals(
        frames, opp, [e for e in events if e["team"] == opp])
    for n, (a, b) in enumerate(LP.seq_indices(frames, opp)):
        split = FM.apply_setpiece_split(a, b, intervals)
        ob = split["open_b"]
        fa = frames[a]
        in_seq = [e for e in ball_events if e["team"] == opp and a <= e["_i"] <= b]
        in_open = [e for e in in_seq if e["_i"] <= ob] if ob >= a else []
        seqs.append(dict(seq_id=f"{DATE}-opp-{n:03d}", date=DATE,
                         possessing="相手", a=a, b=b, open_b=ob,
                         score=R2.score_state(fa, noj),
                         first=in_seq[0] if in_seq else None,
                         first_open=in_open[0] if in_open else None))
    return m, frames, events, seqs


def main():
    m, frames, events, seqs = build_chiba_sequences()
    chiba_opp = [s for s in seqs if s["open_b"] >= s["a"]]
    opp = "away" if m["nojima"] == "home" else "home"
    diag = FM.assign_shot_xg(frames, events, opp,
                             xg_of_frame=lambda f, t: f["hxg" if t == "home" else "axg"],
                             idx_key="_i", type_key="eventType")
    shots_by_idx = {e["_i"]: e for e in events
                    if e["team"] == opp and e["eventType"] in FM.SHOT_TYPES}
    out = {}
    for state in ("ビハインド", "同点", "リード"):
        sel = [s for s in chiba_opp if s["score"] == state]
        shots = []
        for s in sel:
            for i, e in shots_by_idx.items():
                if s["a"] <= i <= s["open_b"]:
                    shots.append(e)
        out[state] = dict(
            phases=len(sel),
            shot_phases=sum(1 for s in sel
                            if any(s["a"] <= i <= s["open_b"] for i in shots_by_idx)),
            shots=len(shots),
            xg=round(sum(e.get("_xg", 0.0) for e in shots), 4),
            goals=sum(1 for e in shots if e.get("goal")),
        )
    res = dict(date=DATE, opponent=m["opponent"], xg_diag=diag,
               opponent_open_phases_total=len(chiba_opp), by_score=out,
               baseline_behind_phases=99, gate=200,
               new_behind_total=99 + out["ビハインド"]["phases"])
    (BASE / "f14-chiba-addition-2026-12-18.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
