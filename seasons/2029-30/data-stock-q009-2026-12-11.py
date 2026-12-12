#!/usr/bin/env python3
"""fm27 Q-009 ノエルのデータストック: 索引の欠け埋め（2026-12-11夜）。

3件を1本で生成する。判定・卒業判断はしない（母数未達のまま）。
1. minute-bins-canonical-2026-12-11.json
   1分単位区間の行明細（共通基盤）。母数の切り方は
   daytime-t17-t19-f05-2026-12-11.py の make_bins をそのまま import して再現し
   （FORMAT.md第9節7）、その行へ列を足すだけ。旧件数を変える抽出はしない。
   【Q-141（2026-12-12、承認B-4／FORMAT第9節20項b）】 受領のサード3×レーン3列を
   両軍分追加した（nojima_receptions_by_third_lane／opp_receptions_by_third_lane）。
   受領は正本どおり完了パス（種別7・スローイン除外）の受け手で、位置は軌跡終点。
   サードは fmlens_metrics.third_of（各チームの攻撃方向基準。相手は180度回転）、
   レーン3は同 side_of（左／中央／右、境界±9.16m）。グリッド合計が両軍の
   完了パス数・ファイナルサード受領数と一致することを reproduction で照合し、
   既存の再現20項目と合わせて main で assert する（壊れたら再生成を止める）。
2. t09-gk-long-s16-2026-12-11.json
   T-09相手GKロング131本へ第9節16項（前進成分・宛先レーン等）を追加。
   母数は nightly-gates-t04-t09-2026-12-10.json detail.gk_opp_long のまま。
3. t16-rows-sub-ids-2026-12-11.json
   T-16局面958行へ substitutions-canonical-2026-12-11.json の交代選手IDを結合。

物差し: FORMAT.md第9節（xG=シュート単位帰属1項、セットプレー除外区間方式4項、
レーン境界6項、スロット2系統13項、GK配球16項、軌跡終点17項、座標・左右18項）。
定義関数は fmlens_metrics.py から import。座標は特記なき限りノジマ基準
（lx+＝ノジマの左、ay+＝ノジマの攻撃方向）。相手基準へは180度回転（両軸反転）。
時間は90分制（試合時計の分、アディショナルタイム込み）。

【Q-006等での使い方】
- minute-bins の rows は1行=1試合×試合時計1分。on_nojima_pids / on_opp_pids が
  出場者集合（区間フレームの半数以上に出ていた選手。旧定義どおり >= 半数）。
  sasai_on / hazekawa_on / kiryu_on はその集合から作った便宜列で、正は集合側。
- T-17 = hazekawa_on=False かつ sasai_on=True（189分）対 両名True（638分）。
  T-19 = kiryu_on=True（区間数177分。フレーム積算170.6分は別系統、下記）。
  T-02 = sasai_on=False（29分）。選手個人の量は nojima_player_counts[pid文字列]。
- 分の2系統を混ぜないこと: 区間数（1分単位区間の個数）と
  frame_dt_minutes（フレーム間隔の積算。sasai-hazekawa-load-analysis.py と同手順で、
  次フレームが同ピリオド・0<=dt<0.1分のときだけ加算）。838.4分／170.6分は後者、
  827区間／177区間／29区間は前者。アディショナルタイムと区間の端の扱いでずれる。
- セットプレーは除外済みの行ではない。旧母数（セットプレー込み）を保ったまま、
  *_open / *_setpiece の列と setpiece_frames_* で後から切れる形にしてある。
  セットプレー区間は第9節4の除外区間方式（コーナーflags64／FK flags16から
  次の保持交代の直前まで。スローイン・GK配球・キックオフは含まない）で、
  シュート／パスの振り分けは「蹴ったチーム自身の除外区間に入っているか」で行う。
- 交代直後は subs_own/subs_opp の minutes_since_at_bin_start（区間開始時点＝
  試合時計の整数分から直前の交代機会までの差）と windows_in_bin（その区間内に
  起きた交代機会）で切る。境界（5分等）は行に焼き込んでいないので測定側で事前固定。
- 同じ区間をT-17とT-19の独立した根拠にしない（Kiryu出場177区間のうち
  Hazekawa不在が大半）。判定はT-17不在300分・T-19出場300分・T-02不在150分到達時で、
  本ファイルは基盤と再現確認まで。
"""
import collections, importlib.util, json, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent

# --- Q-132（2026-12-12、承認A-6(1)）: 凍結assertの部分集合化 ---
# 既存9試合（発見標本）の日付。門（件数・照合・値のassert）は全行でなく
# この部分集合に対して旧件数を再現する形へ書き換えた。新規試合の行は
# 門の対象から外れるだけで、抽出・集計の流れからは落とさない。
# 定義・母数・境界は不変（postmatch-fixed-observation-2026-12-11.md §7-1）。
BASELINE_DATES = frozenset((
    "2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
    "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"))


