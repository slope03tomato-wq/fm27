#!/usr/bin/env python3
"""Q-068 CB回収101本の局面単位の行方 (2026-12-11夜)。

問い: Q-064 で相手クリア176本中101本をノジマが拾い (Sokolowska 31・
Tsutsui 30本でCB2枚が61本)、着地10秒以内のシュートは浅いクリアから
4本だけだった。10秒で切らず、その保持局面が終わるまで追うと、どこまで
届き、どこで・どう終わるか。決定C維持 (記録と検証のみ、判定は動かさない)。

定義 (結果を見る前に固定):
- 主母数101本 = Q-064 json の主母数のうち side=相手・recovery=相手回収
  (相手が蹴って反対側=ノジマが次のボールイベントで回収)。「CB回収101本」は
  正確にはノジマ回収101本で、CB2枚 (Sokolowska/Tsutsui) は61本の部分集合
  として必ず分けて出す。鏡像51本 = ノジマのクリアを相手が回収した分。
  回収イベントは Q-064 と同一の門 (蹴った後の最初のボールイベント、同
  ピリオド30秒以内) で再抽出し、選手・種別が json と一致することを assert。
- 保持局面: 既存 seq_indices (保持表示が同一チーム、None 2秒超で切断、
  ピリオド境界で切断)。回収イベントのフレームを含む回収側の局面を採り、
  無ければ表示遅れ (Q-066: 通常0.25秒・裾1〜2秒級) を見て5秒以内に始まる
  最初の回収側局面を採る。それも無ければ「表示局面なし」(拾った直後に
  失った等) として配分せず残す。行方は回収イベントから局面終了までで測り、
  局面が回収より前に始まっていた分は開始オフセットを明細に残す。
- 到達の主物差しはイベント側: 回収側のボールイベント (クリア等を除く)
  開始位置の最大縦位置・サード、ペナルティエリア内イベントの有無、
  シュート (種別1〜5。セットプレー除外区間内・再開フラグつきは分けて数える。
  xGは付けない=Q-064と同じ)。未完了の長い球やクリアの弾道で膨らむ
  フレーム実ボールの最大縦位置は補助として併記し、到達率の主にはしない。
- 終わり方: 局面内の回収側最後のボールイベントの種別
  (未完了パス/未完了クロス/シュート後/クリア等/完了後の記録なし/記録なし。
  Q-058・Q-065と同じ考え方で、記録なし系はタックル・競り合い・ファウル・
  外を判別不能のまま) と、その位置のサード、次に保持表示が出た側。
- 対照 (同じ9試合): ①鏡像51本 ②通常局面の基準線 = 両軍の保持局面のうち
  最初の自軍ボールイベントに再開フラグがなくセットプレー除外区間の外に
  あるもの全件を、その最初のイベントのサード別に同じ物差しで測ったもの
  (クリア回収局面も含む全件。開始の形が違うので因果の対照ではなく
  水準の目安)。層: 落下サード (回収側基準に直す) / CB2枚・その他 /
  ベレーザ除外 / GKが蹴った分。発見標本の切り直しなので信頼区間は出さず、
  試合を1つ抜いた幅を主率に併記する。

出力: cb-recovery-possessions-2026-12-11.json / .png。.md は手書き。
"""
import collections, importlib.util, json, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("CR", BASE / "clearance-recovery-2026-12-11.py")
CR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(CR)
S, B, FM, PS = CR.S, CR.B, CR.FM, CR.PS
STEM = "cb-recovery-possessions-2026-12-11"
Q064 = json.loads((BASE / "clearance-recovery-2026-12-11.json").read_text(encoding="utf-8"))
CB = {"Daria Sokolowska", "Riko Tsutsui"}
THIRDS = ("自陣サード", "ミドルサード", "ファイナルサード")


def pct(k, n): return round(100 * k / n, 1) if n else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def ev_kind(t):
    if t == 7: return "完了パス"
    if t in (8, 10, 11): return "未完了パス"
    if t == 12: return "完了クロス"
    if t in (13, 15, 16): return "未完了クロス"
    if t in FM.SHOT_TYPES: return "シュート"
    if t == FM.CLEAR_TYPE: return "クリア等"
    return f"その他{t}"


