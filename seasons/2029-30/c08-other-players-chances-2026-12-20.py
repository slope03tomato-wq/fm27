#!/usr/bin/env python3
"""Q-1264（2026-12-19夜ルーティン、型B測定）: C-08の残り条件の測定。

問い: Viklundのクロスへの走り込みは、本人のシュートには繋がっていない
（既測: 千葉戦・セレッソ戦の対象クロス計29本で本人のシュート0本）。
では、走り込みが「他の選手の決定機」に繋がっているか。

範囲: 既存2試合明細のみ（新しい試合データは使わない）。
- 千葉戦（2029-10-31）: matches/2029-10-31-jef/postmatch/postmatch-verification.json
  の v4.viklund_runs（13行）
- セレッソ戦（2029-11-03）: bundle-e-cerezo-2026-12-18.json の c08.rows（16行）

定義（既存測定と同一、物差しは変えない）:
- 対象クロス = Viklund出場中の味方のオープンプレークロス（本人が蹴った分は
  除く。コーナー／FKは flags で除外）。
- 窓 = クロスを蹴ったフレーム〜完了フレーム＋2秒、保持局面の終わりで打ち切り。
- 「他の選手のシュート」= 窓内のノジマのシュートのうち Viklund本人でないもの。
  既存明細の shots_in_window は窓内のノジマのシュート総数、viklund_shot は
  本人のシュートの有無。2試合とも viklund_shot は全行 false なので、
  other_shots = shots_in_window としてよい（本スクリプトで assert する）。
- 走り込みの型: 「蹴った時点で既にエリア内」／「外からエリア左へ入った」。
  2試合とも「入らなかった」は0本で、全対象クロスで走り込み自体は起きている。

検算（セレッソ分のみ）: 束Eスクリプトと同じ読み込み経路で窓内シュートの
シューター名とフレームを付け直し、保存済み明細と行単位で一致するか照合する。
特に 52.0分 の2行が同じシュートを二重に数えていないかを確認する。
千葉分は明細に受け手名と xg_in_window が既にあるため再読み込みはしない
（シューター名は明細に無いので未記録として扱う）。

出力: c08-other-players-chances-2026-12-20.json
"""
import importlib.util
import json
import pathlib
import sys

BASE = pathlib.Path(__file__).resolve().parent

# ---------- 第1部: 既存明細JSONの集計 ----------
jef = json.loads((BASE / "matches/2029-10-31-jef/postmatch/postmatch-verification.json")
                 .read_text(encoding="utf-8"))
jef_rows_raw = jef["v4"]["viklund_runs"]
cer = json.loads((BASE / "bundle-e-cerezo-2026-12-18.json").read_text(encoding="utf-8"))
cer_rows_raw = cer["c08"]["rows"]

# 本人のシュートが混ざっていないことの確認（混ざっていれば other の引き算が要る）
assert all(not r["viklund_shot"] for r in jef_rows_raw), "千葉分に本人のシュートあり"
assert all(not r["viklund_shot"] for r in cer_rows_raw), "セレッソ分に本人のシュートあり"

jef_rows = []
for r in jef_rows_raw:
    jef_rows.append(dict(
        match="2029-10-31-jef", clock=r["clock"], crosser=r["crosser"],
        kicked_lane5=r["kicked_lane5"], cross_completed=r["cross_completed"],
        receiver=r["receiver"],
        run_type=("in_box_at_kick" if r["viklund_in_box_at_kick"] else "entered_from_outside"),
        other_shots=r["shots_in_window"], xg_in_window=r["xg_in_window"]))

cer_rows = []
for r in cer_rows_raw:
    cer_rows.append(dict(
        match="2029-11-03-cerezo", minute=r["minute"], crosser_id=r["crosser"],
        run_type=("in_box_at_kick" if r["in_box_at_kick"] else "entered_from_outside"),
        other_shots=r["shots_in_window"], xg_in_window=None))  # 明細に xG の記録なし


def summarize(rows, xg_available):
    def agg(sub):
        return dict(
            crosses=len(sub),
            crosses_with_other_shot=sum(1 for r in sub if r["other_shots"] > 0),
            other_shots=sum(r["other_shots"] for r in sub),
            xg_in_window=(round(sum(r["xg_in_window"] for r in sub), 4)
                          if xg_available else None))
    return dict(
        all=agg(rows),
        in_box_at_kick=agg([r for r in rows if r["run_type"] == "in_box_at_kick"]),
        entered_from_outside=agg([r for r in rows if r["run_type"] == "entered_from_outside"]),
        shot_rows=[r for r in rows if r["other_shots"] > 0])


jef_summary = summarize(jef_rows, xg_available=True)
cer_summary = summarize(cer_rows, xg_available=False)
combined = summarize(jef_rows + cer_rows, xg_available=False)
combined_xg_known = dict(
    matches="千葉戦のみ（セレッソ分は明細にxGなし）",
    other_shots=jef_summary["all"]["other_shots"],
    xg_in_window=jef_summary["all"]["xg_in_window"])

# ---------- 第2部: セレッソ分のシュート同定（検算） ----------
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

