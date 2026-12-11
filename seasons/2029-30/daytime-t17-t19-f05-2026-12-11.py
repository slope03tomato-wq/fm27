#!/usr/bin/env python3
"""fm27 日中2026-12-11 第2巡集計B: T-17／T-19／F-05。

物差しは FORMAT.md 第9節＋ fmlens_metrics.py。
- xGはシュート単位帰属のみ（assign_shot_xg）。1分区切り累積差分は、
  旧報告値の再現確認のためだけに内部で計算し、結論には使わない。
- FORMAT第9節7「数え直しでは母数の切り方を変えず、物差しだけを替える」に従い、
  T-17/T-19は sasai-hazekawa-load-analysis.py の1分単位区間
  （区間開始時スコア、出場は区間フレームの過半、完了パス=種別7・スローイン除外、
  シュート=種別1〜5の全て＝セットプレー由来を含む）をそのまま再現する。
  セットプレーを含むのは旧母数との同一性のためであり、その旨を明記する。
- F-05は angle-recheck-2026-12-10/f05_angle_analysis.py の奪取局面定義をそのまま使い、
  既存JSONに局面明細とxGが無い分だけ、同一局面へシュート単位xGを付け直す。
- 時間は90分制（試合時計の分）。前進パス=完了パスで縦の前進10m以上（旧定義）。
出力: daytime-t17-t19-f05-2026-12-11.json と図1点。
"""
import bisect, collections, importlib.util, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "f05_angle", BASE / "angle-recheck-2026-12-10/f05_angle_analysis.py")
F05 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(F05)

TARGETS = ["Sasai", "Hazekawa", "Kiryu"]
PEERS = ["Sasai", "Hazekawa", "Nakao", "Barreiros", "Hamada", "Kamogawa", "Kiryu"]
BANDS = ["0-30分", "30-60分", "60-75分", "75分以降"]
STATES = ["リード", "同点", "ビハインド"]


def band_of(m):
    return "0-30分" if m < 30 else "30-60分" if m < 60 else "60-75分" if m < 75 else "75分以降"


def r2(x): return round(x, 2) if x is not None else None
def per90(n, minutes): return round(n * 90 / minutes, 2) if minutes else None
def pct(n, d): return round(100 * n / d, 1) if d else None


def load(match, id2name):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    nojima = match["nojima"]; opp = "away" if nojima == "home" else "home"
    sign = 1 if nojima == "home" else -1
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y); return sign * lx, sign * ay

    cur = None
    for f in frames:
        if f["possession"] is not None:
            cur = f["possession"]
        f["_poss"] = cur
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        f["_on"] = {p[1] for p in f["players"] if p[4] and p[2] == nojima and p[1]}
        for p in f["players"]:
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        elx, eay = (to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
                    if e["traj"] else (lx, ay))
        rows.append(dict(type=e["eventType"], flags=e["flags"], team=e["team"],
                         tick=e["tick"], comp=e["completionTick"], period=f["period"],
                         minute=f["displayTick"] / 240, lx=lx, ay=ay, elx=elx, eay=eay,
                         frame_idx=by_tick[e["tick"]], pid=e["playerId"], rid=e["receiverId"]))
    rows.sort(key=lambda r: (r["tick"], r["frame_idx"]))
    diag = {t: M.assign_shot_xg(frames, rows, t) for t in ("home", "away")}
    for d in diag.values():
        d.pop("delay_frames", None)
    return dict(match=match, frames=frames, rows=rows, nojima=nojima, opp=opp,
                halfL=halfL, by_tick=by_tick, to_nojima=to_nojima, diag=diag)