def outcome(M, team, r_i, seq):
    """回収(または基準線の最初の)イベントのフレーム r_i から局面終了まで。"""
    s = M.s_of(team); per = M.frames[r_i]["per"]
    if seq is None:
        return dict(seq=None, seq_match="表示局面なし", duration_sec=None,
                    seq_start_offset_sec=None, own_events=0, completed_passes=0,
                    max_event_ay=None, max_third=None, reached_final=False,
                    box_event=False, shots=0, shots_open=0, crosses=0,
                    sec_to_final=None, max_ball_ay=None, ending="表示局面なし",
                    ending_third=None, next_poss=None, restart_events=0)
    a, b = seq
    own = [x for x in M.events_in(r_i, b)
           if x["team"] == team and x["eventType"] in FM.BALL_TYPES]
    def coords(x):
        lx, ay = M.conv(M.frames[x["_i"]]["per"], x["lat"], x["lon"])
        return s * lx, s * ay
    dom = [(x, *coords(x)) for x in own if x["eventType"] != FM.CLEAR_TYPE]
    max_ay = max((ay for _, _, ay in dom), default=None)
    shots = [x for x in own if x["eventType"] in FM.SHOT_TYPES]
    shots_open = [x for x in shots
                  if not (x["flags"] & CR.RESTART) and not M.in_sp(team, x["_i"])]
    fin = [x for x, _, ay in dom if ay > M.halfL / 3]
    if not own:
        ending, ending_third = "記録なし", None
    else:
        k = ev_kind(own[-1]["eventType"])
        ending = ("完了後の記録なし" if k in ("完了パス", "完了クロス")
                  else "シュート後" if k == "シュート" else k)
        ending_third = FM.third_of(coords(own[-1])[1], M.halfL)
    nxt = None
    for k in range(b + 1, min(b + 481, len(M.frames))):
        if M.frames[k]["per"] != per: break
        if M.frames[k]["poss"] is not None:
            nxt = "回収側" if M.frames[k]["poss"] == team else "反対側"; break
    return dict(
        seq=[a, b], duration_sec=round((M.clock[b] - M.clock[r_i]) / 4, 2),
        seq_start_offset_sec=round((M.clock[a] - M.clock[r_i]) / 4, 2),
        own_events=len(own),
        completed_passes=sum(x["eventType"] == 7 for x in own),
        max_event_ay=round(max_ay, 2) if max_ay is not None else None,
        max_third=FM.third_of(max_ay, M.halfL) if max_ay is not None else None,
        reached_final=bool(fin),
        box_event=any(FM.in_box(lx, ay, M.halfL) for _, lx, ay in dom),
        shots=len(shots), shots_open=len(shots_open),
        crosses=sum(x["eventType"] in FM.CROSS_TYPES for x in own),
        sec_to_final=(round((M.clock[fin[0]["_i"]] - M.clock[r_i]) / 4, 2)
                      if fin else None),
        max_ball_ay=round(max(s * M.frames[k]["bay"] for k in range(r_i, b + 1)), 2),
        ending=ending, ending_third=ending_third, next_poss=nxt,
        restart_events=sum(bool(x["flags"] & CR.RESTART) for x in own))


def find_seq(M, team, r_i):
    for a, b in M.seqs[team]:
        if a <= r_i <= b: return (a, b), "回収を含む局面"
    for a, b in M.seqs[team]:
        if a > r_i and (M.clock[a] - M.clock[r_i]) / 4 <= 5 \
                and M.frames[a]["per"] == M.frames[r_i]["per"]:
            return (a, b), "5秒以内に始まる局面"
    return None, "表示局面なし"


