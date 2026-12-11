#!/usr/bin/env python3
"""Q-037 既存項目の再検証2件: T-02（旧U-02）と F-13（旧U-13）。2026-12-11夜。

選定（今夜の測定で触れていない4件 T-02/T-04/F-13/T-18 のうち）:
- T-02: 機能集中の集計が 2026-12-09 で最古。セットプレー除外区間方式
  （FORMAT第9節4）・接触フレーム+1（19項）・軌跡終点の留保（17項）・
  シュート単位xG（1項）のどれも機能別表には当たっておらず、相手対照も無い。
- F-13: 物差し自体は 2026-12-11 現行だが、分母が「局面開始帯の局面数」1本で、
  仮説Dの次の測定（帯をずらした感度・試合ごとの形）が未実施。シュートを
  打った時刻へ帰属し、実時間・保持時間の露出で割る形と、同じ定義の自軍鏡像、
  試合を1つ抜いた安定性が無い。継続時間には再開の待ちが入る（12項）ため
  「局面が長い」読みも露出側から確かめ直す。
- 見送り: T-04/T-18 は 2026-12-11 に現行定義＋下流/判断点まで測定済みで、
  残りは母数待ち（T-04 の相手鏡像は母数37局面の判定時に束ねるのが索引の約束）。
  F-22 は新規150本級未達の約束、T-01 はシーズン終わり確定のため触らない。

物差し（FORMAT.md第9節＋fmlens_metrics.py、2026-12-11固定・19項）:
1項 xG=シュート単位帰属のみ / 4項 セットプレー除外区間方式（コーナー64・FK16
から次の保持交代直前まで。スローイン・GK配球・キックオフは除外しない）/
6項 レーン境界・サード / 7項 母数の切り方は旧のまま再現してから物差しだけ替える /
17項 軌跡終点は着地点の観測値として読まない / 18項 座標（ノジマ基準 lx+＝左・
ay+＝攻撃方向、相手基準は180度回転）/ 19項 接触点は完了フレーム+1の実ボール。
時間は90分制。決定C維持（設定試行なし）。母数待ちの判定はしない
（T-02不在29区間/150分、F-13判定はシーズン終わり）。

T-02 の段取り: 旧機能別表（2026-12-09、セットプレー込み・受領位置は軌跡終点）を
同一の切り方で再現 → (a) オープンプレーのみに絞る → (b) 受領位置を接触+1の
実ボールへ替える、の2段で差の出所を分ける。コーナーは機能そのものなので別掲。
完了時刻が使えない完了パス（種別7）は fmlens_metrics.landing_frame の実軌跡
最接近+1 を代用し、件数を明記する。相手対照は同じ定義の「試合×チーム」単位
（相手は9試合で8チームのため、9試合合算の個人占有率とは直接比べない。
ノジマも試合単位に落として並べる）。

F-13 の段取り: 旧の局面分母（f14-rows-forwardness の相手942局面＝F-13の
オープンプレー明細と同一母数）を再現 → シュートを打った時刻へ帰属し直し、
露出を実時間（minute-bins の actual_minutes_frame_dt）と保持時間
（保持表示フレーム/240分。フレームは1分240枚）で割る。帯は15分帯・
5分ずらし・75〜84/84以降（84分は事後の境であることを明記）。自軍鏡像は同一定義。

共通基盤（生データ9試合の読み込みと除外区間）を共有するため1本のスクリプトで
2束を出す: recheck-2026-12-11-night-t02.json / -f13.json と図2点。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime_t17", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)
B = D.B

SASAI = 2000499814
FUNCS = ["receptions", "final_third_receptions", "progressive_gain10",
         "shots", "open_crosses"]
FLAB = dict(receptions="受け手", final_third_receptions="ファイナルサード受け手",
            progressive_gain10="前進10m以上完了パス", shots="シュート",
            open_crosses="オープンプレークロス", corners="コーナー")


def r(x, n=3):
    return round(x, n) if x is not None else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


# ---------------------------------------------------------------- 読み込み
matches = B.collect_matches()
id2name, data = {}, {}
for m in sorted(matches, key=lambda m: m["date"] != "2029-10-24"):
    data[m["date"]] = D.load(m, id2name)
DATES = sorted(data)
assert len(DATES) == 9

events = []          # 機能イベント明細（両チーム）
shot_rows = []       # シュート明細（両チーム、打った時刻）
minutes = {}         # (date, side, pid) -> 実出場分（フレーム積算）
contact_fallback = collections.Counter()

for date in DATES:
    d = data[date]
    frames, noj, opp, halfL = d["frames"], d["nojima"], d["opp"], d["halfL"]
    sp = {}
    for side, team in (("nojima", noj), ("opp", opp)):
        ivs = M.setpiece_exclusion_intervals(
            frames, team, [x for x in d["rows"] if x["team"] == team],
            per_key="period", poss_key="_poss", idx_key="frame_idx")
        s = set()
        for lo, hi, kind, e in ivs:
            s.update(range(lo, hi + 1))
        sp[side] = s
    for i, f in enumerate(frames):
        if i + 1 < len(frames) and frames[i + 1]["period"] == f["period"]:
            dt = (frames[i + 1]["displayTick"] - f["displayTick"]) / 240
            if 0 <= dt < 0.1:
                for p in f["players"]:
                    if p[4] and p[1]:
                        side = "nojima" if p[2] == noj else "opp"
                        minutes[(date, side, p[1])] = minutes.get((date, side, p[1]), 0.0) + dt
    for x in d["rows"]:
        side = "nojima" if x["team"] == noj else "opp"
        s = 1 if side == "nojima" else -1       # そのチームの攻撃方向基準へ
        in_sp = x["frame_idx"] in sp[side]
        base = dict(date=date, opponent=d["match"]["opponent"], side=side,
                    minute=r(x["minute"], 2), type=x["type"], flags=x["flags"],
                    pid=x["pid"], rid=x["rid"], in_setpiece_interval=in_sp,
                    lx=r(s * x["lx"], 2), ay=r(s * x["ay"], 2))
        if x["type"] in M.SHOT_TYPES:
            shot_rows.append({**base, "xg": r(x.get("_xg") or 0.0, 4),
                              "lane": M.lane_of(s * x["lx"]),
                              "in_box": M.in_box(s * x["lx"], s * x["ay"], halfL),
                              "dist_goal_m": r(math.hypot(x["lx"], halfL - s * x["ay"]), 2)})
            events.append({**base, "func": "shots", "actor": x["pid"],
                           "xg": r(x.get("_xg") or 0.0, 4)})
        if x["type"] in M.CROSS_TYPES and (x["flags"] & M.CORNER_BIT):
            events.append({**base, "func": "corners", "actor": x["pid"]})
        elif x["type"] in M.CROSS_TYPES:
            # 旧定義は「コーナー以外は全部オープンプレークロス」でFKフラグのクロスも
            # 含んでいた。第9節7のため母数はそのまま取り、現行段で除外区間が落とす
            events.append({**base, "func": "open_crosses", "actor": x["pid"],
                           "kick_lane": M.lane_of(s * x["lx"])})
        if x["type"] == 7 and not (x["flags"] & M.THROW_BIT):
            # 接触点: 完了フレーム+1の実ボール（第9節19）。完了時刻が使えなければ
            # 実軌跡の最接近フレーム+1（landing_frame の代用、件数を数える）
            j, dist, how = M.landing_frame(frames, x, d["by_tick"])
            if how != "completionTick":
                contact_fallback[side] += 1
            k = min(j + 1, len(frames) - 1)
            if frames[k]["period"] != frames[j]["period"]:
                k = j
            clx, cay = frames[k]["_ball"]
            ev = {**base, "contact_how": how,
                  "traj_end_lx": r(s * x["elx"], 2), "traj_end_ay": r(s * x["eay"], 2),
                  "contact_lx": r(s * clx, 2), "contact_ay": r(s * cay, 2),
                  "traj_end_vs_contact_m": r(math.hypot(x["elx"] - clx, x["eay"] - cay), 2)}
            events.append({**ev, "func": "receptions", "actor": x["rid"]})
            for tag, ay in (("traj", s * x["eay"]), ("contact", s * cay)):
                if M.third_of(ay, halfL) == "ファイナルサード":
                    events.append({**ev, "func": "final_third_receptions",
                                   "actor": x["rid"], "pos_basis": tag})
                if ay - s * x["ay"] >= 10:
                    events.append({**ev, "func": "progressive_gain10",
                                   "actor": x["pid"], "pos_basis": tag})

# 位置基準を持つ機能は行が二重になるので、集計は必ず basis を指定する
def pick(func, basis="contact", open_only=True, side="nojima", dates=None):
    out = []
    for e in events:
        if e["func"] != func or e["side"] != side:
            continue
        if "pos_basis" in e and e["pos_basis"] != basis:
            continue
        if open_only and e["in_setpiece_interval"]:
            continue
        if dates and e["date"] not in dates:
            continue
        out.append(e)
    return out


def shares(rows, pid=SASAI):
    c = collections.Counter(e["actor"] for e in rows if e["actor"])
    n = sum(c.values())
    rank = 1 + sum(1 for v in c.values() if v > c.get(pid, 0))
    top = c.most_common(3)
    return dict(team_total=n, player=c.get(pid, 0), share_pct=pct(c.get(pid, 0), n),
                rank=rank, top3=[dict(pid=p, name=id2name.get(p), n=v,
                                      share_pct=pct(v, n)) for p, v in top])


sasai_min = sum(v for (dt_, sd, p), v in minutes.items() if sd == "nojima" and p == SASAI)
print("Sasai実出場分", r(sasai_min, 1), "接触の代用", dict(contact_fallback))

# ================================================================ T-02
OLD = {  # 2026-12-09 sasai-hazekawa-load-analysis.md / U-02 §2（9試合）
    "receptions": dict(player=441, team_total=4293, share_pct=10.3),
    "final_third_receptions": dict(player=188, team_total=1284, share_pct=14.6),
    "progressive_gain10": dict(player=77, team_total=1240, share_pct=6.2),
    "shots": dict(player=11, team_total=86, share_pct=12.8),
    "open_crosses": dict(player=27, team_total=None, share_pct=13.5),
    "corners": dict(player=20, team_total=49, share_pct=40.8),
}
t02_funcs = {}
for func in FUNCS + ["corners"]:
    steps = {}
    steps["old_reproduction_all_traj"] = shares(
        pick(func, basis="traj", open_only=False))
    if func != "corners":
        steps["open_only_traj"] = shares(pick(func, basis="traj", open_only=True))
        steps["current_open_contact"] = shares(pick(func, basis="contact", open_only=True))
    cur = steps.get("current_open_contact", steps["old_reproduction_all_traj"])
    cur["per90"] = r(cur["player"] * 90 / sasai_min, 2)
    # 90分あたりの順位（出場200分以上）
    rows = pick(func, basis="contact", open_only=(func != "corners"))
    c = collections.Counter(e["actor"] for e in rows if e["actor"])
    mins = collections.Counter()
    for (dt_, sd, p), v in minutes.items():
        if sd == "nojima":
            mins[p] += v
    rates = sorted(((c[p] * 90 / mins[p], p) for p in c if mins[p] >= 200), reverse=True)
    cur["per90_rank_200min"] = 1 + sum(1 for v, p in rates if v > c[SASAI] * 90 / sasai_min)
    cur["per90_top3_200min"] = [dict(name=id2name.get(p), per90=r(v, 2),
                                     minutes=r(mins[p], 0), n=c[p]) for v, p in rates[:3]]
    # 試合を1つ抜いた占有率の幅
    lomo = {}
    for date in DATES:
        sub = shares([e for e in rows if e["date"] != date])
        lomo[date] = dict(share_pct=sub["share_pct"], player=sub["player"],
                          team_total=sub["team_total"], rank=sub["rank"])
    vals = [v["share_pct"] for v in lomo.values()]
    t02_funcs[func] = dict(label=FLAB[func], old_2026_12_09=OLD[func], steps=steps,
                           leave_one_match_out=dict(min=min(vals), max=max(vals),
                                                    by_dropped_date=lomo))
    print(func, {k: (v["player"], v["team_total"], v["share_pct"], v["rank"])
                 for k, v in steps.items()}, "LOMO", min(vals), max(vals))

# 軌跡終点と接触点のずれ（17項・19項の実測、完了パス）
recv_all = [e for e in events if e["func"] == "receptions"]
traj_gap = {sd: dict(n=len([e for e in recv_all if e["side"] == sd]),
                     median_m=med([e["traj_end_vs_contact_m"] for e in recv_all if e["side"] == sd]),
                     over3m=sum(e["traj_end_vs_contact_m"] > 3 for e in recv_all if e["side"] == sd),
                     third_changed=sum(
                         M.third_of(e["traj_end_ay"], 50.325) != M.third_of(e["contact_ay"], 50.325)
                         for e in recv_all if e["side"] == sd))
            for sd in ("nojima", "opp")}
print("軌跡終点vs接触", traj_gap)

# 相手対照: 試合×チーム単位（同一定義・オープンプレー・接触基準）
team_match = []
for date in DATES:
    for side in ("nojima", "opp"):
        row = dict(date=date, side=side,
                   opponent=data[date]["match"]["opponent"], functions={})
        bundle = collections.Counter()
        for func in FUNCS:
            rows = [e for e in pick(func, side=side) if e["date"] == date]
            c = collections.Counter(e["actor"] for e in rows if e["actor"])
            n = sum(c.values())
            if not n:
                row["functions"][func] = dict(team_total=0)
                continue
            top_pid, top_n = c.most_common(1)[0]
            row["functions"][func] = dict(
                team_total=n, top_pid=top_pid, top_name=id2name.get(top_pid),
                top_n=top_n, top_share_pct=pct(top_n, n),
                sasai_n=c.get(SASAI, 0) if side == "nojima" else None,
                sasai_share_pct=pct(c.get(SASAI, 0), n) if side == "nojima" else None)
            if func != "progressive_gain10":   # 束は受け手・崩し・シュート・クロスの4機能
                for p, v in c.items():
                    bundle[p] += v / n
        if bundle:
            bp, bv = bundle.most_common(1)[0]
            row["bundle4"] = dict(top_pid=bp, top_name=id2name.get(bp),
                                  top_sum_share=r(bv, 3),
                                  sasai_sum_share=r(bundle.get(SASAI, 0), 3) if side == "nojima" else None,
                                  sasai_is_top=(bp == SASAI) if side == "nojima" else None)
        team_match.append(row)

def tm_summary(side):
    rows = [x for x in team_match if x["side"] == side]
    out = {}
    for func in FUNCS:
        tops = [x["functions"][func]["top_share_pct"] for x in rows
                if x["functions"][func].get("team_total")]
        out[func] = dict(matches=len(tops), top_share_median=med(tops),
                         top_share_min=min(tops), top_share_max=max(tops))
        if side == "nojima":
            ss = [x["functions"][func]["sasai_share_pct"] for x in rows
                  if x["functions"][func].get("team_total")]
            out[func].update(sasai_share_median=med(ss), sasai_share_min=min(ss),
                             sasai_share_max=max(ss),
                             sasai_top_matches=sum(
                                 x["functions"][func].get("top_pid") == SASAI for x in rows))
    bs = [x["bundle4"]["top_sum_share"] for x in rows if "bundle4" in x]
    out["bundle4"] = dict(matches=len(bs), top_median=med(bs), top_min=min(bs), top_max=max(bs))
    if side == "nojima":
        ss = [x["bundle4"]["sasai_sum_share"] for x in rows if "bundle4" in x]
        out["bundle4"].update(sasai_median=med(ss), sasai_min=min(ss), sasai_max=max(ss),
                              sasai_top_matches=sum(x["bundle4"]["sasai_is_top"] for x in rows))
    return out

contrast = {sd: tm_summary(sd) for sd in ("nojima", "opp")}
print(json.dumps(contrast, ensure_ascii=False))

# 不在区間の出力（旧: 区間数を分として・セットプレー込み → 現行: 実長・オープンプレー）
bins = json.loads((BASE / "minute-bins-canonical-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
def bin_agg(rows):
    n, act = len(rows), sum(x["actual_minutes_frame_dt"] for x in rows)
    g = lambda k: sum(x[k] for x in rows)
    return dict(bins=n, actual_minutes=r(act, 1),
                shots_all=g("nojima_shots"), xg_all=r(g("nojima_xg"), 3),
                shots_open=g("nojima_shots_open"), xg_open=r(g("nojima_xg_open"), 3),
                passes_open=g("nojima_passes_open"),
                opp_shots_open=g("opp_shots_open"), opp_xg_open=r(g("opp_xg_open"), 3),
                old_style_shots_per90=r(g("nojima_shots") * 90 / n, 1) if n else None,
                old_style_xg_per90=r(g("nojima_xg") * 90 / n, 2) if n else None,
                current_shots_open_per90=r(g("nojima_shots_open") * 90 / act, 1) if act else None,
                current_xg_open_per90=r(g("nojima_xg_open") * 90 / act, 2) if act else None,
                current_passes_open_per90=r(g("nojima_passes_open") * 90 / act, 0) if act else None,
                current_opp_shots_open_per90=r(g("opp_shots_open") * 90 / act, 1) if act else None,
                current_opp_xg_open_per90=r(g("opp_xg_open") * 90 / act, 2) if act else None)

presence = dict(
    on=bin_agg([x for x in bins if x["sasai_on"]]),
    absent=bin_agg([x for x in bins if not x["sasai_on"]]),
    absent_context="2029-10-07埼玉戦66〜94分・全てリード時・Hazekawaも不在（同一集合）",
    old_2026_12_09=dict(absent_shots_per90=9.3, absent_xg_per90=2.66,
                        on_shots_per90=9.0, on_xg_per90=1.44,
                        note="旧xGは1分区切り累積差分（第9節1で引用禁止）、分母は区間数、セットプレー込み"),
    # 文脈を揃えた記述（判定ではない）: リード時・60分以降の出場区間
    on_lead_60plus=bin_agg([x for x in bins if x["sasai_on"] and x["score_state"] == "リード"
                            and x["minute"] >= 60]),
)
print(json.dumps(presence, ensure_ascii=False))

t02 = dict(
    title="T-02（旧U-02）再検証: Sasaiの機能集中を現行定義で数え直し、相手の試合単位の集中と並べる",
    definitions=dict(
        denominator="9試合（2029-08-26〜2029-10-24）。機能の切り方は2026-12-09の旧集計のまま"
                    "（受け手=完了パス種別7・スローイン除外の受け手、前進=縦10m以上、"
                    "シュート=種別1〜5、クロス=種別12/13/15/16でコーナー以外（旧定義はFKフラグのクロスも込み）、"
                    "コーナー=クロス種別でflags64）。第9節7",
        steps="old_reproduction_all_traj（セットプレー込み・受領位置=軌跡終点）→ "
              "open_only_traj（第9節4の除外区間方式でオープンプレーのみ）→ "
              "current_open_contact（受領位置=完了フレーム+1の実ボール、第9節19）",
        contact_fallback=dict(contact_fallback),
        contact_fallback_note="完了時刻が使えず実軌跡の最接近+1で代用した完了パスの件数",
        minutes="出場分はフレーム積算（実長）。区間数とは別系統",
        opponent_contrast="試合×チーム単位の1位占有率と4機能（受け手・ファイナルサード受け手・"
                          "シュート・オープンプレークロス）の占有率合計。相手は8チームのため"
                          "9試合合算の個人とは比べず、ノジマも試合単位に落とした。"
                          "1試合のシュートは数本で占有率は粗い（分母は明細に明記）",
        judgement="判定はしない。不在29区間（150分未達）で落ち幅は未測定のまま",
        definition_version="FORMAT.md第9節 2026-12-11固定（1・4・6・7・17・18・19項）＋fmlens_metrics.py"),
    sasai_minutes=r(sasai_min, 1), functions=t02_funcs,
    traj_end_vs_contact=traj_gap, opponent_contrast=contrast,
    team_match_rows=team_match, presence=presence,
    event_rows=[e for e in events if e.get("pos_basis") in (None, "contact")],
)
(BASE / "recheck-2026-12-11-night-t02.json").write_text(
    json.dumps(t02, ensure_ascii=False, indent=1), encoding="utf-8")

# ================================================================ F-13
f14 = json.loads((BASE / "f14-rows-forwardness-2026-12-11.json").read_text(encoding="utf-8"))
seqs = f14["rows_opponent"]
def seq_agg(rows):
    n = len(rows); sh = sum(len(x["shots"]) for x in rows)
    return dict(sequences=n, shot_sequences=sum(bool(x["shot"]) for x in rows),
                shot_seq_pct=pct(sum(bool(x["shot"]) for x in rows), n),
                shots=sh, xg=r(sum(x["xg"] for x in rows), 3),
                xg_per_shot=r(sum(x["xg"] for x in rows) / sh, 3) if sh else None,
                xg_per_seq=r(sum(x["xg"] for x in rows) / n, 4) if n else None)

old_seq = dict(
    before75=seq_agg([x for x in seqs if x["minute"] < 75]),
    from75=seq_agg([x for x in seqs if x["minute"] >= 75]),
    m75_84=seq_agg([x for x in seqs if 75 <= x["minute"] < 84]),
    from84=seq_agg([x for x in seqs if x["minute"] >= 84]),
    expected="75分以降16/179局面8.9%・17本・xG/本0.075、75分より前31/763局面4.1%・31本・0.111、"
             "75〜84分10/82局面12.2%、84分以降6/97局面6.2%（U-13 §2）")
print("局面分母の再現", json.dumps(old_seq, ensure_ascii=False))

BANDS15 = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 999)]
SHIFT5 = [(0, 20), (20, 35), (35, 50), (50, 65), (65, 80), (80, 999)]
CORE = [(0, 60), (60, 75), (75, 84), (84, 999)]
def lab(a, b):
    return f"{a}分以降" if b > 200 else f"{a}〜{b}分"

def exposure(a, b, side, dates=None):
    rows = [x for x in bins if a <= x["minute"] < b and (not dates or x["date"] in dates)]
    poss_key = "possession_frames_carried_nojima" if side == "nojima" else "possession_frames_carried_opp"
    return (sum(x["actual_minutes_frame_dt"] for x in rows),
            sum(x[poss_key] for x in rows) / 240, len(rows))

def band_table(band_list, side, dates=None, open_only=True):
    out = {}
    for a, b in band_list:
        rows = [x for x in shot_rows if x["side"] == side and a <= x["minute"] < b
                and (not open_only or not x["in_setpiece_interval"])
                and (not dates or x["date"] in dates)]
        act, poss, nb = exposure(a, b, side, dates)
        xg = sum(x["xg"] for x in rows)
        out[lab(a, b)] = dict(
            shots=len(rows), xg=r(xg, 3), xg_per_shot=r(xg / len(rows), 3) if rows else None,
            actual_minutes=r(act, 1), possession_minutes=r(poss, 1), bins=nb,
            shots_per90=r(len(rows) * 90 / act, 2) if act else None,
            xg_per90=r(xg * 90 / act, 3) if act else None,
            shots_per10min_possession=r(len(rows) * 10 / poss, 2) if poss else None,
            in_box=sum(x["in_box"] for x in rows),
            dist_goal_median=med([x["dist_goal_m"] for x in rows]))
    return out

tables = {}
for name, bl in (("bands15", BANDS15), ("shift5", SHIFT5), ("core", CORE)):
    tables[name] = {sd: band_table(bl, sd) for sd in ("opp", "nojima")}
    print(name, json.dumps(tables[name], ensure_ascii=False))

def contrast75(dates=None, side="opp"):
    t = band_table([(0, 75), (75, 999)], side, dates)
    a, b = t["0〜75分"], t["75分以降"]
    return dict(before75=a, from75=b,
                shots_per90_ratio=r(b["shots_per90"] / a["shots_per90"], 2) if a["shots_per90"] else None,
                possession_rate_ratio=r(b["shots_per10min_possession"] / a["shots_per10min_possession"], 2)
                if a["shots_per10min_possession"] else None,
                xg_per90_ratio=r(b["xg_per90"] / a["xg_per90"], 2) if a["xg_per90"] else None)

lomo13 = {}
for date in DATES:
    ds = [x for x in DATES if x != date]
    c = contrast75(ds)
    s_before = seq_agg([x for x in seqs if x["minute"] < 75 and x["date"] != date])
    s_from = seq_agg([x for x in seqs if x["minute"] >= 75 and x["date"] != date])
    lomo13[date] = dict(
        dropped_opponent=data[date]["match"]["opponent"],
        shots_per90_ratio=c["shots_per90_ratio"], xg_per90_ratio=c["xg_per90_ratio"],
        possession_rate_ratio=c["possession_rate_ratio"],
        from75_shots=c["from75"]["shots"], from75_xg_per_shot=c["from75"]["xg_per_shot"],
        before75_xg_per_shot=c["before75"]["xg_per_shot"],
        seq_shot_pct_before=s_before["shot_seq_pct"], seq_shot_pct_from75=s_from["shot_seq_pct"],
        seq_from75=f"{s_from['shot_sequences']}/{s_from['sequences']}")
print("F13 LOMO", json.dumps(lomo13, ensure_ascii=False))

per_match13 = {}
for date in DATES:
    per_match13[date] = dict(opponent=data[date]["match"]["opponent"],
                             beleza=date in M.BELEZA_DATES,
                             opp=contrast75([date]), nojima=contrast75([date], "nojima"),
                             seq_from75=seq_agg([x for x in seqs if x["minute"] >= 75 and x["date"] == date]),
                             seq_before75=seq_agg([x for x in seqs if x["minute"] < 75 and x["date"] == date]))

f13 = dict(
    title="F-13（旧U-13）再検証: 終盤の被シュートの山を、打った時刻と実時間・保持時間の露出で数え直す",
    definitions=dict(
        denominator="旧=相手オープンプレー局面942（局面開始帯）。現行の切り直し=オープンプレーの"
                    "シュートを打った時刻へ帰属し、露出は実時間（minute-bins actual_minutes_frame_dt、"
                    "9試合合計866.3分）と保持時間（保持表示フレーム/240。保持表示には再開の待ちが"
                    "入りうるため第9節12の留保つきで、主は実時間）",
        attribution_note="局面開始帯と打った時刻では帯をまたぐ局面のシュートの帰属が変わる。"
                         "本数の差はこの帰属の差であり、どちらかが誤りなのではない。"
                         "加えて相手のオープンプレーシュートは局面明細48本に対しイベント49本で、"
                         "差の1本は2029-10-20ベレーザ戦9.94分（xG0.1751、エリア内）。保持表示の"
                         "局面区間（直近は9.9分開始・0.75秒の局面）の外に落ちて局面分母に入っていない。"
                         "75分より前の側の1本なので終盤の山を強める向きの差ではない",
        band84="84分は相手交代の空白（70.6〜84.3分）から置いた事後の境。感度としてのみ読む",
        mirror="自軍鏡像は同一定義（オープンプレー・打った時刻・同じ露出）",
        judgement="判定はしない（シーズン終わり）。帯あたりのシュートは小標本",
        definition_version="FORMAT.md第9節 2026-12-11固定（1・4・6・7・12・18項）＋fmlens_metrics.py"),
    old_sequence_denominator=old_seq,
    tables=tables,
    contrast75=dict(opp=contrast75(), nojima=contrast75(side="nojima"),
                    opp_without_beleza=contrast75([x for x in DATES if x not in M.BELEZA_DATES]),
                    nojima_without_beleza=contrast75([x for x in DATES if x not in M.BELEZA_DATES], "nojima")),
    leave_one_match_out=lomo13, per_match=per_match13,
    shot_rows=shot_rows,
)
(BASE / "recheck-2026-12-11-night-f13.json").write_text(
    json.dumps(f13, ensure_ascii=False, indent=1), encoding="utf-8")
print("contrast75", json.dumps(f13["contrast75"], ensure_ascii=False))

# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
        break
NAVY, TEAL, GREY, RED = "#1b3a5c", "#2a7f7f", "#9aa5b1", "#b5544a"

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
fig.suptitle("T-02 Sasaiの機能占有率: 旧定義→オープンプレーのみ→接触点基準（9試合）",
             fontsize=12, color=NAVY, weight="bold")
ax = axes[0]
funcs = FUNCS
x = range(len(funcs)); w = 0.26
for k, (step, col, lb) in enumerate((("old_reproduction_all_traj", GREY, "旧（込み・軌跡終点）"),
                                     ("open_only_traj", TEAL, "オープンプレーのみ"),
                                     ("current_open_contact", NAVY, "現行（接触+1）"))):
    vals = [t02_funcs[f]["steps"][step]["share_pct"] for f in funcs]
    ax.bar([i + (k - 1) * w for i in x], vals, width=w, color=col, label=lb)
    for i, v in enumerate(vals):
        ax.text(i + (k - 1) * w, v + 0.3, f"{v}", ha="center", fontsize=8)
ax.set_xticks(list(x))
ax.set_xticklabels([f"{FLAB[f]}\n現行 {t02_funcs[f]['steps']['current_open_contact']['player']}/"
                    f"{t02_funcs[f]['steps']['current_open_contact']['team_total']}" for f in funcs],
                   fontsize=8.5)
ax.set_ylabel("チーム総数に占める割合（%）"); ax.legend(fontsize=8.5); ax.set_ylim(0, 22)
ax = axes[1]
for k, (sd, col, lb) in enumerate((("opp", RED, "相手の1位（試合単位）"),
                                   ("nojima", GREY, "ノジマの1位（試合単位）"))):
    vals = [contrast[sd][f]["top_share_median"] for f in funcs]
    lo = [contrast[sd][f]["top_share_median"] - contrast[sd][f]["top_share_min"] for f in funcs]
    hi = [contrast[sd][f]["top_share_max"] - contrast[sd][f]["top_share_median"] for f in funcs]
    ax.errorbar([i + (k - 0.5) * 0.22 for i in x], vals, yerr=[lo, hi], fmt="o",
                color=col, capsize=3, label=lb)
ax.plot(list(x), [contrast["nojima"][f]["sasai_share_median"] for f in funcs],
        "s", color=NAVY, ms=8, label="Sasai本人（試合単位の中央値）")
ax.set_xticks(list(x)); ax.set_xticklabels([FLAB[f] for f in funcs], fontsize=8.5)
ax.set_ylabel("1試合の占有率（%、中央値と最小〜最大）"); ax.legend(fontsize=8.5); ax.set_ylim(0, 95)
ax.set_title("相手対照（各9試合。シュートは1試合数本で粗い）", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(BASE / "recheck-2026-12-11-night-t02.png", dpi=170)

fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
fig.suptitle("F-13 オープンプレーのシュートを打った時刻へ帰属し、実時間で割る（9試合）",
             fontsize=12, color=NAVY, weight="bold")
for ax, (name, ttl) in zip(axes[:2], (("bands15", "15分帯"), ("shift5", "帯を5分ずらす"))):
    labs = list(tables[name]["opp"]); x = range(len(labs)); w = 0.38
    for k, (sd, col, lb) in enumerate((("opp", RED, "相手（被シュート）"),
                                       ("nojima", NAVY, "ノジマ"))):
        vals = [tables[name][sd][l]["shots_per90"] for l in labs]
        ax.bar([i + (k - 0.5) * w for i in x], vals, width=w, color=col, label=lb)
        for i, l in enumerate(labs):
            ax.text(i + (k - 0.5) * w, vals[i] + 0.15, f"{tables[name][sd][l]['shots']}本",
                    ha="center", fontsize=7.5)
    ax.set_xticks(list(x)); ax.set_xticklabels(labs, fontsize=8.5, rotation=20)
    ax.set_ylabel("シュート／実時間90分"); ax.set_title(ttl, fontsize=10); ax.legend(fontsize=8.5)
ax = axes[2]
labs = list(tables["core"]["opp"]); x = range(len(labs)); w = 0.38
for k, (sd, col, lb) in enumerate((("opp", RED, "相手"), ("nojima", NAVY, "ノジマ"))):
    vals = [tables["core"][sd][l]["xg_per_shot"] or 0 for l in labs]
    ax.bar([i + (k - 0.5) * w for i in x], vals, width=w, color=col, label=lb)
    for i, l in enumerate(labs):
        ax.text(i + (k - 0.5) * w, vals[i] + 0.004,
                f"{vals[i]:.3f}\n{tables['core'][sd][l]['shots']}本", ha="center", fontsize=7.5)
ax.set_xticks(list(x)); ax.set_xticklabels(labs, fontsize=8.5)
ax.set_ylabel("xG／本"); ax.set_title("1本の重さ（84分は事後の境）", fontsize=10); ax.legend(fontsize=8.5, loc="center right"); ax.set_ylim(0, 0.20)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(BASE / "recheck-2026-12-11-night-f13.png", dpi=170)
print("done")
