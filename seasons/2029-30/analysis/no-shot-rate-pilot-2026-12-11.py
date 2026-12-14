#!/usr/bin/env python3
"""Q-039 試し集計: 保持局面単位の「シュートを打たせなかった割合」の基礎率と母数。

設計出典: trend-discussion-2026-12-11-night.md (Q-014)。判定・新規項目化はしない。
土台は既存明細のみ (生フレーム再抽出なし):
 - sequence-start-and-duration-2026-12-11.json 全1,918局面 (開始位置・開始の形の生列)
 - f14-rows-forwardness-2026-12-11.json 相手942/ノジマ931局面 (seq_id結合、オープンプレー
   区間のシュート。FORMAT第9節4 除外区間方式)
 - night-phenomena-scan-2026-12-11.json transitions 1,685行 (Q-012/T-21と同一定義の喪失。
   日付+保持側+開始ボール座標+分で全局面へ一意に結合、全1,685行検算)
 - f05-window-fixed-2026-12-11.json segments (重なりの診断のみ)

開始の形 (この試し集計で固定した操作化。開始の形の5分類自体は未承認提案):
 - トランジション開始: Q-012喪失行に結合し、かつ最初のボールイベントが
   GK配球/スローイン/コーナー・FKでない局面 (奪取・こぼれが主。キックオフ等の
   混入は Q-012 の「相手局面終了から2秒以内」条件でほぼ外れるが完全な分離ではない)
 - 再開開始: 最初のボールイベントがGK配球またはスローイン
 - その他未分類: 上記以外でボールイベントのある局面 (2秒超の間隔・キックオフ等)
 - ボールイベントなし: オープンプレー区間にボールイベントが無い局面。シュート自体が
   ボールイベントのため「シュートなし」は構成上100%になり、主表の分母に入れない
開始ゾーン: 保持表示の開始フレームのボール位置を保持チーム基準へ180度回転
 (FORMAT第9節18)、サード3 x レーン3 (中央 |lx|<=9.16 / ハーフスペース <=20.16 / ワイド)。
結果: オープンプレー区間内 (セットプレー切断まで) に保持チームのシュートが1本以上あるか。
決定C維持、設定変更なし、90分制。
"""
import json, math, collections
from pathlib import Path
import fmlens_metrics as FM

B = Path(__file__).parent
HALFL = 50.325
load = lambda f: json.loads((B / f).read_text(encoding="utf-8"))
seq = load("sequence-start-and-duration-2026-12-11.json")["rows"]
f14 = load("f14-rows-forwardness-2026-12-11.json")
trans = load("night-phenomena-scan-2026-12-11.json")["transitions"]
f05 = [r for r in load("f05-window-fixed-2026-12-11.json")["segments"] if r["team"] == "ノジマ"]

shots, xg = {}, {}
for r in f14["rows_opponent"]:
    shots[r["seq_id"]] = len(r["shots"]); xg[r["seq_id"]] = round(sum(s["xg"] for s in r["shots"]), 4)
for r in f14["rows_own_mirror"]:
    shots[r["seq_id"]] = len(r["open_shots"]); xg[r["seq_id"]] = round(sum(s["xg"] for s in r["open_shots"]), 4)

def match(rows_coords):
    idx = collections.defaultdict(list)
    for r in seq:
        idx[(r["date"], r["possessing"], round(r["start_ball_lx_nojima"], 2),
             round(r["start_ball_ay_nojima"], 2))].append(r)
    out, bad = set(), 0
    for date, side, lx, ay, minute in rows_coords:
        m = [r for r in idx.get((date, side, round(lx, 2), round(ay, 2)), [])
             if abs(r["minute"] - minute) < 0.15]
        if len(m) == 1: out.add(m[0]["seq_id"])
        else: bad += 1
    return out, bad

tr_ids, tr_bad = match(
    (x["date"], "相手" if x["loser_side"] == "ノジマ" else "ノジマ",
     (1 if x["loser_side"] == "ノジマ" else -1) * x["lx_loser"],
     (1 if x["loser_side"] == "ノジマ" else -1) * x["ay_loser"], x["minute"]) for x in trans)
assert tr_bad == 0 and len(tr_ids) == 1685, (tr_bad, len(tr_ids))
f05_ids, f05_bad = match((x["date"], "ノジマ", x["regain_lx"], x["regain_ay"], x["minute"]) for x in f05)