def _base(rows):
    """既存9試合分の部分集合（発見標本）だけを返す。"""
    return [r for r in rows if r.get("date") in BASELINE_DATES]

sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime_t17", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)
B = D.B

SUBS = json.loads((BASE / "substitutions-canonical-2026-12-11.json").read_text(encoding="utf-8"))
BELEZA = M.BELEZA_DATES


THIRDS = ("自陣サード", "ミドルサード", "ファイナルサード")
LANE3 = ("左", "中央", "右")


def grid_of(counter):
    """受領グリッドの Counter（(サード, レーン3) キー）を9セル全て持つ辞書へ。"""
    return {t: {s: counter.get((t, s), 0) for s in LANE3} for t in THIRDS}


def band15(m):
    return "75-90+分" if m >= 75 else f"{m // 15 * 15}-{(m // 15 + 1) * 15}分"


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def sub_windows(date, label):
    return SUBS["matches"][date]["teams"][label]["windows"]


def entries_of(window, date, label):
    by_pid = {e["pid"]: e for e in SUBS["matches"][date]["teams"][label]["entries"]}
    return [dict(pid=p, name=by_pid.get(p, {}).get("name"),
                 identified=bool(by_pid.get(p, {}).get("name")),
                 slot=by_pid.get(p, {}).get("slot")) for p in window["pids"]]


