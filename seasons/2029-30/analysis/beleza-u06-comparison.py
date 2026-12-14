#!/usr/bin/env python3
"""U-06対照分析: ベレーザ側にも同じ第1段座標条件を適用（ベレーザ戦2試合）。
ノジマ側も同じ2試合に絞って再集計し、同試合・同条件で比較する。"""
import collections, json, math, pathlib, statistics, sys
BASE = pathlib.Path.home() / "workspace/goals/fm27-tactics-and-recruitment/files"
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B
import importlib.util
spec = importlib.util.spec_from_file_location("anc", BASE / "available-but-not-chosen-analysis.py")
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)

PASS = (7, 8, 10, 11); SHOT = (1, 2, 3, 4, 5); THROW = 8
DATES = ("2029-09-16", "2029-10-20")

def pct(n, d): return round(100*n/d, 1) if d else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None

def extract_ref(match, ref):
    """refチーム視点（攻撃方向正）でイベント行を作る。A.extract_matchの相手版。"""
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period for p in f["players"] if p[0] == 0 and p[4]]
        if ys: B.ORIENT[period] = -1 if sum(ys)/len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    opp = "away" if ref == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    sign = 1 if ref == "home" else -1
    for f in frames:
        pos = {}
        for p in f["players"]:
            if p[4]:
                lx, ay = B.norm(f["period"], p[3], p[5])
                pos[p[1]] = (sign*lx, sign*ay, p[2])
        f["_pos"] = pos
    rows = []
    for e in events:
        if e["tick"] not in by_tick or e["team"] != ref: continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = B.norm(f["period"], e["lat"], e["lon"]); lx, ay = sign*lx, sign*ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1]); elx, eay = sign*elx, sign*eay
        else: elx, eay = lx, ay
        rows.append(dict(date=match["date"], type=e["eventType"], flags=e["flags"],
                         tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
                         pid=e["playerId"], rid=e["receiverId"], lx=lx, ay=ay, elx=elx, eay=eay,
                         halfL=halfL, frame_idx=by_tick[e["tick"]]))
    rows.sort(key=lambda r: r["tick"])
    shots = [r for r in rows if r["type"] in SHOT]
    def window_end(start_i):
        sf = frames[start_i]; j, loss_i = start_i, None
        while j+1 < len(frames) and frames[j+1]["period"] == sf["period"] and frames[j+1]["displayTick"] - sf["displayTick"] <= 60:
            j += 1
            if frames[j]["possession"] == opp: loss_i = j; break
        return (loss_i if loss_i is not None else j), loss_i
    for r in rows:
        if r["type"] not in PASS or (r["flags"] & THROW): continue
        i = r["frame_idx"]; f = frames[i]
        r["kick_pos"] = dict(f["_pos"]); r["completed"] = r["type"] == 7
        r["gain"] = round(r["eay"] - r["ay"], 2)
        r["pass_dist"] = round(math.hypot(r["elx"]-r["lx"], r["eay"]-r["ay"]), 2)
        r["start_zone"] = B.zone_of(r["lx"], r["ay"], halfL)
        r["end_zone"] = B.zone_of(r["elx"], r["eay"], halfL)
        r["third"] = A.third_of(r["ay"], halfL)
        r["minute"] = round(r["disp"]/240, 1)
        start_i = by_tick.get(r["comp"], i) if r["completed"] else i
        sf = frames[start_i]; end_i, loss_i = window_end(start_i); ef = frames[end_i]
        r["loss15"] = loss_i is not None
        r["xg15"] = round(max(0.0, ef[ref]["xg"] - sf[ref]["xg"]), 4)
        r["shot15"] = any(r["tick"] < s["tick"] <= ef["tick"] for s in shots)
    return rows, ref, opp