rows = []
for r in seq:
    if not r["open_exists"]: continue
    form = r["start_form_proposal"]
    if r["n_ball_events_open"] == 0: start = "ボールイベントなし"
    elif form in ("GK配球", "スローイン再開"): start = "再開開始"
    elif r["seq_id"] in tr_ids: start = "トランジション開始"
    else: start = "その他未分類"
    sg = 1 if r["possessing"] == "ノジマ" else -1
    lx, ay = sg * r["start_ball_lx_nojima"], sg * r["start_ball_ay_nojima"]
    rows.append(dict(seq_id=r["seq_id"], date=r["date"], opponent=r["opponent"], beleza=r["beleza"],
        possessing=r["possessing"], defending="ノジマ" if r["possessing"] == "相手" else "相手",
        minute=r["minute"], score_nojima=r["score"], start=start, start_form_raw=form,
        in_q012_transitions=r["seq_id"] in tr_ids, in_f05_regains=r["seq_id"] in f05_ids,
        start_lx_possessing=round(lx, 2), start_ay_possessing=round(ay, 2),
        third=FM.third_of(ay, HALFL), lane3=FM.lane_of(lx),
        n_ball_events_open=r["n_ball_events_open"],
        dur_from_first_ball_event_sec=r["open_dur_from_first_ball_event_sec"],
        shots=shots[r["seq_id"]], xg=xg[r["seq_id"]], shot=shots[r["seq_id"]] > 0))
assert len(rows) == 1873

def wilson(k, n, z=1.959964):
    if not n: return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]

def cell(v):
    n, s = len(v), sum(r["shot"] for r in v)
    return dict(n=n, shot_possessions=s, shots=sum(r["shots"] for r in v),
        no_shot_n=n - s, no_shot_pct=round(100 * (n - s) / n, 1) if n else None,
        shot_pct=round(100 * s / n, 1) if n else None, shot_pct_wilson95=wilson(s, n),
        xg=round(sum(r["xg"] for r in v), 3))

TH = ["自陣サード", "ミドルサード", "ファイナルサード"]; LA = ["中央", "ハーフスペース", "ワイド"]
tables = {}
for start in ["トランジション開始", "再開開始", "その他未分類", "ボールイベントなし"]:
    tables[start] = {}
    for poss in ["相手", "ノジマ"]:
        v = [r for r in rows if r["start"] == start and r["possessing"] == poss]
        folded = {}
        if start == "トランジション開始":
            for t in TH[:2]:
                for l in LA: folded[f"{t}{l}"] = cell([r for r in v if r["third"] == t and r["lane3"] == l])
            folded["ファイナルサード（レーン合計）"] = cell([r for r in v if r["third"] == TH[2]])
        elif start == "再開開始":
            for l in LA: folded[f"自陣サード{l}"] = cell([r for r in v if r["third"] == TH[0] and r["lane3"] == l])
            folded["ミドルサード（レーン合計）"] = cell([r for r in v if r["third"] == TH[1]])
            folded["ファイナルサード（レーン合計）"] = cell([r for r in v if r["third"] == TH[2]])
        tables[start][f"保持={poss}"] = dict(total=cell(v),
            by_third={t: cell([r for r in v if r["third"] == t]) for t in TH},
            full_3x3={f"{t}{l}": cell([r for r in v if r["third"] == t and r["lane3"] == l])
                      for t in TH for l in LA},
            folded=folded,
            by_match={d: cell([r for r in v if r["date"] == d]) for d in sorted({r["date"] for r in v})},
            excl_beleza=cell([r for r in v if not r["beleza"]]),
            by_score_nojima={s: cell([r for r in v if r["score_nojima"] == s])
                             for s in ["ビハインド", "同点", "リード"]})

def n_needed(p, diff, power_z=0.841621):
    """両側5%・検出力80%で率の差 diff を見るのに要る1群あたり n (正規近似)。"""
    return math.ceil((1.959964 + power_z) ** 2 * 2 * p * (1 - p) / diff ** 2)

