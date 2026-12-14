#!/usr/bin/env python3
"""Q-072 ミドル落下回収でファイナルまで届いた43本の最後の球 (2026-12-11夜)。

問い: Q-068 で相手の普通のクリア(ミドルサード落下)を拾った78本は
ファイナルサードのイベントまで43本届いてオープンプレーのシュート0本
だった。届いた43本は「届いてから何が無いか」。T-20と同じ物差し
(入口レーン・受け手記録・ゴール角度・深さ・エリア内人数)で最後の球を見る。

定義 (結果を見る前に固定):
- 主母数43本 = Q-068 json のノジマ回収・落下ミドルサード(回収側基準)・
  reached_final。回収イベント・局面はQ-068と同一の門で再抽出し一致をassert。
- 基準線 = Q-068の通常局面(最初の自軍ボールイベントがオープンプレー)のうち
  ノジマ・ミドルサード開始・ファイナル到達の全件 (43本の一部を含みうる全件で、
  因果の対照でなく水準の目安。重なり件数を出す)。基準線はシュートあり/なしでも分ける。
  浅いクリア16本(相手自陣落下)も同じ物差しで併記する。
- 入口 = 回収(基準線は最初)イベント以降、局面内で実ボールが初めて
  ファイナルサード線を越えたフレーム (T-20の進入瞬間。弾道含む)。
  入口レーンは5レーン。イベント到達なのに実ボール入口が無い分は配分しない。
- 最後の球 = 局面内の回収側最後のボールイベント (Q-068の終わり方と同じ)。
  種別・蹴った選手・位置(5レーン/サード/ゴールラインからの深さ/ゴール角度
  FORMAT第9節14項)・受け手記録の有無・蹴った瞬間のエリア内味方/相手人数と
  最寄り守備者距離・完了tickの実ボール位置(あれば)・次ボールイベントの側。
  受け手記録なし=遮断と断定しない (第9節の結末区分と同じ注意)。
- 届いてからの量: 入口からの秒数・自軍イベント数・完了パス数・クロス数・
  エリア内イベント・最大イベント位置。シュートはオープンプレー分が主。
- 同じ9試合の発見標本の切り直し、小母数43本。判定は動かさず信頼区間も
  出さない。決定C維持 (記録と検証のみ、設定変更の試行提案なし)。

出力: cb-recovery-last-ball-2026-12-11.json / .png。.md は手書き。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("Q68", BASE / "cb-recovery-possessions-2026-12-11.py")
Q = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(Q)
CR, S, B, FM = Q.CR, Q.S, Q.B, Q.FM
NAME = CR.PS.NAME
STEM = "cb-recovery-last-ball-2026-12-11"
Q068 = json.loads((BASE / "cb-recovery-possessions-2026-12-11.json").read_text(encoding="utf-8"))


def pct(k, n): return round(100 * k / n, 1) if n else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def metrics(M, team, r_i, seq):
    s = M.s_of(team); a, b = seq; per = M.frames[r_i]["per"]
    own = [x for x in M.events_in(r_i, b)
           if x["team"] == team and x["eventType"] in FM.BALL_TYPES]
    def coords(x):
        lx, ay = M.conv(M.frames[x["_i"]]["per"], x["lat"], x["lon"])
        return s * lx, s * ay
    dom = [(x, *coords(x)) for x in own if x["eventType"] != FM.CLEAR_TYPE]
    entry = next((k for k in range(r_i, b + 1) if s * M.frames[k]["bay"] > M.halfL / 3), None)
    shots_open = [x for x in own if x["eventType"] in FM.SHOT_TYPES
                  and not (x["flags"] & CR.RESTART) and not M.in_sp(team, x["_i"])]
    out = dict(entry_lane5=None, entry_lane=None, sec_to_entry=None, sec_after_entry=None,
               events_after_entry=None, completed_after_entry=None, crosses_after_entry=None,
               box_event=any(FM.in_box(lx, ay, M.halfL) for _, lx, ay in dom),
               pocket_event=any(FM.is_pocket(lx, ay, M.halfL) for _, lx, ay in dom),
               max_event_ay=round(max((ay for _, _, ay in dom), default=0), 2),
               shots_open=len(shots_open), crosses=sum(x["eventType"] in FM.CROSS_TYPES for x in own),
               completed_passes=sum(x["eventType"] == 7 for x in own),
               duration_sec=round((M.clock[b] - M.clock[r_i]) / 4, 2))
    if entry is not None:
        elx = s * M.frames[entry]["blx"]
        aft = [x for x in own if x["_i"] >= entry]
        out.update(entry_lane5=S.lane5(elx), entry_lane=FM.lane_of(elx), entry_lx=round(elx, 2),
                   sec_to_entry=round((M.clock[entry] - M.clock[r_i]) / 4, 2),
                   sec_after_entry=round((M.clock[b] - M.clock[entry]) / 4, 2),
                   events_after_entry=len(aft),
                   completed_after_entry=sum(x["eventType"] == 7 for x in aft),
                   crosses_after_entry=sum(x["eventType"] in FM.CROSS_TYPES for x in aft))
    if not own:
        out.update(last_kind="記録なし"); return out
    x = own[-1]; lx, ay = coords(x); i = x["_i"]
    pos = M.frames[i]["pos"]
    mates = [(pid, s * p["lx"], s * p["ay"]) for pid, p in pos.items() if p["team"] == team]
    defs = [(pid, s * p["lx"], s * p["ay"]) for pid, p in pos.items() if p["team"] != team]
    ci = M.by_tick.get(x.get("completionTick"))
    comp = None
    if ci is not None and ci >= i and M.frames[ci]["per"] == per:
        comp = (round(s * M.frames[ci]["blx"], 2), round(s * M.frames[ci]["bay"], 2))
    nxt = next((y for y in M.events_in(i, M.frame_after(i, 30))
                if y["tick"] > x["tick"] and y["eventType"] in FM.BALL_TYPES
                and M.frames[y["_i"]]["per"] == per), None)
    k = Q.ev_kind(x["eventType"])
    out.update(
        last_kind=k, last_type=x["eventType"],
        ending=("完了後の記録なし" if k in ("完了パス", "完了クロス")
                else "シュート後" if k == "シュート" else k),
        last_player=NAME.get(x["playerId"], f"名前未確認(id{x['playerId']})"),
        last_lx=round(lx, 2), last_ay=round(ay, 2), last_lane5=S.lane5(lx),
        last_lane=FM.lane_of(lx), last_third=FM.third_of(ay, M.halfL),
        last_depth_m=round(M.halfL - ay, 2),
        last_goal_angle=round(FM.goal_angle_deg(lx, M.halfL - ay), 2),
        last_in_box=FM.in_box(lx, ay, M.halfL), last_pocket=FM.is_pocket(lx, ay, M.halfL),
        last_receiver=bool(x.get("receiverId")) and x.get("receiverSlot") != FM.EVENT_NO_RECEIVER,
        mates_in_box=sum(FM.in_box(px, py, M.halfL) for pid, px, py in mates if pid != x["playerId"]),
        defs_in_box=sum(FM.in_box(px, py, M.halfL) for _, px, py in defs),
        mates_goal_side=sum(py > ay for pid, px, py in mates if pid != x["playerId"]),
        defs_goal_side=sum(py > ay for _, px, py in defs),
        nearest_def_m=round(min((math.hypot(px - lx, py - ay) for _, px, py in defs), default=0), 2),
        comp_lx=comp[0] if comp else None, comp_ay=comp[1] if comp else None,
        comp_in_box=FM.in_box(comp[0], comp[1], M.halfL) if comp else None,
        comp_depth_m=round(M.halfL - comp[1], 2) if comp else None,
        next_side=(None if nxt is None else "自軍" if nxt["team"] == team else "相手"),
        next_kind=Q.ev_kind(nxt["eventType"]) if nxt else None,
        next_restart=bool(nxt["flags"] & CR.RESTART) if nxt else None)
    return out


def extract():
    want43 = {(r["date"], r["tick"]): r for r in Q068["rows"]
              if r["cohort"] == "ノジマ回収" and r["land_third_recoverer"] == "ミドルサード"
              and r["reached_final"]}
    shallow = {(r["date"], r["tick"]): r for r in Q068["rows"]
               if r["cohort"] == "ノジマ回収" and r["land_third_recoverer"] == "ファイナルサード"}
    assert len(want43) == 43 and len(shallow) == 16, (len(want43), len(shallow))
    q064 = {(r["date"], r["tick"]): r for r in Q.Q064["rows"] if r["main"] and r["recovery"] == "相手回収"}
    rows, baseline = [], []
    for m in B.collect_matches():
        M = S.Match(m, {})
        for cohort, want in (("ミドル落下・到達43本", want43), ("浅いクリア16本", shallow)):
            for (date, tick), r68 in want.items():
                if date != m["date"]: continue
                r = q064[(date, tick)]
                e = next(x for x in M.events if x["tick"] == tick
                         and x["eventType"] == FM.CLEAR_TYPE and x["playerId"] == r["kicker_id"])
                i = e["_i"]; per = M.frames[i]["per"]
                team = "away" if e["team"] == "home" else "home"
                nxt = next(x for x in M.events_in(i, M.frame_after(i, 30))
                           if x["tick"] > e["tick"] and x["eventType"] in FM.BALL_TYPES
                           and M.frames[x["_i"]]["per"] == per)
                assert nxt["playerId"] == r["next_player_id"]
                seq, how = Q.find_seq(M, team, nxt["_i"])
                assert seq is not None and list(seq) == r68["seq"], (date, tick, "Q-068局面と不一致")
                mm = metrics(M, team, nxt["_i"], seq)
                assert mm["ending"] == r68["ending"] and mm["shots_open"] == r68["shots_open"]
                rows.append(dict(cohort=cohort, date=date, opponent=m["opponent"],
                                 minute=r68["minute"], tick=tick, recoverer=r68["recoverer"],
                                 cb2=r68["cb2"], kicker_gk=r68["kicker_gk"], beleza=r68["beleza"],
                                 score_nojima=r68["score_nojima"], recovery_ay=r68["recovery_ay"],
                                 seq=list(seq), **mm))
        team = M.noj
        for a, b in M.seqs[team]:
            own = [x for x in M.events_in(a, b)
                   if x["team"] == team and x["eventType"] in FM.BALL_TYPES]
            if not own: continue
            x0 = own[0]
            if x0["flags"] & CR.RESTART or M.in_sp(team, x0["_i"]): continue
            s = M.s_of(team)
            lx, ay = M.conv(M.frames[x0["_i"]]["per"], x0["lat"], x0["lon"])
            if FM.third_of(s * ay, M.halfL) != "ミドルサード": continue
            o = Q.outcome(M, team, x0["_i"], (a, b))
            if not o["reached_final"]: continue
            baseline.append(dict(cohort="通常局面ミドル開始・到達", date=m["date"],
                                 opponent=m["opponent"], beleza=m["date"] in FM.BELEZA_DATES,
                                 seq=[a, b], **metrics(M, team, x0["_i"], (a, b))))
        print(m["date"], len(rows), len(baseline), flush=True)
    return rows, baseline


def summarise(rr):
    n = len(rr)
    def kn(f, rows=rr):
        k = sum(bool(f(r)) for r in rows); return dict(k=k, n=len(rows), pct=pct(k, len(rows)))
    inc = [r for r in rr if r.get("last_kind") in ("未完了パス", "未完了クロス")]
    return dict(
        n=n, with_shot=kn(lambda r: r["shots_open"] > 0), shots=sum(r["shots_open"] for r in rr),
        box_event=kn(lambda r: r["box_event"]), pocket_event=kn(lambda r: r["pocket_event"]),
        with_cross=kn(lambda r: r["crosses"] > 0),
        entry_lane=dict(collections.Counter(r["entry_lane"] or "入口なし" for r in rr)),
        entry_lane5=dict(collections.Counter(r["entry_lane5"] or "入口なし" for r in rr)),
        ending=dict(collections.Counter(r.get("ending") or r.get("last_kind") for r in rr)),
        last_lane=dict(collections.Counter(r.get("last_lane") or "なし" for r in rr)),
        last_lane5=dict(collections.Counter(r.get("last_lane5") or "なし" for r in rr)),
        last_third=dict(collections.Counter(r.get("last_third") or "なし" for r in rr)),
        last_in_box=kn(lambda r: r.get("last_in_box")),
        last_receiver=kn(lambda r: r.get("last_receiver")),
        incomplete_n=len(inc),
        inc_receiver=kn(lambda r: r.get("last_receiver"), inc),
        inc_comp_in_box=kn(lambda r: r.get("comp_in_box"), [r for r in inc if r.get("comp_in_box") is not None]),
        inc_lane=dict(collections.Counter(r["last_lane"] for r in inc)),
        inc_kind=dict(collections.Counter(r["last_kind"] for r in inc)),
        cross_last_n=sum(r.get("last_kind") == "未完了クロス" for r in rr),
        next_side=dict(collections.Counter(r.get("next_side") or "なし" for r in rr)),
        last_players=dict(collections.Counter(r.get("last_player") for r in rr).most_common()),
        medians={k: med([r.get(k) for r in rr]) for k in
                 ("duration_sec", "sec_to_entry", "sec_after_entry", "events_after_entry",
                  "completed_after_entry", "completed_passes", "max_event_ay", "last_depth_m",
                  "last_goal_angle", "mates_in_box", "defs_in_box", "mates_goal_side",
                  "defs_goal_side", "nearest_def_m", "comp_depth_m")},
        inc_medians={k: med([r.get(k) for r in inc]) for k in
                     ("last_depth_m", "last_goal_angle", "mates_in_box", "defs_in_box",
                      "nearest_def_m", "comp_depth_m")})


def figure(main, base, shallow, tabs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(f).exists():
            font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.4))
    ax = axs[0]  # 最後の球の位置 (攻撃↑, ゴールライン約52.5)
    halfL = 52.5
    for y, lab in ((halfL/3, "ファイナルサード線"), (halfL-16.5, "エリア線"), (halfL, "ゴールライン")):
        ax.axhline(y, color="#999", lw=.8); ax.text(35, y+0.6, lab, fontsize=8, ha="right")
    for x in (-20.16, -9.16, 9.16, 20.16): ax.axvline(x, color="#ddd", lw=.8)
    ax.scatter([r["last_lx"] for r in base if r.get("last_lx") is not None],
               [r["last_ay"] for r in base if r.get("last_lx") is not None],
               s=14, color="#bbb", label=f"通常局面{len(base)}局面", zorder=1)
    cols = {"未完了パス": "#c0392b", "未完了クロス": "#2471a3", "完了パス": "#27ae60",
            "完了クロス": "#27ae60", "クリア等": "#7d3c98", "シュート": "#f39c12"}
    for kind, c in cols.items():
        rr = [r for r in main if r.get("last_kind") == kind]
        if rr: ax.scatter([r["last_lx"] for r in rr], [r["last_ay"] for r in rr],
                          s=55, color=c, edgecolors="k", lw=.5, label=f"43本 {kind}{len(rr)}", zorder=3)
    ax.set_xlim(36, -36); ax.set_ylim(0, 56); ax.set_xlabel("横位置 m（画面左＝攻撃側の左）")
    ax.set_ylabel("縦位置 m（攻撃↑）"); ax.set_title("最後の球を蹴った場所"); ax.legend(fontsize=8, loc="lower left")
    ax = axs[1]
    groups = [("43本", tabs["main"]), (f"通常{len(base)}", tabs["base"]),
              ("通常・シュートあり", tabs["base_shot"]), ("浅い16本", tabs["shallow"])]
    keys = [("エリア内イベント", "box_event"), ("クロスあり", "with_cross"), ("シュートあり", "with_shot"),
            ("最後がエリア内", "last_in_box"), ("最後に受け手記録", "last_receiver")]
    w = .18
    for j, (g, t) in enumerate(groups):
        ax.bar([i + (j-1.5)*w for i in range(len(keys))], [t[k]["pct"] or 0 for _, k in keys], w, label=g)
    ax.set_xticks(range(len(keys))); ax.set_xticklabels([k for k, _ in keys], fontsize=9, rotation=20, ha="right")
    ax.set_ylabel("%（分母は各群）"); ax.set_title("届いてからの変換"); ax.legend(fontsize=8)
    ax = axs[2]
    lanes = ["中央", "ハーフスペース", "ワイド"]
    for j, (g, t) in enumerate(groups[:2]):
        for i, src in enumerate(("entry_lane", "last_lane")):
            vals = [pct(t[src].get(x, 0), t["n"]) or 0 for x in lanes]
            ax.bar([q + (j*2+i-1.5)*.18 for q in range(3)], vals, .18,
                   label=f"{g} {'入口' if i==0 else '最後'}")
    ax.set_xticks(range(3)); ax.set_xticklabels(lanes); ax.set_ylabel("%")
    ax.set_title("入口レーンと最後の球のレーン"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(BASE / f"{STEM}.png", dpi=150)


def main():
    rows, baseline = extract()
    main = [r for r in rows if r["cohort"].startswith("ミドル")]
    shallow = [r for r in rows if r["cohort"].startswith("浅い")]
    assert len(main) == 43 and sum(r["shots_open"] for r in main) == 0
    seqs43 = {(r["date"], tuple(r["seq"])) for r in main}
    overlap = sum((r["date"], tuple(r["seq"])) in seqs43 for r in baseline)
    tabs = dict(main=summarise(main), shallow=summarise(shallow), base=summarise(baseline),
                base_shot=summarise([r for r in baseline if r["shots_open"] > 0]),
                base_noshot=summarise([r for r in baseline if r["shots_open"] == 0]),
                main_cb2=summarise([r for r in main if r["cb2"]]),
                main_box=summarise([r for r in main if r["box_event"]]),
                main_no_beleza=summarise([r for r in main if not r["beleza"]]),
                base_excl=summarise([r for r in baseline if (r["date"], tuple(r["seq"])) not in seqs43]),
                base_excl_noshot=summarise([r for r in baseline if (r["date"], tuple(r["seq"])) not in seqs43 and r["shots_open"] == 0]))
    out = dict(title="Q-072 ミドル落下回収でファイナルまで届いた43本の最後の球",
               definitions="スクリプト冒頭。Q-068と同一の門、T-20の物差し、決定C・判定不変",
               checks=dict(main_n=len(main), main_shots_open=0, baseline_n=len(baseline),
                           baseline_overlap_with_43=overlap, shallow_n=len(shallow)),
               tables=tabs, rows=main + shallow, baseline_rows=baseline)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    figure(main, [r for r in baseline if (r["date"], tuple(r["seq"])) not in seqs43], shallow, {**tabs, "base": tabs["base_excl"]})
    print(json.dumps(dict(checks=out["checks"], tables=tabs), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
