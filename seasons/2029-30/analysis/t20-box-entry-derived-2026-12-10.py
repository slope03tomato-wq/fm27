#!/usr/bin/env python3
"""T-20 派生集計: t20-box-entry-method-2026-12-10.json の明細から、
(1) 供給が通った割合（受け手・保持者あり）の分解、(2) どの線を越えたかと
方法・入口のクロス表、(3) スローイン3局面を除いて構成をそろえた標準化、
(4) 線・蹴った場所を含む回帰の説明力、を出す。
出力 t20-box-entry-derived-2026-12-10.json
"""
import collections, json, pathlib
import numpy as np

BASE = pathlib.Path(__file__).resolve().parent
d = json.loads((BASE / "t20-box-entry-method-2026-12-10.json").read_text(encoding="utf-8"))
R = d["records"]


def pct(n, dd):
    return round(100 * n / dd, 1) if dd else None


def agg(rs):
    n = len(rs); xg = sum(r["xg"] for r in rs)
    ctl = [r for r in rs if r["controlled"] == "受け手・保持者あり"]
    return dict(n=n, shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
                xg_total=round(xg, 3), xg_per=round(xg / n, 4) if n else None,
                controlled_n=len(ctl), controlled_pct=pct(len(ctl), n),
                xg_per_controlled=(round(sum(r["xg"] for r in ctl) / len(ctl), 4) if ctl else None),
                xg_per_uncontrolled=(round(sum(r["xg"] for r in rs if r["controlled"] != "受け手・保持者あり") /
                                           max(1, n - len(ctl)), 4) if n - len(ctl) else None),
                goals=sum(r["goals"] for r in rs))


def by(rs, f):
    return {c: agg([r for r in rs if r.get(f) == c])
            for c, _ in collections.Counter(r[f] for r in rs if r.get(f) is not None).most_common()}


def cross(rs, f1, f2):
    return {a: {b: agg([r for r in rs if r.get(f1) == a and r.get(f2) == b])
                for b, _ in collections.Counter(r[f2] for r in rs if r.get(f2)).most_common()
                if any(r.get(f1) == a and r.get(f2) == b for r in rs)}
            for a, _ in collections.Counter(r[f1] for r in rs if r.get(f1)).most_common()}


def standardized(rs, group, strata_f, groups, strata):
    w = {s: sum(r[strata_f] == s for r in rs) / len(rs) for s in strata}
    out = {}
    for g in groups:
        sub = [r for r in rs if r[group] == g]
        cells = {s: [r for r in sub if r[strata_f] == s] for s in strata}
        out[g] = dict(
            n=len(sub), raw_xg_per=round(sum(r["xg"] for r in sub) / len(sub), 4),
            standardized_xg_per=(round(sum(w[s] * sum(r["xg"] for r in c) / len(c)
                                           for s, c in cells.items()), 4)
                                 if all(cells.values()) else None),
            weights_pct={s: round(100 * w[s], 1) for s in strata},
            cell_n={s: len(c) for s, c in cells.items()})
    return out


def r2(rs, fields):
    y = np.array([r["xg"] for r in rs], float)
    cols = [np.ones(len(rs))]
    for f in fields:
        labels = (["×".join(str(r[x]) for x in f) for r in rs] if isinstance(f, tuple)
                  else [r[f] for r in rs])
        for c in sorted(set(labels))[1:]:
            cols.append(np.array([1.0 if l == c else 0.0 for l in labels]))
    X = np.column_stack(cols)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    v = 1 - float(((y - X @ beta) ** 2).sum()) / float(((y - y.mean()) ** 2).sum())
    p = X.shape[1] - 1
    return dict(r2_pct=round(100 * v, 1),
                adj_r2_pct=round(100 * (1 - (1 - v) * (len(y) - 1) / max(1, len(y) - p - 1)), 1),
                params=X.shape[1], n=len(y))