def make_bins(d, name2pid):
    """旧 team_bins の再現＋シュート単位xG＋個人カウンタ。"""
    frames, nojima, opp = d["frames"], d["nojima"], d["opp"]
    bins = {}
    for i, f in enumerate(frames):
        m = int(f["displayTick"] / 240)
        b = bins.setdefault(m, dict(
            date=d["match"]["date"], opponent=d["match"]["opponent"], minute=m,
            frames=0, poss_frames=0, score=f[nojima]["goals"] - f[opp]["goals"],
            xg_start=f[nojima]["xg"], xg_end=f[nojima]["xg"],
            shots=0, opp_shots=0, xg=0.0, opp_xg=0.0, passes_completed=0,
            final_third_receptions=0, on_frames=collections.Counter(),
            recv=collections.Counter(), prog=collections.Counter(),
            ft_recv=collections.Counter()))
        b["frames"] += 1
        if f["possession"] == nojima:
            b["poss_frames"] += 1
        b["xg_end"] = f[nojima]["xg"]
        for pid in f["_on"]:
            b["on_frames"][pid] += 1
    for b in bins.values():
        b["on"] = {pid for pid, n in b["on_frames"].items() if n * 2 >= b["frames"]}
        b["old_xg_1min_diff"] = round(max(0.0, b["xg_end"] - b["xg_start"]), 4)
        b["band"] = band_of(b["minute"])
        b["score_state"] = "リード" if b["score"] > 0 else "ビハインド" if b["score"] < 0 else "同点"
    for r in d["rows"]:
        b = bins.get(int(r["minute"]))
        if not b:
            continue
        if r["type"] in M.SHOT_TYPES:
            k = "" if r["team"] == nojima else "opp_"
            b[k + "shots"] += 1; b[k + "xg"] += r.get("_xg") or 0.0
        if r["team"] == nojima and r["type"] == 7 and not (r["flags"] & M.THROW_BIT):
            b["passes_completed"] += 1
            b["recv"][r["rid"]] += 1
            if r["eay"] - r["ay"] >= 10:
                b["prog"][r["pid"]] += 1
            if M.third_of(r["eay"], d["halfL"]) == "ファイナルサード":
                b["final_third_receptions"] += 1
                b["ft_recv"][r["rid"]] += 1
    return list(bins.values())


def agg(bins):
    n = len(bins)
    if not n:
        return dict(minutes=0)
    s = lambda k: sum(b[k] for b in bins)  # noqa: E731
    poss_min = s("poss_frames") / max(1, s("frames")) * n
    return dict(minutes=n, passes_completed_n=s("passes_completed"),
                passes_completed_per90=per90(s("passes_completed"), n),
                passes_per_possession_minute=r2(s("passes_completed") / poss_min) if poss_min else None,
                possession_pct=pct(s("poss_frames"), s("frames")),
                shots_n=s("shots"), shots_per90=per90(s("shots"), n),
                xg_sum=round(s("xg"), 3), xg_per90=per90(s("xg"), n),
                old_xg_per90_1min_diff=per90(round(s("old_xg_1min_diff"), 3), n),
                opp_shots_n=s("opp_shots"), opp_shots_per90=per90(s("opp_shots"), n),
                opp_xg_sum=round(s("opp_xg"), 3), opp_xg_per90=per90(s("opp_xg"), n),
                final_third_receptions_per90=per90(s("final_third_receptions"), n))


def standardized(ref, target, key, cats):
    """target の層別水準を ref の層構成で重み付け（層が欠ける場合は欠けた層を明示）。"""
    out, missing = {}, []
    for metric in ("passes_completed", "shots", "xg", "opp_xg", "final_third_receptions"):
        tot, wsum = 0.0, 0
        for c in cats:
            w = len([b for b in ref if b[key] == c])
            tb = [b for b in target if b[key] == c]
            if w and not tb:
                missing.append(c); continue
            if w and tb:
                tot += w * sum(b[metric] for b in tb) / len(tb); wsum += w
        out[metric + "_per90"] = per90(tot, wsum) if wsum else None
    out["missing_strata"] = sorted(set(missing))
    return out


def person(bins, pid):
    n = len(bins)
    g = lambda k: sum(b[k][pid] for b in bins)  # noqa: E731
    return dict(minutes=n, receptions_n=g("recv"), receptions_per90=per90(g("recv"), n),
                progressive_n=g("prog"), progressive_per90=per90(g("prog"), n),
                final_third_receptions_n=g("ft_recv"),
                final_third_receptions_per90=per90(g("ft_recv"), n),
                share_of_team_completed_pct=pct(g("recv"), sum(b["passes_completed"] for b in bins)))