def summarize_pid(rows, sender_pid, cand_pid, other_pid, ref, opp):
    recs = []
    for r in rows:
        if r["pid"] != sender_pid: continue
        ev = A.candidate_eval(r["kick_pos"], r["pid"], cand_pid, ref, opp, r["halfL"])
        if ev is None: continue
        oev = A.candidate_eval(r["kick_pos"], r["pid"], other_pid, ref, opp, r["halfL"])
        recs.append(dict(r=r, ev=ev, oev=oev, chosen=(r["rid"] == cand_pid)))
    def block(sub):
        n = len(sub)
        return dict(n=n,
                    stage_like=dict(collections.Counter(A.stage_like(x["r"]) for x in sub).most_common()),
                    gain_median=med([x["r"]["gain"] for x in sub]),
                    loss15_n=sum(x["r"]["loss15"] for x in sub),
                    shot15_n=sum(x["r"]["shot15"] for x in sub),
                    xg15_sum=round(sum(x["r"]["xg15"] for x in sub), 3),
                    receivers=dict(collections.Counter(x["r"]["rid"] for x in sub).most_common(5)))
    geo = [x for x in recs if x["ev"]["geometric_ok"]]
    geo_not = [x for x in geo if not x["chosen"]]
    s1 = [x for x in recs if x["ev"]["stage1_coord_ok"]]
    s1_not = [x for x in s1 if not x["chosen"]]
    s1_not_bu = [x for x in s1_not if x["r"]["third"] != "ファイナルサード"]
    lower = [x for x in s1_not_bu if not A.stage_like(x["r"]).startswith("第1段")]
    return dict(
        denominator=len(recs),
        chosen_rate_stage1=pct(sum(x["chosen"] for x in s1), len(s1)),
        geometric=block(geo), geometric_not_chosen=block(geo_not),
        geometric_not_chosen_not_stage1=block([x for x in geo_not if not x["ev"]["stage1_coord_ok"]]),
        stage1=block(s1), stage1_chosen=block([x for x in s1 if x["chosen"]]),
        stage1_not_chosen=block(s1_not), stage1_not_chosen_buildup=block(s1_not_bu),
        stage1_not_chosen_lower=block(lower),
        lower_long=block([x for x in lower if A.stage_like(x["r"]).startswith("長い前進")]),
        lower_recycle=block([x for x in lower if A.stage_like(x["r"]).startswith("第2段")]),
        same_stage=block([x for x in s1_not_bu if A.stage_like(x["r"]).startswith("第1段")]),
        components=dict(
            denominator=len(recs),
            dist_lt15=sum(x["ev"]["dist"] < 15 for x in recs),
            fwd_ge5=sum(x["ev"]["fwd"] >= 5 for x in recs),
            lane_clear=sum(x["ev"]["lane_min_m"] is None or x["ev"]["lane_min_m"] >= 1.5 for x in recs),
            nearest_ge3=sum(x["ev"]["nearest_opp_m"] is None or x["ev"]["nearest_opp_m"] >= 3 for x in recs),
            support_ok=sum(not [f for f in x["ev"]["fail_reasons"] if "孤立" in f] for x in recs),
            next_ok=sum(x["ev"]["next_option_n"] > 0 for x in recs),
            all=len(s1)),
        cand_fwd_median=med([x["ev"]["fwd"] for x in recs]),
        cand_dist_median=med([x["ev"]["dist"] for x in recs]),
        examples=[dict(date=x["r"]["date"], minute=x["r"]["minute"],
                       sender_zone=x["r"]["start_zone"], cand_zone=x["ev"]["cand_zone"],
                       cand_fwd=x["ev"]["fwd"], cand_dist=x["ev"]["dist"],
                       cand_nearest=x["ev"]["nearest_opp_m"], actual_rid=x["r"]["rid"],
                       actual_gain=x["r"]["gain"], actual_stage=A.stage_like(x["r"]),
                       loss15=x["r"]["loss15"]) for x in lower],
    )