def extract():
    want = {}
    for r in Q064["rows"]:
        if r["main"] and r["recovery"] == "相手回収":
            want.setdefault(r["date"], []).append(r)
    rows, baseline = [], []
    for m in B.collect_matches():
        M = S.Match(m, {})
        for r in want.get(m["date"], []):
            # tick はイベント間で重なりうるので種別24・蹴った選手までで同定
            e = next(x for x in M.events if x["tick"] == r["tick"]
                     and x["eventType"] == FM.CLEAR_TYPE
                     and x["playerId"] == r["kicker_id"])
            i = e["_i"]; per = M.frames[i]["per"]
            team = "away" if e["team"] == "home" else "home"   # 回収側
            nxt = next(x for x in M.events_in(i, M.frame_after(i, 30))
                       if x["tick"] > e["tick"] and x["eventType"] in FM.BALL_TYPES
                       and M.frames[x["_i"]]["per"] == per)
            assert nxt["playerId"] == r["next_player_id"] and \
                nxt["eventType"] == r["next_type"], (m["date"], r["tick"], "Q-064回収と不一致")
            assert nxt["team"] == team
            seq, how = find_seq(M, team, nxt["_i"])
            s = M.s_of(team)
            lx, ay = M.conv(per, nxt["lat"], nxt["lon"]); lx, ay = s * lx, s * ay
            o = outcome(M, team, nxt["_i"], seq); o["seq_match"] = how
            cohort = "ノジマ回収" if r["side"] == "相手" else "鏡像(相手回収)"
            rows.append(dict(
                date=m["date"], opponent=m["opponent"], cohort=cohort,
                minute=r["minute"], tick=r["tick"], kicker=r["kicker"],
                kicker_gk=r["kicker_gk"], beleza=r["beleza"],
                score_nojima=r["score_nojima"], q058=r["q058_loss_ending"],
                recoverer=r["next_player"], recoverer_group=r["next_group"],
                cb2=r["next_player"] in CB, recovery_type=ev_kind(nxt["eventType"]),
                recovery_lx=round(lx, 2), recovery_ay=round(ay, 2),
                recovery_third=FM.third_of(ay, M.halfL), recovery_lane=S.lane5(lx),
                land_third_kicker=r["land_third"], land_ay_recoverer=round(-r["land_ay"], 2),
                land_third_recoverer=FM.third_of(-r["land_ay"], M.halfL),
                progress_m=(round(o["max_event_ay"] - ay, 2)
                            if o["max_event_ay"] is not None else None), **o))
        # 基準線: 通常局面全件 (最初の自軍ボールイベントがオープンプレー)
        for team in ("home", "away"):
            for a, b in M.seqs[team]:
                own = [x for x in M.events_in(a, b)
                       if x["team"] == team and x["eventType"] in FM.BALL_TYPES]
                if not own: continue
                x0 = own[0]
                if x0["flags"] & CR.RESTART or M.in_sp(team, x0["_i"]): continue
                s = M.s_of(team)
                lx, ay = M.conv(M.frames[x0["_i"]]["per"], x0["lat"], x0["lon"])
                o = outcome(M, team, x0["_i"], (a, b))
                baseline.append(dict(
                    date=m["date"], side="ノジマ" if team == M.noj else "相手",
                    first_third=FM.third_of(s * ay, M.halfL),
                    first_type=ev_kind(x0["eventType"]), beleza=m["date"] in FM.BELEZA_DATES,
                    duration_sec=o["duration_sec"], reached_final=o["reached_final"],
                    box_event=o["box_event"], shots_open=o["shots_open"],
                    completed_passes=o["completed_passes"], ending=o["ending"]))
        print(m["date"], len(rows), len(baseline), flush=True)
    assert sum(r["cohort"] == "ノジマ回収" for r in rows) == 101
    assert sum(r["cohort"] != "ノジマ回収" for r in rows) == 51
    assert sum(r["cb2"] for r in rows if r["cohort"] == "ノジマ回収") == 61
    return rows, baseline


def summarise(rr):
    n = len(rr)
    def kn(f): k = sum(bool(f(r)) for r in rr); return dict(k=k, n=n, pct=pct(k, n))
    return dict(
        n=n, seq_match=dict(collections.Counter(r["seq_match"] for r in rr)),
        reached_final=kn(lambda r: r["reached_final"]),
        box_event=kn(lambda r: r["box_event"]),
        with_shot_open=kn(lambda r: r["shots_open"] > 0),
        shots_open_total=sum(r["shots_open"] for r in rr),
        shots_total=sum(r["shots"] for r in rr),
        with_cross=kn(lambda r: r["crosses"] > 0),
        max_third=dict(collections.Counter(r["max_third"] or "なし" for r in rr)),
        ending=dict(collections.Counter(r["ending"] for r in rr)),
        ending_third=dict(collections.Counter(r["ending_third"] or "なし" for r in rr)),
        next_poss=dict(collections.Counter(r["next_poss"] or "なし" for r in rr)),
        medians={k: med([r[k] for r in rr]) for k in
                 ("duration_sec", "completed_passes", "own_events", "recovery_ay",
                  "max_event_ay", "progress_m", "sec_to_final", "max_ball_ay",
                  "seq_start_offset_sec")},
        duration_bands={x: sum(lo <= (r["duration_sec"] or -1) < hi for r in rr)
                        for x, lo, hi in (("10秒未満", 0, 10), ("10〜30秒", 10, 30),
                                          ("30〜60秒", 30, 60), ("60秒以上", 60, 10**9))},
        no_seq=sum(r["seq"] is None for r in rr),
        restart_in_seq=sum(r["restart_events"] > 0 for r in rr))