no_throw = [r for r in R if r["what_choice"] != "スローイン"]
CHOICES, LANES = ["パス", "クロス", "運び", "こぼれ・その他"], ["中央", "ハーフスペース", "ワイド"]
MODELS = {
    "入口だけ": ["lane"], "方法だけ": ["what_choice"],
    "どの線を越えたかだけ": ["entry_edge"],
    "方法×蹴ったレーンだけ": ["what_kick"],
    "線＋方法": ["entry_edge", "what_choice"],
    "線＋方法×蹴ったレーン": ["entry_edge", "what_kick"],
    "線＋方法×蹴ったレーン＋入口": ["entry_edge", "what_kick", "lane"],
    "線＋方法×蹴ったレーン＋時間＋相手人数": ["entry_edge", "what_kick", "when_ft", "why_opp_box"],
    "線＋方法×蹴ったレーン＋時間＋相手人数＋入口":
        ["entry_edge", "what_kick", "when_ft", "why_opp_box", "lane"],
    "受け手の有無だけ": ["controlled"],
    "線＋受け手の有無": ["entry_edge", "controlled"],
    "線×方法の全セル": [("entry_edge", "what_choice")],
}
out = dict(
    note="controlled_pct＝受け手・保持者がいた割合。xG/局面はおおむね「通った割合×通ったときのxG」に分解できる",
    decomposition={f: by(R, f) for f in
                   ("lane", "what_choice", "what_kick", "entry_edge", "where_entry_coarse",
                    "when_ft", "when_transition", "why_opp_box", "why_line", "score_state",
                    "ball_height_class")},
    supply_completion=dict(
        note="供給イベントのあった進入だけ。has_receiverの割合",
        by_choice={c: dict(n=len([r for r in R if r["what_choice"] == c]),
                           receiver_pct=pct(sum(r["has_receiver"] is True for r in R
                                                if r["what_choice"] == c),
                                            len([r for r in R if r["what_choice"] == c])))
                   for c in ("パス", "クロス", "スローイン")},
        pass_by_kick_lane={c: dict(
            n=len([r for r in R if r["what_choice"] == "パス" and r["kick_lane"] == c]),
            receiver_pct=pct(sum(r["has_receiver"] is True for r in R
                                 if r["what_choice"] == "パス" and r["kick_lane"] == c),
                             len([r for r in R if r["what_choice"] == "パス" and r["kick_lane"] == c])))
            for c in LANES},
        by_supplier={c: dict(n=len(rs), receiver_pct=pct(sum(r["has_receiver"] is True for r in rs), len(rs)),
                             xg_per=round(sum(r["xg"] for r in rs) / len(rs), 4))
                     for c, rs in ((c, [r for r in R if r["supplier"] == c])
                                   for c, _ in collections.Counter(
                                       r["supplier"] for r in R if r["supplier"]).most_common())
                     if len(rs) >= 9}),
    edge_x_choice=cross(R, "entry_edge", "what_choice"),
    edge_x_lane=cross(R, "entry_edge", "lane"),
    edge_x_kick=cross(R, "entry_edge", "what_kick"),
    lane_x_edge_share={l: {e: pct(sum(r["lane"] == l and r["entry_edge"] == e for r in R),
                                  sum(r["lane"] == l for r in R))
                           for e in collections.Counter(r["entry_edge"] for r in R)} for l in LANES},
    choice_x_edge_share={c: {e: pct(sum(r["what_choice"] == c and r["entry_edge"] == e for r in R),
                                    sum(r["what_choice"] == c for r in R))
                             for e in collections.Counter(r["entry_edge"] for r in R)}
                         for c in CHOICES},
    standardized_no_throwin=dict(
        note="スローイン3局面（ワイド入口のみ、xG0）を除く358局面で構成をそろえる",
        lane_with_overall_choice_mix=standardized(no_throw, "lane", "what_choice", LANES, CHOICES),
        choice_with_overall_lane_mix=standardized(no_throw, "what_choice", "lane", CHOICES, LANES),
        lane_with_overall_edge_mix=standardized(
            R, "lane", "entry_edge", LANES,
            [c for c, _ in collections.Counter(r["entry_edge"] for r in R).most_common()]),
        choice_with_overall_edge_mix=standardized(
            no_throw, "what_choice", "entry_edge", CHOICES,
            [c for c, _ in collections.Counter(r["entry_edge"] for r in no_throw).most_common()])),
    models={k: r2(R, v) for k, v in MODELS.items()},
    how_by_what=cross([r for r in R if r["entrant_pid"]], "what_choice", "how_speed_x_facing"),
    forward_fast_scenes=[{k: r.get(k) for k in
                          ("date", "opponent", "minute", "lane", "what_choice", "entry_edge",
                           "entrant", "supplier", "entry_speed_ms", "entry_facing_goal_deg",
                           "where_reception_region", "xg", "shots", "goals")}
                         for r in sorted(R, key=lambda x: -x["xg"])[:12]],
    kick_in_box_detail=[{k: r.get(k) for k in
                         ("date", "minute", "what_choice", "kick_lane", "kick_lx", "kick_depth_m",
                          "ball_entry_lx", "ball_entry_depth_m", "has_receiver", "xg")}
                        for r in R if r.get("kick_in_box")],
    beyond_goalline=dict(n=sum(r["ball_beyond_goalline"] for r in R),
                         by_choice=dict(collections.Counter(
                             r["what_choice"] for r in R if r["ball_beyond_goalline"])),
                         xg=round(sum(r["xg"] for r in R if r["ball_beyond_goalline"]), 3),
                         shots=sum(r["shots"] for r in R if r["ball_beyond_goalline"])),
    carry_who=by([r for r in R if r["what_choice"] == "運び"], "entrant"),
    cross_received_who=by([r for r in R if r["what_choice"] == "クロス" and r["entrant"]], "entrant"),
)
(BASE / "t20-box-entry-derived-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