diag = dict(
    join=dict(q012_transitions=1685, q012_unmatched=tr_bad, open_possessions=len(rows),
              f05_regains=len(f05), f05_matched_to_seq=len(f05_ids), f05_unmatched=f05_bad),
    composition={s: {p: len([r for r in rows if r["start"] == s and r["possessing"] == p])
                     for p in ("相手", "ノジマ")} for s in tables},
    q012_breakdown={s: {p: len([r for r in rows if r["in_q012_transitions"] and r["start"] == s
                                and r["possessing"] == p]) for p in ("相手", "ノジマ")} for s in tables},
    f05_overlap={s: len([r for r in rows if r["in_f05_regains"] and r["start"] == s]) for s in tables},
    no_event_note="ボールイベントなし262局面 (相手139/ノジマ123、うちコーナー・FK切断前の待ち36) は構成上シュート0のため主分母から分離",
    sample_size=dict(
        note="シュートあり率8%前後を想定した正規近似。試合数は9試合の実績 (トランジション開始は相手保持461・ノジマ保持524 = 1試合あたり約51/58局面) で割った目安",
        per_side_n_for_diff={f"{d}ポイント": n_needed(0.08, d / 100) for d in (2, 3, 5)},
        cell_n75_shot8pct_wilson95=wilson(6, 75)),
    pass_lane_cover=dict(available=False,
        reason="既存パス明細 night-zone-scan-2026-12-11.json 9,778行は蹴った位置・宛先帯・完了・出し手最寄り守備者距離・ゾーン内人数のみで、蹴った瞬間の守備者全員の位置も seq_id も同一局面シュート有無も無い。線分までの距離は出ない",
        needed_columns=["seq_id", "イベントのフレーム番号と種別/フラグ", "出し手・受け手のスロット (第9節13の系統明記)",
            "蹴った瞬間のボール位置", "軌跡の弦の方向 (終点座標は第9節17により実現値として使わない。線分の長さの置き方を事前固定)",
            "守備側フィールドプレーヤー全員の位置、または線分までの最短距離の連続量 (出し手・受け手近傍の除外幅つき)",
            "完了/未完了", "同一オープンプレー局面のシュート有無", "前進成分m (前進パスの境界は結果を見る前に固定)",
            "スコア・相手・分・セットプレー区間フラグ"]))

out = dict(title="Q-039 トランジションで打たせなかった率の基礎率と母数 (試し集計、判定なし)",
    definitions=__doc__, diagnostics=diag, tables=tables, rows=rows)
(B / "no-shot-rate-pilot-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# 図1点: 補数 (シュートまで行った割合) で描く。打たせなかった率そのものは90%前後に潰れて差が見えないため
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharex=True)
for ax, start in zip(axes, ["トランジション開始", "再開開始"]):
    labels = list(tables[start]["保持=相手"]["folded"])
    y = range(len(labels))
    for i, (poss, col, lab) in enumerate([("相手", "#c0392b", "相手保持（ノジマ守備）"),
                                          ("ノジマ", "#2471a3", "ノジマ保持（相手守備）")]):
        cs = [tables[start][f"保持={poss}"]["folded"][k] for k in labels]
        pos = [j + (i - .5) * .38 for j in y]
        ax.barh(pos, [c["shot_pct"] or 0 for c in cs], height=.36, color=col, label=lab)
        for j, c in zip(pos, cs):
            if c["n"]:
                lo, hi = c["shot_pct_wilson95"]
                ax.plot([lo, hi], [j, j], color="black", lw=1)
                ax.text(hi + .7, j, f"{c['shot_possessions']}/{c['n']}", va="center", fontsize=8)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=9); ax.invert_yaxis()
    ax.set_title(start, fontsize=11); ax.set_xlim(0, 48); ax.grid(axis="x", alpha=.3)
    ax.set_xlabel("その保持がシュートまで行った割合 %（=100−打たせなかった率）\n横線=Wilson95%区間、数字=シュートあり局面/分母", fontsize=8)
axes[1].legend(fontsize=9, loc="upper right")
fig.suptitle("Q-039 基礎率の試し集計（9試合・オープンプレー・判定なし）　開始ゾーンは保持チーム基準", fontsize=12)
fig.tight_layout(); fig.savefig(B / "no-shot-rate-pilot-2026-12-11.png", dpi=170)
print(json.dumps(diag, ensure_ascii=False, indent=1))
for s in tables:
    for p in tables[s]: print(s, p, tables[s][p]["total"], tables[s][p]["by_third"])