path = (BASE / "data/2029-30/fmlens" /
        "2029-11-03-ノジマステラ神奈川相模原-vs-セレッソ大阪ヤンマーレディース-2-0.fmlens")
replay = json.loads((BASE / "data/2029-30/fmlens/replay-2029-11-03-cerezo.json")
                    .read_text(encoding="utf-8"))
players_meta = {p["id"]: p for p in replay["players"]}
d = D.load(dict(path=path, nojima="home", date="2029-11-03"), {})
frames, rows = d["frames"], d["rows"]
nojima, halfL = d["nojima"], d["halfL"]
by_tick = d["by_tick"]
vik = next(p for p in replay["players"] if p["team"] == nojima and "Viklund" in p["name"])
vpid = vik["id"]

segs, start = [], 0
for i in range(1, len(frames) + 1):
    if (i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"]
            or frames[i]["period"] != frames[start]["period"]):
        segs.append((start, i - 1))
        start = i


def seg_end(i):
    for s, e in segs:
        if s <= i <= e:
            return e
    return i


def pos_of(frame, pid):
    for p in frame["players"]:
        if p[1] == pid and p[4]:
            return d["to_nojima"](frame["period"], p[3], p[5])
    return None


check_rows = []
for e in rows:
    if e["team"] != nojima or e["type"] not in M.CROSS_TYPES:
        continue
    if e["flags"] & (M.CORNER_BIT | M.FK_BIT):
        continue
    if e["pid"] == vpid:
        continue
    k = e["frame_idx"]
    vp = pos_of(frames[k], vpid)
    if vp is None:
        continue
    comp_i = by_tick.get(e["comp"], k)
    endk = min(comp_i + 8, seg_end(k))
    shots = [r for r in rows if k <= r["frame_idx"] <= endk and r["type"] in M.SHOT_TYPES]
    check_rows.append(dict(
        minute=round(e["minute"], 1), crosser=e["pid"],
        in_box_at_kick=bool(M.in_box(vp[0], vp[1], halfL)),
        shots_in_window=len(shots),
        shot_details=[dict(frame_idx=r["frame_idx"], minute=round(r["minute"], 2),
                           shooter=players_meta.get(r["pid"], {}).get("name"),
                           shooter_id=r["pid"]) for r in shots]))

# 保存済み明細との照合ゲート（行数・分・蹴り手・窓内シュート数）
assert len(check_rows) == len(cer_rows_raw), (len(check_rows), len(cer_rows_raw))
for a, b in zip(check_rows, cer_rows_raw):
    assert a["minute"] == b["minute"] and a["crosser"] == b["crosser"], (a, b)
    assert a["in_box_at_kick"] == b["in_box_at_kick"], (a, b)
    assert a["shots_in_window"] == b["shots_in_window"], (a, b)

# 52.0分の2行が同じシュートを共有しているか
rows_52 = [r for r in check_rows if r["minute"] == 52.0]
shared_shots = []
if len(rows_52) == 2:
    s0 = {s["frame_idx"] for s in rows_52[0]["shot_details"]}
    s1 = {s["frame_idx"] for s in rows_52[1]["shot_details"]}
    shared_shots = sorted(s0 & s1)

cer_shot_identity = dict(
    gate="保存済み明細と行単位で完全一致（行数・分・蹴り手・型・窓内シュート数）",
    shot_rows=[r for r in check_rows if r["shots_in_window"] > 0],
    rows_at_52_0=rows_52,
    shared_shot_frames_between_52_0_rows=shared_shots)

out = dict(
    task="Q-1264 C-08型B測定: 走り込みが他の選手の決定機に繋がるか（既存2試合明細）",
    definition=dict(
        target_cross="Viklund出場中の味方オープンプレークロス（本人が蹴った分を除く、CK/FK除外）",
        window="蹴ったフレーム〜完了フレーム＋2秒、保持局面の終わりで打ち切り",
        other_player_shot="窓内のノジマのシュートのうちViklund本人でないもの",
        run_types="in_box_at_kick=蹴った時点で既にエリア内 / entered_from_outside=外からエリア左へ入った",
        note="2試合とも『入らなかった』は0本で、全対象クロスで走り込み自体は起きている"),
    sources=dict(
        jef="matches/2029-10-31-jef/postmatch/postmatch-verification.json v4.viklund_runs",
        cerezo="bundle-e-cerezo-2026-12-18.json c08.rows"),
    jef=dict(summary=jef_summary, rows=jef_rows),
    cerezo=dict(summary=cer_summary, rows=cer_rows,
                shot_identity_check=cer_shot_identity),
    combined=dict(summary=combined, xg_known_only_jef=combined_xg_known))

out_path = BASE / "c08-other-players-chances-2026-12-20.json"
out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(dict(jef=jef_summary["all"], cerezo=cer_summary["all"],
                      combined=combined["all"],
                      combined_in_box=combined["in_box_at_kick"],
                      combined_entered=combined["entered_from_outside"],
                      shared52=shared_shots), ensure_ascii=False, indent=1))
print("shot identity (cerezo):")
for r in cer_shot_identity["shot_rows"]:
    print(" ", r["minute"], r["shot_details"])