def base_table(bl):
    out = {}
    for side in ("ノジマ", "相手"):
        out[side] = {}
        for t in THIRDS + ("全体",):
            rr = [r for r in bl if r["side"] == side and (t == "全体" or r["first_third"] == t)]
            n = len(rr)
            out[side][t] = dict(
                n=n, reached_final=dict(k=(k := sum(r["reached_final"] for r in rr)), pct=pct(k, n)),
                box_event=dict(k=(k := sum(r["box_event"] for r in rr)), pct=pct(k, n)),
                with_shot_open=dict(k=(k := sum(r["shots_open"] > 0 for r in rr)), pct=pct(k, n)),
                duration_med=med([r["duration_sec"] for r in rr]),
                completed_passes_med=med([r["completed_passes"] for r in rr]))
    return out


def figure(rows, tabs, bl):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(f).exists():
            font_manager.fontManager.addfont(f)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.2))
    # A ファネル
    ax = axs[0]
    groups = [("ノジマ回収\n101本", tabs["ノジマ回収"]), ("うちCB2枚\n61本", tabs["CB2枚"]),
              ("鏡像\n51本", tabs["鏡像"]), ("通常局面\nミドル開始", None)]
    labels = ["ファイナルサード\nイベント", "エリア内\nイベント", "シュートあり"]
    for j, (g, t) in enumerate(groups):
        if t is None:
            d = bl["ノジマ"]["ミドルサード"]
            vals = [d["reached_final"]["pct"], d["box_event"]["pct"], d["with_shot_open"]["pct"]]
            g = f"通常局面\nミドル開始{d['n']}局面"
        else:
            vals = [t["reached_final"]["pct"], t["box_event"]["pct"], t["with_shot_open"]["pct"]]
        ax.bar([x + (j - 1.5) * .2 for x in range(3)], vals, width=.2, label=g)
        for x, v in zip(range(3), vals):
            ax.text(x + (j - 1.5) * .2, v + 1, f"{v:.0f}", ha="center", fontsize=8)
    ax.set_xticks(range(3), labels, fontsize=9); ax.set_ylabel("局面の割合 (%)")
    ax.set_title("A 回収後の局面が届いた所 (イベント側)", fontsize=11)
    ax.legend(fontsize=7.5)
    # B 回収位置→最大位置
    ax = axs[1]
    for coh, c, mk in (("ノジマ回収", "#1565c0", "o"), ("鏡像(相手回収)", "#c62828", "s")):
        rr = [r for r in rows if r["cohort"] == coh and r["max_event_ay"] is not None]
        ax.scatter([r["recovery_ay"] for r in rr], [r["max_event_ay"] for r in rr],
                   s=24, c=c, marker=mk, alpha=.65, edgecolors="none", label=f"{coh} {len(rr)}本")
        rr = [r for r in rr if r["shots_open"]]
        ax.scatter([r["recovery_ay"] for r in rr], [r["max_event_ay"] for r in rr],
                   s=90, facecolors="none", edgecolors=c, lw=1.4)
    for v in (-50.325/3, 50.325/3):
        ax.axhline(v, color="#bdbdbd", lw=.8); ax.axvline(v, color="#bdbdbd", lw=.8)
    ax.plot([-50, 50], [-50, 50], color="#9e9e9e", lw=.8, ls="--")
    ax.set_xlabel("回収イベントの縦位置 ay (m、回収側基準・攻撃→)")
    ax.set_ylabel("局面内の最大イベント縦位置 (m)")
    ax.set_title("B 拾った所からどこまで (丸囲み=シュートあり)", fontsize=11)
    ax.legend(fontsize=8)
    # C 終わり方
    ax = axs[2]
    cats = ["未完了パス", "未完了クロス", "シュート後", "クリア等", "完了後の記録なし",
            "記録なし", "表示局面なし"]
    colors = ["#c62828", "#ef6c00", "#2e7d32", "#6a1b9a", "#90a4ae", "#bdbdbd", "#424242"]
    names = [("ノジマ回収101本", tabs["ノジマ回収"]), ("CB2枚61本", tabs["CB2枚"]),
             ("鏡像51本", tabs["鏡像"])]
    left = [0] * 3
    for c, col in zip(cats, colors):
        vals = [100 * t["ending"].get(c, 0) / t["n"] for _, t in names]
        ax.barh([g for g, _ in names], vals, left=left, color=col, label=c)
        for j, (v, l) in enumerate(zip(vals, left)):
            if v >= 7: ax.text(l + v/2, j, f"{v:.0f}%", ha="center", va="center",
                               fontsize=8.5, color="white")
        left = [l + v for l, v in zip(left, vals)]
    ax.set_xlim(0, 100); ax.set_title("C 局面の終わり方 (最後の自軍イベント)", fontsize=11)
    ax.legend(fontsize=8, loc="lower center", bbox_to_anchor=(.5, -.34), ncol=2)
    fig.tight_layout(); fig.savefig(BASE / f"{STEM}.png", dpi=150)