def f05_rows(d):
    """f05_angle_analysis.extract と同一の局面切り分け＋シュート単位xG。"""
    frames, rows, nojima, opp = d["frames"], d["rows"], d["nojima"], d["opp"]
    halfL, by_tick, to_nojima = d["halfL"], d["by_tick"], d["to_nojima"]
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1)); start = i
    idx = [r["frame_idx"] for r in rows]
    out = []
    for si, (s, e_idx) in enumerate(segs):
        if frames[s]["_poss"] != nojima:
            continue
        prev = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        if prev != opp:
            continue
        f0 = frames[s]
        seg = rows[bisect.bisect_left(idx, s):bisect.bisect_right(idx, e_idx)]
        shots = [r for r in seg if r["team"] == nojima and r["type"] in M.SHOT_TYPES]
        dist = [r for r in seg if r["team"] == nojima
                and r["type"] in M.PASS_TYPES + M.CROSS_TYPES and not (r["flags"] & M.THROW_BIT)]
        first = dist[0] if dist else None
        winner = next((p for p in f0["players"] if p[0] == f0["holderSlot"] and p[4]), None)
        bx, by = f0["_ball"]
        if winner is None or winner[2] != nojima:
            cand = [(math.hypot(to_nojima(f0["period"], p[3], p[5])[0] - bx,
                                to_nojima(f0["period"], p[3], p[5])[1] - by), p)
                    for p in f0["players"] if p[4] and p[2] == nojima]
            winner = min(cand)[1] if cand else None
        w_deg = F05.facing_deg(f0["period"], winner[6] if winner and len(winner) > 6 else 361,
                               nojima) if winner else None
        r_deg, r_free = None, None
        if first is not None:
            cf = frames[by_tick.get(first["comp"], first["frame_idx"])]
            rp = next((p for p in cf["players"] if p[1] == first["rid"] and p[4]), None)
            if rp is not None:
                r_deg = F05.facing_deg(cf["period"], rp[6] if len(rp) > 6 else 361, nojima)
                rx, ry = to_nojima(cf["period"], rp[3], rp[5])
                ds = [math.hypot(to_nojima(cf["period"], p[3], p[5])[0] - rx,
                                 to_nojima(cf["period"], p[3], p[5])[1] - ry)
                      for p in cf["players"] if p[4] and p[2] == opp]
                r_free = (min(ds) >= 3) if ds else None
        g = (first["eay"] - first["ay"]) if first else None
        out.append(dict(
            date=d["match"]["date"], opponent=d["match"]["opponent"],
            minute=round(f0["displayTick"] / 240, 1),
            winner_facing=F05.facing_class(w_deg),
            first_dir=None if g is None else "後ろ" if g < -2 else "前" if g > 2 else "横",
            safety_receiver=bool(r_free and r_deg is not None and r_deg <= 90),
            reached_ft=any(fr["_ball"][1] > halfL / 3 for fr in frames[s:e_idx + 1]),
            shot=bool(shots), shots_n=len(shots),
            xg=round(sum(r.get("_xg") or 0 for r in shots), 4),
            first_shot_xg=round(shots[0].get("_xg") or 0, 4) if shots else 0.0))
    return out


def cell(rows):
    n = len(rows)
    return dict(n=n, shot_segments=sum(r["shot"] for r in rows),
                shot_pct=pct(sum(r["shot"] for r in rows), n),
                shots_n=sum(r["shots_n"] for r in rows),
                xg_sum=round(sum(r["xg"] for r in rows), 3),
                xg_per_segment=round(sum(r["xg"] for r in rows) / n, 4) if n else None,
                first_shot_xg_per_segment=round(sum(r["first_shot_xg"] for r in rows) / n, 4) if n else None,
                xg_per_shot=round(sum(r["xg"] for r in rows) / sum(r["shots_n"] for r in rows), 3)
                if sum(r["shots_n"] for r in rows) else None,
                reached_ft_pct=pct(sum(r["reached_ft"] for r in rows), n),
                top3_segment_xg_share=round(sum(sorted((r["xg"] for r in rows), reverse=True)[:3])
                                            / sum(r["xg"] for r in rows), 3)
                if sum(r["xg"] for r in rows) else None)


