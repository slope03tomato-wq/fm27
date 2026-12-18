#!/usr/bin/env python3
"""T-12 GK配球30〜40m 100%（ノジマ15/15・相手8/8）の明細監査（2026-12-11）。

ユーザー質問「40mまでは100%って本当？ロングパスだよね？」への検証。
1) 母数（保持局面の最初のイベントがGKパス種別7・8・10・11）を再現し、
   30〜40m23本の距離・前進成分・横成分・受け手・相手との距離を出す。
2) 定義の落とし穴: 9試合の全GKイベント（種別不問）を数え、母数の外に
   30〜40mの未完了パス／クリア（種別24）が落ちていないか、局面の切り方で
   除外されたGKパスを理由別（局面の最初でない／どの局面にも入らない）に数える。
3) 選択効果かエンジンの癖か: 距離帯別に落下レーン・蹴った瞬間の落下点への
   最寄り相手距離・受け手への最寄り相手距離（蹴った瞬間／完了時刻）を比べる。
フリー／競り合いの固定境界は既存文書に無いため、距離そのものと2m・3m・5m以内の
件数を記述的に併記する（事後の境界で結論を作らない）。
出力: t12-30-40m-audit-2026-12-11.json

【2026-12-15 T-12 7段階ループ段階3の dated copy】本ファイルは上記
Q-205監査スクリプトの日付つきコピーで、元スクリプト・元JSONは
書き換えない。変更点は3つだけ: (1) 再現ゲートを「既存10試合
（基準9試合＋仙台）= 旧329本とキー・距離・受け手記録が完全一致」
に読み替え、千葉戦分はその後ろに足す。(2) 千葉戦（2029-10-31）の
受け手名は、同試合の .fmlens メタデータから作った roster.json
（matches/2029-10-31-jef/roster.json、姓のみ）で補う（台帳に無い
pidの名前を推測で付けないための措置で、出典はJSONに明記する）。
(3) 出力に千葉戦分の帯別・レーン別集計と明細（jef_*）を足し、
出力ファイル名を bundle-a-t12-new3-2026-12-18.json にする。
定義・母数・物差しは元と同一（FORMAT.md第9節＋fmlens_metrics.py）。
段階3の到達点は材料そろえまでで、再判定はしない。段階4のルチル
独立判定が必須（本集計は項目判定に使う集計のため）。
"""
import bisect, collections, csv, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
# --- Q-205 乙群読み替え (Q-132/Q-147の前例): 門は既存9試合分の部分集合で旧件数を再現する ---
BASELINE_DATES = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
                  "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"}
SENDAI_DATE = "2029-10-27"
def _base(rows):
    return [r for r in rows if r["date"] in BASELINE_DATES]

import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