# ---------------------------------------------------------------- 1. 1分単位区間
def build_bins(data, id2name, name2pid):
    rows = []
    for date in sorted(data):
        d = data[date]
        frames, nojima, opp = d["frames"], d["nojima"], d["opp"]
        legacy = {b["minute"]: b for b in D.make_bins(d, name2pid)}
        sp_frames = {}
        for label, team in (("nojima", nojima), ("opp", opp)):
            ivs = M.setpiece_exclusion_intervals(
                frames, team, [r for r in d["rows"] if r["team"] == team],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
            s = set()
            for lo, hi, kind, e in ivs:
                s.update(range(lo, hi + 1))
            sp_frames[label] = s
        extra = {}
        for i, f in enumerate(frames):
            m = int(f["displayTick"] / 240)
            x = extra.setdefault(m, dict(
                periods=set(), frame_idx_first=i, frame_idx_last=i,
                poss_carried_nojima=0, poss_carried_opp=0, poss_raw_opp=0, poss_raw_none=0,
                setpiece_frames_nojima=0, setpiece_frames_opp=0,
                score_end=None, goals_nojima=0, goals_opp=0,
                on_frames_opp=collections.Counter(), frame_dt=collections.Counter(), bin_dt=0.0))
            x["periods"].add(f["period"]); x["frame_idx_last"] = i
            if f["_poss"] == nojima:
                x["poss_carried_nojima"] += 1
            elif f["_poss"] == opp:
                x["poss_carried_opp"] += 1
            if f["possession"] == opp:
                x["poss_raw_opp"] += 1
            elif f["possession"] is None:
                x["poss_raw_none"] += 1
            if i in sp_frames["nojima"]:
                x["setpiece_frames_nojima"] += 1
            if i in sp_frames["opp"]:
                x["setpiece_frames_opp"] += 1
            x["score_end"] = f[nojima]["goals"] - f[opp]["goals"]
            if i and frames[i - 1]["period"] == f["period"]:
                x["goals_nojima"] += max(0, f[nojima]["goals"] - frames[i - 1][nojima]["goals"])
                x["goals_opp"] += max(0, f[opp]["goals"] - frames[i - 1][opp]["goals"])
            for p in f["players"]:
                if p[4] and p[2] == opp and p[1]:
                    x["on_frames_opp"][p[1]] += 1
            if i + 1 < len(frames) and frames[i + 1]["period"] == f["period"]:
                dt = (frames[i + 1]["displayTick"] - f["displayTick"]) / 240
                if 0 <= dt < 0.1:
                    x["bin_dt"] += dt
                    for pid in f["_on"]:
                        x["frame_dt"][pid] += dt
        ev = {m: dict(
            nojima_passes_open=0, nojima_passes_setpiece=0,
            opp_passes_completed=0, opp_passes_open=0, opp_passes_setpiece=0,
            nojima_pass_attempts=0, opp_pass_attempts=0,
            nojima_crosses=0, opp_crosses=0,
            nojima_shots_open=0, nojima_shots_setpiece=0, nojima_xg_open=0.0, nojima_xg_setpiece=0.0,
            opp_shots_open=0, opp_shots_setpiece=0, opp_xg_open=0.0, opp_xg_setpiece=0.0,
            opp_final_third_receptions=0, player=collections.defaultdict(collections.Counter),
            player_xg=collections.Counter(),
            recv_grid_nojima=collections.Counter(),
            recv_grid_opp=collections.Counter()) for m in legacy}
        for r in d["rows"]:
            m = int(r["minute"])
            if m not in ev:
                continue
            x = ev[m]; own = r["team"] == nojima
            lab = "nojima" if own else "opp"
            in_sp = r["frame_idx"] in sp_frames[lab]
            if r["type"] in M.SHOT_TYPES:
                k = "setpiece" if in_sp else "open"
                x[f"{lab}_shots_{k}"] += 1
                x[f"{lab}_xg_{k}"] += r.get("_xg") or 0.0
                if own:
                    x["player"][r["pid"]]["shots"] += 1
                    x["player_xg"][r["pid"]] += r.get("_xg") or 0.0
            if r["type"] in M.PASS_TYPES and not (r["flags"] & M.THROW_BIT):
                x[f"{lab}_pass_attempts"] += 1
            if r["type"] in M.CROSS_TYPES and not (r["flags"] & (M.CORNER_BIT | M.FK_BIT)):
                x[f"{lab}_crosses"] += 1
            if r["type"] == 7 and not (r["flags"] & M.THROW_BIT):
                k = "setpiece" if in_sp else "open"
                x[f"{lab}_passes_{k}"] += 1
                if own:
                    x["player"][r["pid"]]["passes_completed_by"] += 1
                    # Q-141 受領グリッド（ノジマ攻撃方向基準、軌跡終点）
                    x["recv_grid_nojima"][(M.third_of(r["eay"], d["halfL"]),
                                           M.side_of(r["elx"]))] += 1
                else:
                    x["opp_passes_completed"] += 1
                    if M.third_of(-r["eay"], d["halfL"]) == "ファイナルサード":
                        x["opp_final_third_receptions"] += 1
                    # Q-141 受領グリッド（相手攻撃方向基準へ180度回転、軌跡終点）
                    x["recv_grid_opp"][(M.third_of(-r["eay"], d["halfL"]),
                                        M.side_of(-r["elx"]))] += 1
        wins = {"own": sub_windows(date, "ノジマ"), "opp": sub_windows(date, "相手")}
        for m in sorted(legacy):
            b, x, e = legacy[m], extra[m], ev[m]
            on_n = sorted(b["on"])
            on_o = sorted(p for p, n in x["on_frames_opp"].items() if n * 2 >= b["frames"])
            counts = {}
            for pid in set(b["recv"]) | set(b["prog"]) | set(b["ft_recv"]) | set(e["player"]):
                if not pid:
                    continue
                counts[str(pid)] = dict(
                    receptions=b["recv"][pid], progressive_gain10=b["prog"][pid],
                    final_third_receptions=b["ft_recv"][pid],
                    passes_completed_by=e["player"][pid]["passes_completed_by"],
                    shots=e["player"][pid]["shots"], xg=round(e["player_xg"][pid], 4))
            sub_info = {}
            for key, label in (("own", "ノジマ"), ("opp", "相手")):
                before = [w for w in wins[key] if w["minute"] <= m]
                last = before[-1] if before else None
                sub_info[key] = dict(
                    last_window_minute=last["minute"] if last else None,
                    minutes_since_at_bin_start=round(m - last["minute"], 2) if last else None,
                    windows_made_before_bin=len(before),
                    entries_made_before_bin=sum(w["n"] for w in before),
                    windows_in_bin=[dict(minute=w["minute"], n=w["n"],
                                         entries=entries_of(w, date, label))
                                    for w in wins[key] if int(w["minute"]) == m])
            rows.append(dict(
                date=date, opponent=b["opponent"], beleze=date in BELEZA,
                nojima_side=nojima, minute=m, band=b["band"], band15=band15(m),
                periods=sorted(x["periods"]), frames=b["frames"],
                actual_minutes_frame_dt=round(x["bin_dt"], 4),
                frame_idx_first=x["frame_idx_first"], frame_idx_last=x["frame_idx_last"],
                score_at_bin_start=b["score"], score_state=b["score_state"],
                score_at_bin_end=x["score_end"],
                goals_nojima=x["goals_nojima"], goals_opp=x["goals_opp"],
                on_nojima_pids=on_n, on_opp_pids=on_o,
                on_nojima_names=[id2name.get(p) for p in on_n],
                sasai_on=name2pid["Sasai"] in b["on"],
                hazekawa_on=name2pid["Hazekawa"] in b["on"],
                kiryu_on=name2pid["Kiryu"] in b["on"],
                on_frames_nojima={str(p): n for p, n in b["on_frames"].items()},
                frame_dt_minutes_nojima={str(p): round(v, 5) for p, v in x["frame_dt"].items()},
                possession_frames_raw_nojima=b["poss_frames"],
                possession_frames_raw_opp=x["poss_raw_opp"],
                possession_frames_raw_none=x["poss_raw_none"],
                possession_frames_carried_nojima=x["poss_carried_nojima"],
                possession_frames_carried_opp=x["poss_carried_opp"],
                setpiece_frames_nojima=x["setpiece_frames_nojima"],
                setpiece_frames_opp=x["setpiece_frames_opp"],
                setpiece_interval_in_bin=bool(x["setpiece_frames_nojima"] or x["setpiece_frames_opp"]),
                nojima_passes_completed=b["passes_completed"],
                nojima_final_third_receptions=b["final_third_receptions"],
                nojima_shots=b["shots"], nojima_xg=round(b["xg"], 4),
                opp_shots=b["opp_shots"], opp_xg=round(b["opp_xg"], 4),
                **{k: (round(v, 4) if isinstance(v, float) else v)
                   for k, v in e.items()
                   if k not in ("player", "player_xg", "recv_grid_nojima", "recv_grid_opp")},
                nojima_receptions_by_third_lane=grid_of(e["recv_grid_nojima"]),
                opp_receptions_by_third_lane=grid_of(e["recv_grid_opp"]),
                nojima_player_counts=counts,
                subs_own=sub_info["own"], subs_opp=sub_info["opp"]))
    return rows


def bins_reproduction(rows, name2pid):
    rows = _base(rows)   # Q-132: 再現確認の期待値20項目は既存9試合分に限定して比べる（postmatch §2 共通・区間）
    old = json.loads((BASE / "daytime-t17-t19-f05-2026-12-11.json").read_text(encoding="utf-8"))
    sasai = json.loads((BASE / "sasai-hazekawa-load-analysis.json").read_text(encoding="utf-8"))
    absent = [r for r in rows if not r["hazekawa_on"] and r["sasai_on"]]
    both = [r for r in rows if r["hazekawa_on"] and r["sasai_on"]]
    kiryu = [r for r in rows if r["kiryu_on"]]
    s_off = [r for r in rows if not r["sasai_on"]]

    def pcount(rs, name, key):
        return sum(r["nojima_player_counts"].get(str(name2pid[name]), {}).get(key, 0) for r in rs)

    def frame_min(name):
        return round(sum(r["frame_dt_minutes_nojima"].get(str(name2pid[name]), 0) for r in rows), 1)

    got = dict(
        bin_minutes_total=len(rows),
        t17_absent_minutes=len(absent), t17_both_minutes=len(both),
        t17_absent_passes=sum(r["nojima_passes_completed"] for r in absent),
        t17_both_passes=sum(r["nojima_passes_completed"] for r in both),
        t17_absent_shots=sum(r["nojima_shots"] for r in absent),
        t17_both_shots=sum(r["nojima_shots"] for r in both),
        t17_absent_xg=round(sum(r["nojima_xg"] for r in absent), 3),
        t17_both_xg=round(sum(r["nojima_xg"] for r in both), 3),
        t17_absent_opp_shots=sum(r["opp_shots"] for r in absent),
        t17_both_opp_xg=round(sum(r["opp_xg"] for r in both), 3),
        t19_kiryu_bin_minutes=len(kiryu),
        t19_kiryu_receptions=pcount(kiryu, "Kiryu", "receptions"),
        t19_kiryu_progressive=pcount(kiryu, "Kiryu", "progressive_gain10"),
        t19_kiryu_ft_receptions=pcount(kiryu, "Kiryu", "final_third_receptions"),
        t19_kiryu_with_hazekawa=sum(r["hazekawa_on"] for r in kiryu),
        t19_kiryu_with_sasai=sum(r["sasai_on"] for r in kiryu),
        t02_sasai_absent_bin_minutes=len(s_off),
        t02_sasai_on_bin_minutes=len(rows) - len(s_off),
        sasai_frame_dt_minutes=frame_min("Sasai"),
        kiryu_frame_dt_minutes=frame_min("Kiryu"),
        hazekawa_frame_dt_minutes=frame_min("Hazekawa"))
    expect = dict(
        bin_minutes_total=old["scope"]["bin_minutes_total"],
        t17_absent_minutes=old["t17"]["absent"]["minutes"],
        t17_both_minutes=old["t17"]["both"]["minutes"],
        t17_absent_passes=old["t17"]["absent"]["passes_completed_n"],
        t17_both_passes=old["t17"]["both"]["passes_completed_n"],
        t17_absent_shots=old["t17"]["absent"]["shots_n"],
        t17_both_shots=old["t17"]["both"]["shots_n"],
        t17_absent_xg=old["t17"]["absent"]["xg_sum"],
        t17_both_xg=old["t17"]["both"]["xg_sum"],
        t17_absent_opp_shots=old["t17"]["absent"]["opp_shots_n"],
        t17_both_opp_xg=old["t17"]["both"]["opp_xg_sum"],
        t19_kiryu_bin_minutes=old["t19"]["kiryu_bins"]["minutes"],
        t19_kiryu_receptions=old["t19"]["kiryu_bins"]["receptions_n"],
        t19_kiryu_progressive=old["t19"]["kiryu_bins"]["progressive_n"],
        t19_kiryu_ft_receptions=old["t19"]["kiryu_bins"]["final_third_receptions_n"],
        t19_kiryu_with_hazekawa=old["t19"]["co_presence"]["Hazekawa"]["minutes"],
        t19_kiryu_with_sasai=old["t19"]["co_presence"]["Sasai"]["minutes"],
        t02_sasai_absent_bin_minutes=sasai["both_presence"]["両方不在"]["minutes"],
        sasai_frame_dt_minutes=sasai["roster"]["Sasai"]["minutes"],
        kiryu_frame_dt_minutes=sasai["roster"]["Kiryu"]["minutes"],
        hazekawa_frame_dt_minutes=sasai["roster"]["Hazekawa"]["minutes"])
    mism = {k: dict(got=got[k], expected=v) for k, v in expect.items() if got[k] != v}
    return dict(values=got, expected=expect, mismatches=mism,
                note="T-02の『出場838分』とT-19の『出場171分』はフレーム積算"
                     "（838.4分／170.6分）で、1分単位区間の個数（Sasai出場827区間・"
                     "不在29区間、Kiryu177区間）とは別系統。どちらも本明細から再現する。"
                     "区間総数856＝両名638＋Sasaiのみ189＋両方不在29（Hazekawaのみ0）。"
                     "不在29区間は全部2029-10-07埼玉戦の終盤で、両方不在と同一集合。",
                sasai_absent_bins=[dict(date=r["date"], minute=r["minute"],
                                        score_state=r["score_state"], band=r["band"])
                                   for r in s_off])


def reception_grid_checks(rows):
    """Q-141: 受領グリッドの整合照合（既存9試合分で判定、全行分は合計表のみ）。

    グリッド合計＝完了パス数、ファイナルサード行の合計＝既存の
    ファイナルサード受領数、に両軍とも一致すること。新規試合の行は
    合計表には入るが、照合の判定は既存9試合分に限る（Q-132と同じ形）。
    """
    def grid_total(rs, col):
        return sum(sum(lane.values()) for r in rs for lane in r[col].values())

    def grid_ft(rs, col):
        return sum(sum(r[col]["ファイナルサード"].values()) for r in rs)

    def grid_totals(rs, col):
        return {t: {s: sum(r[col][t][s] for r in rs) for s in LANE3} for t in THIRDS}

    base = _base(rows)
    checks = dict(
        nojima_grid_total_eq_passes_completed=(
            grid_total(base, "nojima_receptions_by_third_lane")
            == sum(r["nojima_passes_completed"] for r in base)),
        nojima_grid_ft_eq_final_third_receptions=(
            grid_ft(base, "nojima_receptions_by_third_lane")
            == sum(r["nojima_final_third_receptions"] for r in base)),
        opp_grid_total_eq_passes_completed=(
            grid_total(base, "opp_receptions_by_third_lane")
            == sum(r["opp_passes_completed"] for r in base)),
        opp_grid_ft_eq_final_third_receptions=(
            grid_ft(base, "opp_receptions_by_third_lane")
            == sum(r["opp_final_third_receptions"] for r in base)))
    return dict(
        checks=checks,
        baseline_values=dict(
            nojima_grid_total=grid_total(base, "nojima_receptions_by_third_lane"),
            nojima_passes_completed=sum(r["nojima_passes_completed"] for r in base),
            nojima_grid_ft=grid_ft(base, "nojima_receptions_by_third_lane"),
            nojima_final_third_receptions=sum(r["nojima_final_third_receptions"] for r in base),
            opp_grid_total=grid_total(base, "opp_receptions_by_third_lane"),
            opp_passes_completed=sum(r["opp_passes_completed"] for r in base),
            opp_grid_ft=grid_ft(base, "opp_receptions_by_third_lane"),
            opp_final_third_receptions=sum(r["opp_final_third_receptions"] for r in base)),
        totals_all_rows=dict(
            nojima=grid_totals(rows, "nojima_receptions_by_third_lane"),
            opp=grid_totals(rows, "opp_receptions_by_third_lane")))


# ---------------------------------------------------------------- 2. T-09 第9節16
def build_t09(data):
    src = json.loads((BASE / "nightly-gates-t04-t09-2026-12-10.json").read_text(encoding="utf-8"))
    detail = src["detail"]["gk_opp_long"]
    rows, unmatched = [], []
    for r in detail:
        d = data[r["date"]]
        cand = [e for e in d["rows"] if e["tick"] == r["tick"] and e["type"] == r["type"]
                and e["team"] == d["opp"]]
        if len(cand) != 1:
            unmatched.append(dict(date=r["date"], tick=r["tick"], type=r["type"], n_candidates=len(cand)))
            continue
        e = cand[0]
        start, end = (-e["lx"], -e["ay"]), (-e["elx"], -e["eay"])  # 相手基準へ180度回転（第9節18）
        g = M.gk_distribution_metrics(start, end, d["halfL"])
        rows.append({**r,
                     "s16_dist_m": g["dist"], "s16_band": g["band"],
                     "s16_fwd_m": g["fwd"], "s16_lat_m": g["lat"],
                     "s16_dest_lane": g["end_lane"],
                     "s16_dest_side_opp": M.side_of(end[0]),
                     "s16_dest_third_opp": g["end_third"],
                     "s16_start_lx_opp": round(start[0], 2), "s16_start_ay_opp": round(start[1], 2),
                     "s16_end_lx_opp": round(end[0], 2), "s16_end_ay_opp": round(end[1], 2),
                     "traj_end_meaning": M.traj_end_meaning(r["type"]),
                     "receiver_recorded": r["completed"]})
    wide = [r for r in rows if r["land_lane"] == "ワイド"]
    table_rows = [dict(dist=r["s16_dist_m"], band=r["s16_band"], fwd=r["s16_fwd_m"],
                       lat=r["s16_lat_m"], end_lane=r["s16_dest_lane"],
                       end_third=r["s16_dest_third_opp"],
                       receiver_recorded=r["receiver_recorded"]) for r in rows]
    repro = dict(
        n=len(rows), unmatched=unmatched,
        land_lane=dict(collections.Counter(r["land_lane"] for r in rows)),
        s16_dest_lane=dict(collections.Counter(r["s16_dest_lane"] for r in rows)),
        lane_mismatches=sum(r["land_lane"] != r["s16_dest_lane"] for r in rows),
        wide_n=len(wide), wide_completed=sum(r["completed"] for r in wide),
        wide_completed_dist_med_legacy_rounded=med([r["dist"] for r in wide if r["completed"]]),
        wide_uncompleted_dist_med_legacy_rounded=med([r["dist"] for r in wide if not r["completed"]]),
        dist_over_30_all=all(r["s16_dist_m"] > 30 for r in rows),
        max_abs_dist_diff_vs_legacy_rounded=round(max(abs(r["s16_dist_m"] - r["dist"]) for r in rows), 3),
        expected=dict(n=131, wide=48, wide_completed=25, central=53, halfspace=30,
                      wide_completed_dist_med=38.7, wide_uncompleted_dist_med=58.9))
    return rows, repro, M.gk_band_table(table_rows)


# ---------------------------------------------------------------- 3. T-16 交代ID結合
def build_t16():
    src = json.loads((BASE / "daytime-t12-t16-2026-12-11.json").read_text(encoding="utf-8"))
    key = next(k for k in src if k.startswith("T-16"))
    rows, problems = [], []
    for r in src[key]["rows"]:
        out = dict(r)
        for pre, label in (("own", "ノジマ"), ("opp", "相手")):
            wins = sub_windows(r["date"], label)
            last_min = r[f"last_{pre}_sub"]
            last = next((w for w in wins if w["minute"] == last_min), None) if last_min is not None else None
            if last_min is not None and last is None:
                problems.append(dict(date=r["date"], minute=r["minute"], side=pre,
                                     last_sub=last_min, windows=[w["minute"] for w in wins]))
            made = wins[:r[f"{pre}_sub_windows"]] if last is None else wins[:wins.index(last) + 1]
            out[f"last_{pre}_sub_entries"] = entries_of(last, r["date"], label) if last else []
            out[f"{pre}_sub_entries_to_date"] = [
                dict(window_minute=w["minute"], **en) for w in made for en in entries_of(w, r["date"], label)]
            if len(out[f"{pre}_sub_entries_to_date"]) != r[f"{pre}_subs_made"]:
                problems.append(dict(date=r["date"], minute=r["minute"], side=pre,
                                     subs_made=r[f"{pre}_subs_made"],
                                     joined=len(out[f"{pre}_sub_entries_to_date"])))
        rows.append(out)
    entries = [e for m in SUBS["matches"].values() for t in m["teams"].values() for e in t["entries"]]
    repro = dict(
        n_rows=len(rows), open_exists=sum(r["open_exists"] for r in rows),
        join_problems=problems,
        canonical_entries=len(entries),
        canonical_named=sum(bool(e["name"]) for e in entries),
        canonical_unidentified=sum(not e["name"] for e in entries),
        unidentified_by_team={
            lab: sum(not e["name"] for m in SUBS["matches"].values()
                     for e in m["teams"][lab]["entries"]) for lab in ("ノジマ", "相手")},
        entries_by_team={
            lab: sum(len(m["teams"][lab]["entries"]) for m in SUBS["matches"].values())
            for lab in ("ノジマ", "相手")},
        rows_with_own_sub=sum(bool(r["own_sub_entries_to_date"]) for r in rows),
        rows_with_opp_sub=sum(bool(r["opp_sub_entries_to_date"]) for r in rows),
        expected=dict(n_rows=958, open_exists=931, canonical_entries=84, canonical_named=46))
    return rows, repro


def dump(name, obj):
    (BASE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    matches = B.collect_matches()
    id2name, data = {}, {}
    for m in sorted(matches, key=lambda m: m["date"] != "2029-10-24"):
        data[m["date"]] = D.load(m, id2name)
    name2pid = {}
    for pid, name in id2name.items():
        name2pid.setdefault(name.split()[-1], pid)
    for m in SUBS["matches"].values():
        for t in m["teams"].values():
            for e in t["starters"] + t["entries"]:
                if e["name"]:
                    id2name.setdefault(e["pid"], e["name"])

    bins = build_bins(data, id2name, name2pid)
    brep = bins_reproduction(bins, name2pid)
    # Q-141: 既存の再現項目が全て再現することと、受領グリッドの整合を assert で確認。
    # 壊れたらここで止めて、基盤JSONは上書きしない。
    assert not brep["mismatches"], f"再現確認の不一致: {brep['mismatches']}"
    gchecks = reception_grid_checks(bins)
    assert all(gchecks["checks"].values()), f"受領グリッド照合の不一致: {gchecks}"
    brep["reception_grid_q141"] = gchecks
    dump("minute-bins-canonical-2026-12-11.json", dict(
        title="1分単位区間の行明細（共通基盤、T-17／T-19／T-02）",
        definitions=dict(
            unit="1行=1試合×試合時計1分（int(displayTick/240)。アディショナルタイム込み、90分制）",
            denominator=f"9試合・{len(bins)}区間。母数の切り方は daytime-t17-t19-f05-2026-12-11.py "
                        "make_bins のまま（FORMAT第9節7）",
            on="区間フレームの半数以上（>=）ピッチに出ていた選手。ノジマは旧定義、相手も同規則",
            score="score_at_bin_start／score_state は区間最初のフレーム（旧定義）。score_at_bin_end を併記",
            passes="完了パス=種別7・スローイン（flags8）除外。試行=種別7/8/10/11・スローイン除外。"
                   "クロス=種別12/13/15/16・コーナー/FK除外。前進パス=完了で縦の前進10m以上（旧定義、軌跡終点基準）",
            shots_xg="シュート=種別1〜5の全て、xG=シュート単位帰属（第9節1）。旧母数はセットプレー込みで、"
                     "*_open／*_setpiece は第9節4の除外区間方式での振り分け（蹴ったチーム自身の区間）",
            minutes_two_systems="区間数と frame_dt_minutes（フレーム積算）は別系統。スクリプト冒頭参照",
            subs="交代機会は substitutions-canonical-2026-12-11.json。差は区間開始時点から",
            coordinates="第9節18。ファイナルサード受領は各チームの攻撃方向基準（相手は180度回転）",
            receptions_grid="Q-141（2026-12-12、承認B-4／第9節20項b）: nojima_receptions_by_third_lane／"
                            "opp_receptions_by_third_lane は受領のサード3×レーン3グリッド（区間内の件数）。"
                            "受領＝完了パス（種別7・スローイン除外）の受け手、正本 make_bins と同一の母数で、"
                            "位置は軌跡終点。サード＝fmlens_metrics.third_of（自陣／ミドル／ファイナル、"
                            "各チームの攻撃方向基準、相手は180度回転）、レーン3＝同 side_of（左／中央／右、"
                            "境界は横位置±9.16m）。9セルの合計はその区間の完了パス数と一致し、"
                            "ファイナルサード行の合計は *_final_third_receptions と一致する（照合は "
                            "reproduction.reception_grid_q141）。選手別スキャンの受領8,780行は定義が違うため合算していない",
            definition_version="FORMAT.md第9節 2026-12-11固定（1・4・6・7・12・13・18項）＋20項（2026-12-12承認B-4）＋ fmlens_metrics.py",
            bin_length_caution="区間は等長ではない。試合時計45〜48分の26区間は両ピリオドが同じ整数分に"
                     "入って約2分ぶん（フレーム約480。通例240）、最終区間は数フレームしかない試合がある。"
                     "旧母数（T-17の189/638等）はこの区間数を分として数えたものなので再現のため変えていないが、"
                     "率の分母に実長が要る測定では actual_minutes_frame_dt を併記すること。"
                     "出場者集合が11人でない区間が4つある（両ピリオド混在3区間と交代が区間中央に当たった1区間。"
                     ">=半数の規則の帰結）",
            judgement="判定はしない。T-17不在189/300分・T-19出場177区間(170.6分)/300分・T-02不在29/150分で全て未達"),
        player_ids={n: name2pid.get(n) for n in ("Sasai", "Hazekawa", "Kiryu")},
        reproduction=brep, rows=bins))

    t09, t09rep, t09table = build_t09(data)
    dump("t09-gk-long-s16-2026-12-11.json", dict(
        title="T-09 相手GKロング131本へFORMAT第9節16項の列追加",
        definitions=dict(
            denominator="9試合・相手GK（イベントのチーム内スロット0、第9節13）の配球のうち"
                        "弦の長さ30m超（ロング。等号はミドル側）131本。母数は "
                        "nightly-gates-t04-t09-2026-12-10.json detail.gk_opp_long のまま変えていない",
            s16="fmlens_metrics.gk_distribution_metrics。距離=軌跡始点→終点の弦、前進成分=相手の攻撃方向基準の"
                "終点縦位置−始点縦位置（符号つき）、横成分=|終点横位置−始点横位置|、宛先レーン=終点のレーン"
                "（|lx|<=9.16中央／<=20.16ハーフスペース／ワイド）、宛先サードも相手基準。"
                "既存列 start_lx/land_lx 等はノジマ基準・小数1桁のままで、s16_* は相手基準・丸め前の座標から計算",
            band="gk_distance_band（等号は上の帯）。母数が30m超なので30m未満は0本",
            traj_end="第9節17。traj_end_meaning を行に付けた。未完了（種別10等）の終点は未実現の行き先が混ざるため、"
                     "前進成分・宛先レーンを『奪われた場所』として一律に読まない。蹴る前の説明変数にも入れない",
            setpiece="GK配球自体が対象で、セットプレー除外（第9節4）の対象外（GK配球は除外しない）",
            old_xg="補助値の旧窓xG（C群、第9節8）は今回数え直していない。行の *_xg15_shot_unit はシュート単位帰属の15秒窓で、"
                   "窓の数字は因果ではない（第9節7）",
            definition_version="FORMAT.md第9節 2026-12-11固定（6・13・16・17・18項）"),
        reproduction=t09rep, band_table=t09table,
        wide_split={k: dict(n=len(v), fwd_med=med([r["s16_fwd_m"] for r in v]),
                            lat_med=med([r["s16_lat_m"] for r in v]),
                            dist_med=med([r["s16_dist_m"] for r in v]),
                            dest_third=dict(collections.Counter(r["s16_dest_third_opp"] for r in v)))
                    for k, v in (("ワイド完了", [r for r in t09 if r["land_lane"] == "ワイド" and r["completed"]]),
                                 ("ワイド未完了", [r for r in t09 if r["land_lane"] == "ワイド" and not r["completed"]]),
                                 ("中央", [r for r in t09 if r["land_lane"] == "中央"]),
                                 ("ハーフスペース", [r for r in t09 if r["land_lane"] == "ハーフスペース"]))},
        rows=t09))

    t16, t16rep = build_t16()
    dump("t16-rows-sub-ids-2026-12-11.json", dict(
        title="T-16 局面明細958行へ交代選手IDの結合",
        definitions=dict(
            denominator="9試合・ノジマ保持958局面（セットプレー除外後 open_exists 931局面）。"
                        "行は daytime-t12-t16-2026-12-11.json T-16.rows のまま、列を足すだけ",
            join="試合日×チーム×交代機会の分（last_own_sub／last_opp_sub）で "
                 "substitutions-canonical-2026-12-11.json の windows へ結合。局面開始までに"
                 "入った全選手（*_sub_entries_to_date）と直前の交代機会の選手（last_*_sub_entries）",
            unidentified="名前が当たらない選手は name=null・identified=false のまま推測で埋めていない。"
                         "pid でのイベント結合は全員分可能",
            caution="複数人交代では誰と誰が替わったかは一意に決まらない（交代明細の注記どおり）。"
                    "入った選手本人の関与の測定自体は今回していない（基盤のみ）。"
                    "dur／open_dur は保持表示基準で、引用時は第9節12の併記が要る",
            definition_version="FORMAT.md第9節 2026-12-11固定（1・4・12・13項）"),
        reproduction=t16rep, rows=t16))

    print(json.dumps(dict(bins=brep["values"], bins_mismatches=brep["mismatches"],
                          reception_grid=gchecks,
                          t09=t09rep, t09_band=t09table, t16=t16rep),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