def main():
    matches = {m["date"]: m for m in B.collect_matches()}
    out = {}
    # ベレーザ側（選手IDで同定。2試合共通の先発級選手）
    BEL = dict(
        left_sender=2000230685, left_inside=2000232628, left_outer=2000109429,
        right_sender=2000248549, right_inside=2000232230, right_outer=2000232084)
    rows_b = []
    for d in DATES:
        m = matches[d]
        bel = "away" if m["nojima"] == "home" else "home"
        rows, ref, opp = extract_ref(m, bel)
        for r in rows: r["_ref"], r["_opp"] = ref, opp
        rows_b += [r for r in rows if "kick_pos" in r]
    # candidate_evalは行ごとに相手が同じ（両試合とも相手はノジマ）だが home/away が試合で逆。
    # kick_pos内のteam文字列で判定するため、行単位で ref/opp を渡す必要がある → グループ化して集計
    def summ_grouped(rows, s, c, o):
        parts = []
        for d in DATES:
            sub = [r for r in rows if r["date"] == d]
            if sub:
                parts.append(summarize_pid(sub, s, c, o, sub[0]["_ref"], sub[0]["_opp"]))
        # 単純合算（n系のみ合算、中央値は再計算しない）
        tot = {}
        for k in parts[0]:
            if isinstance(parts[0][k], dict) and "n" in parts[0][k]:
                tot[k] = dict(n=sum(p[k]["n"] for p in parts),
                              loss15_n=sum(p[k]["loss15_n"] for p in parts),
                              shot15_n=sum(p[k]["shot15_n"] for p in parts),
                              xg15_sum=round(sum(p[k]["xg15_sum"] for p in parts), 3),
                              stage_like=dict(collections.Counter(
                                  {kk: sum(p[k]["stage_like"].get(kk, 0) for p in parts)
                                   for kk in set().union(*[p[k]["stage_like"] for p in parts])}).most_common()))
            elif k == "components":
                tot[k] = {kk: sum(p[k][kk] for p in parts) for kk in parts[0][k]}
            elif k == "examples":
                tot[k] = [e for p in parts for e in p[k]]
            elif k == "denominator":
                tot[k] = sum(p[k] for p in parts)
        s1n = tot["stage1"]["n"]; ch = tot["stage1_chosen"]["n"]
        tot["chosen_rate_stage1"] = pct(ch, s1n)
        return tot
    out["beleza"] = dict(
        left_inside=summ_grouped(rows_b, BEL["left_sender"], BEL["left_inside"], BEL["left_outer"]),
        right_inside=summ_grouped(rows_b, BEL["right_sender"], BEL["right_inside"], BEL["right_outer"]),
        left_outer=summ_grouped(rows_b, BEL["left_sender"], BEL["left_outer"], BEL["left_inside"]),
        right_outer=summ_grouped(rows_b, BEL["right_sender"], BEL["right_outer"], BEL["right_inside"]),
    )
    # ノジマ側も同じ2試合だけに絞る（既存スクリプトの集計を流用）
    id2name = {}
    A.extract_match(matches["2029-10-24"], id2name)  # 名前同定用に浦和戦を先に処理
    all_rows, nojima_of = [], {}
    for d in DATES:
        rows, nojima, opp = A.extract_match(matches[d], id2name)
        all_rows += rows; nojima_of[d] = (nojima, opp)
    for r in all_rows:
        r["player"] = id2name.get(r["pid"], ""); r["receiver"] = id2name.get(r["rid"], "")
    name2pid = {}
    for pid, name in id2name.items(): name2pid.setdefault(name.split()[-1], pid)
    attempts = [r for r in all_rows if r["type"] in PASS and not (r["flags"] & THROW)]
    out["nojima_same2"] = dict(
        kitahara_hazekawa=A.summarize_pair(attempts, "Kitahara", "Hazekawa", "Viklund", name2pid, nojima_of),
        shimabukuro_sasai=A.summarize_pair(attempts, "Shimabukuro", "Sasai", "Tomoe", name2pid, nojima_of),
    )
    pathlib.Path("/tmp/beleza_u06_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for side, p in out["beleza"].items():
        print("BELEZA", side, "母数", p["denominator"], "幾何的", p["geometric"]["n"],
              "幾何的未選択", p["geometric_not_chosen"]["n"], "第1段", p["stage1"]["n"],
              "選ばれた", p["stage1_chosen"]["n"], "未選択", p["stage1_not_chosen"]["n"],
              "うち下位", p["stage1_not_chosen_lower"]["n"],
              "(長い前進", p["lower_long"]["n"], "/ 横戻し", p["lower_recycle"]["n"], ")",
              "同段", p["same_stage"]["n"], "選択率", p["chosen_rate_stage1"])
    for k, p in out["nojima_same2"].items():
        print("NOJIMA2試合", k, "母数", p["denominator_pass_attempts_candidate_on_pitch"],
              "幾何的", p["geometric"]["n"], "幾何的未選択", p["geometric_not_chosen"]["n"],
              "第1段", p["stage1_coord"]["n"], "未選択", p["stage1_coord_not_chosen"]["n"],
              "うち下位", p["stage1_not_chosen_actual_lower"]["n"],
              "(長い前進", p["stage1_not_chosen_lower_long"]["n"], "/ 横戻し", p["stage1_not_chosen_lower_recycle"]["n"], ")")

if __name__ == "__main__":
    main()