def main():
    rows, bl = extract()
    noj = [r for r in rows if r["cohort"] == "ノジマ回収"]
    mir = [r for r in rows if r["cohort"] != "ノジマ回収"]
    tabs = {"ノジマ回収": summarise(noj),
            "CB2枚": summarise([r for r in noj if r["cb2"]]),
            "CB以外": summarise([r for r in noj if not r["cb2"]]),
            "鏡像": summarise(mir),
            "ベレーザ除外_ノジマ": summarise([r for r in noj if not r["beleza"]]),
            "GKが蹴った分_ノジマ回収": summarise([r for r in noj if r["kicker_gk"]]),
            "フィールド選手が蹴った分_ノジマ回収": summarise([r for r in noj if not r["kicker_gk"]]),
            "Q-058分_ノジマ回収": summarise([r for r in noj if r["q058"]])}
    tabs["落下サード別_ノジマ回収"] = {t: summarise([r for r in noj if r["land_third_recoverer"] == t])
                                  for t in THIRDS}
    tabs["回収サード別_ノジマ回収"] = {t: summarise([r for r in noj if r["recovery_third"] == t])
                                  for t in THIRDS}
    tabs["試合別_ノジマ回収"] = {d: summarise([r for r in noj if r["date"] == d])
                            for d in sorted({r["date"] for r in noj})}
    lomo = {}
    for d in sorted({r["date"] for r in rows}):
        t = summarise([r for r in noj if r["date"] != d])
        lomo[d] = dict(n=t["n"], reached_final_pct=t["reached_final"]["pct"],
                       box_pct=t["box_event"]["pct"], shot_pct=t["with_shot_open"]["pct"])
    bt = base_table(bl)
    out = dict(title="Q-068 CB回収101本の局面単位の行方",
               definitions="スクリプト冒頭docstringが正",
               checks=dict(nojima=len(noj), cb2=sum(r["cb2"] for r in noj), mirror=len(mir),
                           baseline_n=len(bl)),
               tables=tabs, baseline=bt, leave_one_match_out=lomo, rows=rows)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    figure(rows, tabs, bt)
    print(json.dumps({k: tabs[k] for k in ("ノジマ回収", "CB2枚", "CB以外", "鏡像")},
                     ensure_ascii=False, indent=1))
    print(json.dumps({"落下": {t: {k: v[k] for k in ("n","reached_final","box_event","with_shot_open","shots_open_total","medians","ending")}
                             for t, v in tabs["落下サード別_ノジマ回収"].items()},
                      "基準線": bt, "LOMO": lomo,
                      "GK": tabs["GKが蹴った分_ノジマ回収"]["n"],
                      "FP": {k: tabs["フィールド選手が蹴った分_ノジマ回収"][k] for k in ("n","reached_final","with_shot_open")},
                      "ベレーザ除外": {k: tabs["ベレーザ除外_ノジマ"][k] for k in ("n","reached_final","box_event","with_shot_open")}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