OLD = json.loads((BASE / "t12-recovery-contrast-2026-12-11.json").read_text(encoding="utf-8"))
ledger = list(csv.DictReader((BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
id2name = {int(r["player_id"]): r["player"] for r in ledger if r["player"]}
id2name.update({int(r["receiver_id"]): r["receiver"] for r in ledger
                if r.get("receiver") and r.get("receiver_id") not in (None, "", "0")})

BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]


def band_of(d):
    return "30m未満" if d < 30 else "30〜40m" if d < 40 else "40〜50m" if d < 50 else "50m以上"


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def rng(xs):
    xs = [x for x in xs if x is not None]
    return [round(min(xs), 2), round(max(xs), 2)] if xs else None


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)
        self.orient = dict(B.ORIENT)
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.ticks = [f["tick"] for f in self.frames]
        self.halfL = self.frames[-1]["halfL"]
        self.sign = 1 if self.noj == "home" else -1
        for e in self.events:
            e["_i"] = self.by_tick.get(e["tick"])
        self.events = [e for e in self.events if e["_i"] is not None]
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        if m["date"] == "2029-10-24":
            raw, _ = B.parse(m["path"])
            slot_names = B.player_names()
            for f in raw:
                for p in f["players"]:
                    if p[2] == self.noj and p[0] in slot_names:
                        id2name[p[1]] = slot_names[p[0]]

    def conv(self, period, x, y, team):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        s = self.sign * (1 if team == self.noj else -1)
        return s * lx, s * ay

    def pos(self, i, team, ref):
        """フレームiの team 全選手を ref 攻撃方向基準で {slot:(lx,ay)}。"""
        s = 1 if ref == self.noj else -1
        return {slot: (s * lx, s * ay) for slot, lx, ay in self.frames[i][team]}

    def frame_at(self, tick):
        j = bisect.bisect_right(self.ticks, tick) - 1
        return max(0, min(j, len(self.frames) - 1))


def population_keys(M, team):
    """元集計と同一: 保持局面の最初のイベントがGKパスだったイベント番号集合と、
    全局面の最初イベント番号集合・局面内tick範囲。"""
    pop, firsts, spans = set(), set(), []
    for a, b in M.seqs[team]:
        fa, fb = M.frames[a], M.frames[b]
        spans.append((fa["tick"], fb["tick"]))
        ev = [e for e in M.events if e["team"] == team and fa["tick"] <= e["tick"] <= fb["tick"]]
        if not ev:
            continue
        e = min(ev, key=lambda e: e["tick"])
        firsts.add(e["eventIndex"])
        if (e["eventType"] in FM.PASS_TYPES and e["traj"]
                and e["playerSlot"] == FM.event_gk_slot):
            pop.add(e["eventIndex"])
    return pop, firsts, spans


rows = []
for m in B.collect_matches():
    M = Match(m)
    for team, side in ((M.noj, "ノジマ"), (M.opp, "相手")):
        pop, firsts, spans = population_keys(M, team)
        dfn = "away" if team == "home" else "home"
        for e in M.events:
            if e["team"] != team or e["playerSlot"] != FM.event_gk_slot:
                continue
            i, f = e["_i"], M.frames[e["_i"]]
            r = dict(side=side, team=team, date=m["date"], opponent=m["opponent"],
                     tick=e["tick"], minute=round(f["dt"] / 240, 1),
                     type=e["eventType"], flags=e["flags"],
                     in_population=e["eventIndex"] in pop,
                     seq_first=e["eventIndex"] in firsts,
                     in_any_seq=any(a <= e["tick"] <= b for a, b in spans),
                     receiver_recorded=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
                     receiver_slot=None if e["receiverSlot"] == 255 else e["receiverSlot"],
                     receiver_pid=None if e["receiverSlot"] == 255 else e["receiverId"],
                     completion_tick=e["completionTick"], has_traj=bool(e["traj"]))
            r["receiver_name"] = id2name.get(r["receiver_pid"]) if r["receiver_pid"] else None
            if e["traj"]:
                (x1, y1), (x2, y2) = e["traj"][0], e["traj"][-1]
                dist = math.hypot(x2 - x1, y2 - y1)
                slx, say = M.conv(f["per"], x1, y1, team)
                elx, eay = M.conv(f["per"], x2, y2, team)
                own, opps = M.pos(i, team, team), M.pos(i, dfn, team)
                gk_opp = FM.frame_gk_slot(dfn)
                outfield = {k: v for k, v in opps.items() if k != gk_opp}
                r.update(dist=round(dist, 2), band=band_of(dist),
                         fwd=round(eay - say, 2), lat=round(abs(elx - slx), 2),
                         start_lx=round(slx, 2), start_ay=round(say, 2),
                         end_lx=round(elx, 2), end_ay=round(eay, 2),
                         end_lane=FM.lane_of(elx), end_third=FM.third_of(eay, M.halfL),
                         nearest_opp_to_landing_at_kick=round(min(
                             math.hypot(lx - elx, ay - eay) for lx, ay in outfield.values()), 2),
                         opps_within5_landing_at_kick=sum(
                             math.hypot(lx - elx, ay - eay) <= 5 for lx, ay in outfield.values()),
                         nearest_own_to_landing_at_kick=round(min(
                             (math.hypot(lx - elx, ay - eay) for k, (lx, ay) in own.items()
                              if k != FM.frame_gk_slot(team)), default=99), 2))
                if r["receiver_slot"] is not None:
                    fs = FM.event_to_frame_slot(r["receiver_slot"], team)
                    if fs in own:
                        rx, ry = own[fs]
                        r.update(receiver_at_kick=[round(rx, 2), round(ry, 2)],
                                 receiver_lane_at_kick=FM.lane_of(rx),
                                 nearest_opp_to_receiver_at_kick=round(min(
                                     math.hypot(lx - rx, ay - ry)
                                     for lx, ay in outfield.values()), 2),
                                 receiver_to_landing_at_kick=round(
                                     math.hypot(rx - elx, ry - eay), 2))
                    # 完了時刻のフレーム（種別24は着地でないことが既知のためパス系のみ使う）
                    j = M.frame_at(e["completionTick"]) if e["completionTick"] else i
                    if M.frames[j]["per"] == f["per"]:
                        own2, opps2 = M.pos(j, team, team), M.pos(j, dfn, team)
                        out2 = {k: v for k, v in opps2.items() if k != gk_opp}
                        if fs in own2:
                            rx, ry = own2[fs]
                            r.update(completion_frame_dt_sec=round(
                                         (M.frames[j]["dt"] - f["dt"]) / 4, 2),
                                     receiver_at_completion=[round(rx, 2), round(ry, 2)],
                                     nearest_opp_to_receiver_at_completion=round(min(
                                         math.hypot(lx - rx, ay - ry)
                                         for lx, ay in out2.values()), 2),
                                     opps_within3_receiver_at_completion=sum(
                                         math.hypot(lx - rx, ay - ry) <= 3
                                         for lx, ay in out2.values()))
            rows.append(r)
    print(m["date"], "gk events so far", len(rows), flush=True)

# 再現照合
pop_rows = [r for r in rows if r["in_population"]]
old = {(s, r["date"], r["tick"]): r for s, v in OLD["rows"].items() for r in v}
KNOWN_DATES = BASELINE_DATES | {SENDAI_DATE}
new = {(r["side"], r["date"], r["tick"]): r for r in pop_rows if r["date"] in KNOWN_DATES}
assert set(old) == set(new), (len(old), len(new))
mismatch = [k for k in old if abs(old[k]["dist"] - new[k]["dist"]) > 0.011
            or old[k]["receiver_recorded"] != new[k]["receiver_recorded"]]
assert not mismatch, mismatch[:5]
assert len(_base(pop_rows)) == 288, len(_base(pop_rows))
target = [r for r in pop_rows if r["band"] == "30〜40m"]
_target_base = [r for r in target if r["date"] in BASELINE_DATES]
assert len(_target_base) == 23 and all(r["receiver_recorded"] for r in _target_base), len(_target_base)


def summ(xs, label):
    xs = [r for r in xs if r.get("dist") is not None]
    if not xs:
        return dict(label=label, n=0)
    recv = [r for r in xs if r["receiver_recorded"]]
    def within(key, t, src):
        v = [r[key] for r in src if r.get(key) is not None]
        return f"{sum(x <= t for x in v)}/{len(v)}"
    return dict(
        label=label, n=len(xs), completed=len(recv),
        types=dict(collections.Counter(str(r["type"]) for r in xs)),
        dist_med=med([r["dist"] for r in xs]), dist_range=rng([r["dist"] for r in xs]),
        fwd_med=med([r["fwd"] for r in xs]), fwd_range=rng([r["fwd"] for r in xs]),
        lat_med=med([r["lat"] for r in xs]),
        end_ay_med=med([r["end_ay"] for r in xs]),
        abs_end_lx_med=med([abs(r["end_lx"]) for r in xs]),
        end_lane=dict(collections.Counter(r["end_lane"] for r in xs)),
        end_third=dict(collections.Counter(r["end_third"] for r in xs)),
        nearest_opp_landing_kick_med=med([r["nearest_opp_to_landing_at_kick"] for r in xs]),
        nearest_opp_landing_kick_range=rng([r["nearest_opp_to_landing_at_kick"] for r in xs]),
        landing_opp_within3=within("nearest_opp_to_landing_at_kick", 3, xs),
        landing_opp_within5=within("nearest_opp_to_landing_at_kick", 5, xs),
        nearest_opp_receiver_kick_med=med([r.get("nearest_opp_to_receiver_at_kick") for r in recv]),
        nearest_opp_receiver_kick_range=rng([r.get("nearest_opp_to_receiver_at_kick") for r in recv]),
        receiver_kick_within3=within("nearest_opp_to_receiver_at_kick", 3, recv),
        nearest_opp_receiver_completion_med=med(
            [r.get("nearest_opp_to_receiver_at_completion") for r in recv]),
        nearest_opp_receiver_completion_range=rng(
            [r.get("nearest_opp_to_receiver_at_completion") for r in recv]),
        receiver_completion_within2=within("nearest_opp_to_receiver_at_completion", 2, recv),
        receiver_completion_within3=within("nearest_opp_to_receiver_at_completion", 3, recv),
        receiver_completion_within5=within("nearest_opp_to_receiver_at_completion", 5, recv))


# --- 千葉戦（2029-10-31）分: 受け手名を同試合のメタデータ roster で補う ---
JEF_DATE = "2029-10-31"
_roster_path = BASE / "matches/2029-10-31-jef/roster.json"
if _roster_path.exists():
    _roster = json.loads(_roster_path.read_text(encoding="utf-8"))
    for _pid, _nm in _roster.get("_names_by_pid", {}).items():
        id2name.setdefault(int(_pid), _nm)
    for r in rows:
        if r["date"] == JEF_DATE and r["receiver_pid"]:
            r["receiver_name"] = id2name.get(r["receiver_pid"])

jef_pop = [r for r in pop_rows if r["date"] == JEF_DATE]
def band_lane_table(rs):
    t = {}
    for r in rs:
        if r.get("dist") is None:
            continue
        key = (r["band"], FM.side_of(r["end_lx"]) + r["end_lane"] if r["end_lane"] != "中央" else "中央")
        c = t.setdefault(key, dict(n=0, completed=0, free_gt4=0))
        c["n"] += 1
        c["completed"] += bool(r["receiver_recorded"])
        nc = r.get("nearest_opp_to_receiver_at_completion")
        if nc is not None:
            c["free_gt4"] += bool(nc > 4)
    return {f"{b}|{l}": v for (b, l), v in sorted(t.items())}

passes = [r for r in rows if r["type"] in FM.PASS_TYPES and r.get("dist") is not None]
clears = [r for r in rows if r["type"] == FM.CLEAR_TYPE]
out = dict(
    definitions=dict(
        population="保持局面の最初のイベントがGKパス（種別7・8・10・11、軌跡あり）。元集計と局面単位で再現",
        long_pass="共通サッカー言語では30m超がロングパス。帯は30m以上40m未満（実測23本は31.36〜39.21mで全て30m超）",
        free="固定境界なし。最寄り相手距離の実数と2/3/5m以内件数を記述的に併記",
        completion_frame="completionTick以前で最後のフレーム。種別24では使わない"),
    reproduction=dict(population=len(pop_rows), target_30_40=len(target),
                      mismatch=mismatch),
    all_gk_event_types={s: dict(collections.Counter(str(r["type"]) for r in rows if r["side"] == s))
                        for s in ("ノジマ", "相手")},
    all_gk_no_traj={s: sum(not r["has_traj"] for r in rows if r["side"] == s)
                    for s in ("ノジマ", "相手")},
    population_by_band={b: summ([r for r in pop_rows if r["band"] == b], b) for b in BANDS},
    population_30_40_by_side={s: summ([r for r in target if r["side"] == s], s)
                               for s in ("ノジマ", "相手")},
    all_gk_passes_by_band={b: summ([r for r in passes if r["band"] == b], b) for b in BANDS},
    outside_population_passes={
        b: dict(n=len([r for r in passes if r["band"] == b and not r["in_population"]]),
                completed=sum(r["receiver_recorded"] for r in passes
                              if r["band"] == b and not r["in_population"]),
                reasons=dict(collections.Counter(
                    "局面内だが最初でない" if r["in_any_seq"] else "どの保持局面にも入らない"
                    for r in passes if r["band"] == b and not r["in_population"])),
                types=dict(collections.Counter(str(r["type"]) for r in passes
                                               if r["band"] == b and not r["in_population"])))
        for b in BANDS},
    gk_clears=dict(n=len(clears),
                   with_traj=sum(r.get("dist") is not None for r in clears),
                   by_band={b: len([r for r in clears if r.get("band") == b]) for b in BANDS},
                   by_side_band={s: {b: len([r for r in clears if r["side"] == s
                                             and r.get("band") == b]) for b in BANDS}
                                 for s in ("ノジマ", "相手")},
                   dist_range=rng([r.get("dist") for r in clears])),
    jef_stage3=dict(
        note="T-12 7段階ループ段階3（材料そろえ）。再判定はしない。段階4のルチル独立判定が必須",
        receiver_name_source="千葉戦分は matches/2029-10-31-jef/roster.json（.fmlensメタデータ、姓のみ）で補完",
        population=len(jef_pop),
        population_by_side={s: len([r for r in jef_pop if r["side"] == s]) for s in ("ノジマ", "相手")},
        by_band={b: summ([r for r in jef_pop if r["band"] == b], b) for b in BANDS},
        by_band_side={s: {b: summ([r for r in jef_pop if r["side"] == s and r["band"] == b], b)
                          for b in BANDS} for s in ("ノジマ", "相手")},
        band_lane=band_lane_table(jef_pop),
        band_lane_by_side={s: band_lane_table([r for r in jef_pop if r["side"] == s])
                           for s in ("ノジマ", "相手")},
        rows_30_40_left=[r for r in jef_pop if r["band"] == "30〜40m" and r["end_lx"] > 9.16],
        rows_50plus=[r for r in jef_pop if r["band"] == "50m以上"],
        rows=jef_pop),
    target_rows=sorted(target, key=lambda r: (r["side"], r["dist"])),
    outside_30_40_pass_rows=[r for r in passes if r["band"] == "30〜40m"
                             and not r["in_population"]],
    all_rows=rows)

# --- 束A（2026-12-18夜）: 新規3試合（仙台・千葉・セレッソ）のみの集計を out へ追加 ---
NEW3 = {"2029-10-27","2029-10-31","2029-11-03"}
new3_pop = [r for r in pop_rows if r["date"] in NEW3]
out["bundle_a_new3"] = dict(
    scope="新規3試合（仙台2029-10-27・千葉2029-10-31・セレッソ2029-11-03）のみ。発見標本9試合を含まない",
    gate_check=dict(
        nojima_gk_start_sequences=len([r for r in new3_pop if r["side"]=="ノジマ"]),
        gate="新規3試合でGK起点30局面超（T-12卒業条件の分母側）",
        gate_met=len([r for r in new3_pop if r["side"]=="ノジマ"]) > 30),
    population=len(new3_pop),
    population_by_side={sd: len([r for r in new3_pop if r["side"]==sd]) for sd in ("ノジマ","相手")},
    by_match={dt: dict(population=len([r for r in new3_pop if r["date"]==dt]),
                       nojima=len([r for r in new3_pop if r["date"]==dt and r["side"]=="ノジマ"]),
                       opp=len([r for r in new3_pop if r["date"]==dt and r["side"]=="相手"]))
              for dt in sorted(NEW3)},
    by_band={b: summ([r for r in new3_pop if r["band"] == b], b) for b in BANDS},
    by_band_side={sd: {b: summ([r for r in new3_pop if r["side"] == sd and r["band"] == b], b) for b in BANDS} for sd in ("ノジマ","相手")},
    band_lane={sd: band_lane_table([r for r in new3_pop if r["side"]==sd]) for sd in ("ノジマ","相手")},
    rows=new3_pop)

(BASE / "bundle-a-t12-new3-2026-12-18.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

print("\n== 全GKイベント種別", out["all_gk_event_types"], "軌跡なし", out["all_gk_no_traj"])
print("\n== 母数 帯別")
for b, v in out["population_by_band"].items():
    print(json.dumps(v, ensure_ascii=False))
print("\n== 30-40 側別")
for s, v in out["population_30_40_by_side"].items():
    print(json.dumps(v, ensure_ascii=False))
print("\n== 全GKパス 帯別")
for b, v in out["all_gk_passes_by_band"].items():
    print(b, "n", v["n"], "完了", v["completed"], "種別", v["types"],
          "前進中央値", v["fwd_med"], "横", v["lat_med"], "レーン", v["end_lane"],
          "落下点最寄り相手中央値", v["nearest_opp_landing_kick_med"])
print("\n== 母数外GKパス", json.dumps(out["outside_population_passes"], ensure_ascii=False))
print("\n== GKクリア種別24", json.dumps(out["gk_clears"], ensure_ascii=False))
print("\n== 23本明細")
for r in out["target_rows"]:
    print(r["side"], r["date"], r["minute"], "dist", r["dist"], "fwd", r["fwd"],
          "lat", r["lat"], "end", r["end_lx"], r["end_ay"], r["end_lane"],
          "recv slot", r["receiver_slot"], r["receiver_name"],
          "opp@kick", r.get("nearest_opp_to_receiver_at_kick"),
          "opp@comp", r.get("nearest_opp_to_receiver_at_completion"),
          "landing_opp", r["nearest_opp_to_landing_at_kick"],
          "recv2landing", r.get("receiver_to_landing_at_kick"))
print("\n== 母数外30-40パス")
for r in out["outside_30_40_pass_rows"]:
    print(r["side"], r["date"], r["minute"], "dist", r["dist"], "type", r["type"],
          "完了", r["receiver_recorded"], "局面内", r["in_any_seq"], "最初", r["seq_first"],
          "fwd", r["fwd"], "lat", r["lat"], "end", r["end_lx"], r["end_ay"], r["end_lane"])