def main():
    matches = B.collect_matches()
    id2name, data = {}, {}
    for m in sorted(matches, key=lambda m: m["date"] != "2029-10-24"):
        data[m["date"]] = load(m, id2name)
    name2pid = {}
    for pid, name in id2name.items():
        name2pid.setdefault(name.split()[-1], pid)
    bins, seg_rows = [], []
    for date in sorted(data):
        d = data[date]
        # ORIENTは試合ごとに変わるため、向き計算のあるF-05は読み直した状態で回す
        bins += make_bins(d, name2pid)
    for date in sorted(data):
        d = load(data[date]["match"], {})   # ORIENT を当該試合へ戻す
        seg_rows += f05_rows(d)
    pid = {n: name2pid.get(n) for n in set(TARGETS + PEERS)}
    on = lambda b, n: pid[n] in b["on"]  # noqa: E731

    # ---- T-17
    absent = [b for b in bins if not on(b, "Hazekawa") and on(b, "Sasai")]
    both = [b for b in bins if on(b, "Hazekawa") and on(b, "Sasai")]
    t17 = dict(
        absent=agg(absent), both=agg(both),
        old_report=dict(absent=dict(minutes=189, passes_completed_per90=354.8,
                                    xg_per90=0.96, shots_per90=7.14),
                        both=dict(minutes=638, passes_completed_per90=482.9,
                                  xg_per90=1.58, shots_per90=9.59)),
        by_score={c: dict(absent=agg([b for b in absent if b["score_state"] == c]),
                          both=agg([b for b in both if b["score_state"] == c])) for c in STATES},
        by_band={c: dict(absent=agg([b for b in absent if b["band"] == c]),
                         both=agg([b for b in both if b["band"] == c])) for c in BANDS},
        by_match={f'{dte} {next(b["opponent"] for b in bins if b["date"] == dte)}':
                  dict(absent=agg([b for b in absent if b["date"] == dte]),
                       both=agg([b for b in both if b["date"] == dte]))
                  for dte in sorted({b["date"] for b in bins})},
        both_standardized_to_absent=dict(
            score=standardized(absent, both, "score_state", STATES),
            band=standardized(absent, both, "band", BANDS),
            match=standardized(absent, both, "date", sorted({b["date"] for b in bins}))),
        composition={k: {c: dict(absent_min=len([b for b in absent if b[k] == c]),
                                 absent_pct=pct(len([b for b in absent if b[k] == c]), len(absent)),
                                 both_min=len([b for b in both if b[k] == c]),
                                 both_pct=pct(len([b for b in both if b[k] == c]), len(both)))
                         for c in cats}
                     for k, cats in (("score_state", STATES), ("band", BANDS))},
        absent_minutes_vs_300=dict(absent=len(absent), threshold=300,
                                   shortfall=300 - len(absent), reached=len(absent) > 300))

    # ---- T-19
    k = [b for b in bins if on(b, "Kiryu")]
    rest = [b for b in bins if not on(b, "Kiryu")]
    segments = []
    for dte in sorted({b["date"] for b in k}):
        ms = sorted(b["minute"] for b in k if b["date"] == dte)
        s = prev = ms[0]
        for m in ms[1:] + [None]:
            if m is None or m > prev + 1:
                seg = [b for b in k if b["date"] == dte and s <= b["minute"] <= prev]
                segments.append(dict(date=dte, opponent=seg[0]["opponent"],
                                     start_min=s, end_min=prev + 1, minutes=len(seg),
                                     score_states=dict(collections.Counter(b["score_state"] for b in seg)),
                                     team=agg(seg), kiryu=person(seg, pid["Kiryu"])))
                if m is not None:
                    s = m
            prev = m if m is not None else prev
    peers = {}
    for n in PEERS:
        if not pid.get(n):
            continue
        peers[n] = dict(in_kiryu_bins=person([b for b in k if on(b, n)], pid[n]),
                        outside_kiryu_bins=person([b for b in rest if on(b, n)], pid[n]),
                        all_own_bins=person([b for b in bins if on(b, n)], pid[n]))
    team_k, team_all, team_rest = agg(k), agg(bins), agg(rest)
    uplift = team_k["passes_completed_per90"] / team_all["passes_completed_per90"]
    t19 = dict(
        kiryu_bins=person(k, pid["Kiryu"]), minutes_vs_300=dict(
            bin_minutes=len(k), old_report_minutes=171, threshold=300, reached=len(k) > 300),
        old_report=dict(minutes=171, receptions_per90=51.2, progressive_per90=13.7,
                        final_third_receptions_per90=16.9),
        segments=segments,
        composition={key: {c: dict(kiryu_min=len([b for b in k if b[key] == c]),
                                   kiryu_pct=pct(len([b for b in k if b[key] == c]), len(k)),
                                   all_min=len([b for b in bins if b[key] == c]),
                                   all_pct=pct(len([b for b in bins if b[key] == c]), len(bins)),
                                   kiryu=person([b for b in k if b[key] == c], pid["Kiryu"]),
                                   team_in_kiryu=agg([b for b in k if b[key] == c]),
                                   team_all=agg([b for b in bins if b[key] == c]))
                           for c in cats}
                     for key, cats in (("score_state", STATES), ("band", BANDS))},
        by_match={f'{dte} {next(b["opponent"] for b in bins if b["date"] == dte)}':
                  dict(kiryu=person([b for b in k if b["date"] == dte], pid["Kiryu"]),
                       team_in_kiryu=agg([b for b in k if b["date"] == dte]),
                       team_match=agg([b for b in bins if b["date"] == dte]))
                  for dte in sorted({b["date"] for b in bins})},
        team_context=dict(in_kiryu_bins=team_k, outside=team_rest, all=team_all),
        context_adjustment=dict(
            team_pass_uplift_vs_all=round(uplift, 3),
            receptions_per90_raw=person(k, pid["Kiryu"])["receptions_per90"],
            receptions_per90_if_team_pass_rate_were_average=r2(
                person(k, pid["Kiryu"])["receptions_per90"] / uplift),
            progressive_per90_raw=person(k, pid["Kiryu"])["progressive_per90"],
            progressive_per90_adjusted_same_factor=r2(
                person(k, pid["Kiryu"])["progressive_per90"] / uplift),
            note="チーム完了パス／90の比で割り戻す単純換算。前進パスへの適用は同じ係数の仮置き"),
        peers_same_bins=peers,
        co_presence={n: dict(minutes=len([b for b in k if on(b, n)]),
                             pct_of_kiryu=pct(len([b for b in k if on(b, n)]), len(k)))
                     for n in ("Sasai", "Hazekawa")})

    # ---- F-05
    wf = [r for r in seg_rows if r["first_dir"]]
    back = [r for r in wf if r["first_dir"] == "後ろ"]
    a1 = [r for r in back if r["winner_facing"] == "後ろ向き" and r["safety_receiver"]]
    f05 = dict(
        scope=dict(regains=len(seg_rows), with_first=len(wf),
                   no_first=cell([r for r in seg_rows if not r["first_dir"]])),
        existing_json_check="angle-recheck-2026-12-10/f05-angle-analysis.json は集計値のみで"
                            "局面明細・シュート本数・xGを持たないため、訂正後xGの表は既存明細だけでは作れない。"
                            "同一定義で局面を切り直し、件数の一致を確認してからxGを付けた",
        main_table={c: {dr: cell([r for r in wf if r["winner_facing"] == c and r["first_dir"] == dr])
                        for dr in ("後ろ", "横", "前")} for c in ("前向き", "横向き", "後ろ向き")},
        by_dir={dr: cell([r for r in wf if r["first_dir"] == dr]) for dr in ("後ろ", "横", "前")},
        a1_vs_back=dict(
            a1_safety=cell(a1), all_back=cell(back),
            back_excluding_a1=cell([r for r in back if id(r) not in {id(x) for x in a1}]),
            back_winner_back=cell([r for r in back if r["winner_facing"] == "後ろ向き"]),
            back_winner_back_no_safety=cell([r for r in back if r["winner_facing"] == "後ろ向き"
                                             and not r["safety_receiver"]]),
            forward_all=cell([r for r in wf if r["first_dir"] == "前"])))

    out = dict(scope=dict(matches=len(matches),
                          dates=[f'{m["date"]} {m["opponent"]}' for m in matches],
                          bin_minutes_total=len(bins), player_ids_resolved=sorted(n for n, v in pid.items() if v),
                          shot_xg_diagnostics={dte: data[dte]["diag"] for dte in sorted(data)},
                          definitions="docstring参照。xG=シュート単位帰属、1分単位区間は旧母数の再現"
                                      "（セットプレー由来のシュート含む）、前進パス=完了で縦10m以上"),
               t17=t17, t19=t19, f05=f05, f05_segments=seg_rows)
    (BASE / "daytime-t17-t19-f05-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    make_fig(out)
    print(json.dumps({k: out[k] for k in ("scope", "t17", "t19", "f05")},
                     ensure_ascii=False, indent=1)[:12000])


def make_fig(o):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fnt in font_manager.findSystemFonts():
        if "Noto" in fnt and "CJK" in fnt:
            font_manager.fontManager.addfont(fnt)
    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Noto Serif CJK JP", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    ax = axes[0]
    cats = STATES; x = range(len(cats))
    for i, (k, lab, col) in enumerate((("absent", "Hazekawa不在・Sasai出場", "#c0504d"),
                                       ("both", "両名出場", "#2e6f8e"))):
        vs = [o["t17"]["by_score"][c][k].get("passes_completed_per90") or 0 for c in cats]
        ax.bar([j + (i - .5) * .38 for j in x], vs, .38, label=lab, color=col)
        for j, v in enumerate(vs):
            n = o["t17"]["by_score"][cats[j]][k]["minutes"]
            ax.text(j + (i - .5) * .38, v + 8, f"{v:.0f}\n({n}分)", ha="center", fontsize=8)
    ax.set_xticks(list(x), cats); ax.set_ylim(0, 640); ax.legend(fontsize=8, frameon=False)
    ax.set_title("T-17 スコア状態別の完了パス／90\n（不在は300分未達）", fontsize=11, loc="left")
    ax = axes[1]
    labs = ["Kiryu出場区間", "全区間", "Kiryu不在区間"]
    tc = o["t19"]["team_context"]
    vs = [tc["in_kiryu_bins"]["passes_completed_per90"], tc["all"]["passes_completed_per90"],
          tc["outside"]["passes_completed_per90"]]
    ax.barh(labs[::-1], vs[::-1], color=["#999999", "#2e6f8e", "#c0504d"][::-1], height=.55)
    for i, v in enumerate(vs[::-1]):
        ax.text(v + 6, i, f"{v:.0f}", va="center", fontsize=10)
    ax.set_xlim(0, max(vs) * 1.18)
    ax.set_title("T-19 チーム完了パス／90の文脈\n（Kiryuは300分未達・候補評価に使わない）", fontsize=11, loc="left")
    ax = axes[2]
    a = o["f05"]["a1_vs_back"]
    labs = [f'後ろ向き奪取→後ろ\nセーフティ受け手 ({a["a1_safety"]["n"]}局面)',
            f'1本目「後ろ」全体 ({a["all_back"]["n"]}局面)',
            f'「後ろ」の残り ({a["back_excluding_a1"]["n"]}局面)',
            f'1本目「前」全体 ({a["forward_all"]["n"]}局面)']
    vs = [a[k]["xg_per_segment"] for k in ("a1_safety", "all_back", "back_excluding_a1", "forward_all")]
    ax.barh(labs[::-1], vs[::-1], color=["#999999", "#7aa7bd", "#2e6f8e", "#c0504d"], height=.55)
    for i, v in enumerate(vs[::-1]):
        ax.text(v + .002, i, f"{v:.3f}", va="center", fontsize=10)
    ax.set_xlim(0, max(vs) * 1.25)
    ax.set_title("F-05 同一局面のxG／局面（シュート単位帰属）", fontsize=11, loc="left")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", alpha=.15)
    fig.tight_layout()
    fig.savefig(BASE / "daytime-t17-t19-f05-2026-12-11.png", dpi=170)


if __name__ == "__main__":
    main()
