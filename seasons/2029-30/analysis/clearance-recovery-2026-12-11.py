#!/usr/bin/env python3
"""Q-064 クリア等の落下点と回収率 (2026-12-11夜)。

問い: Q-058 で後方の非対称10.4ポイントのうちクリア等+3.2ポイントだけが
時間帯・スコア・ベレーザ除外のどの層でも相手側に残った。ではそのクリア等は
どこへ落ち、誰が拾い、その後10秒で何が起きるか。相手が蹴り出しても
ノジマが拾えていなければ「質の低い出口を蹴らせた」材料としては弱い。

定義 (結果を見る前に固定):
- 母数の主: 9試合の種別24 (クリア等。大きな蹴り出し・GKの長い配球が
  混ざりうる) のうち、蹴った位置が蹴った側の自陣サード、再開フラグ
  (スローイン8/FK16/自陣FK32/コーナー64) なし、どちらのセットプレー
  除外区間 (FORMAT第9節4、コーナー/FKから次の保持交代まで) にも入らない
  オープンプレー分。Q-058 の喪失窓で終わった分だけを母数にすると
  「表示が交代した」ことに条件づけられて回収率が定義から偏るため、
  主母数は条件づけない自陣サード発の全件とし、Q-058喪失窓の最後の
  イベントだった分は印を付けて部分集合として併記する (Q-058と同一の門で
  再抽出し、クリア等で終わったパス99本を assert)。
- 落下点: FORMAT第9節2/17。completionTick も軌跡終点の座標も使わない。
  着地フレーム= fmlens_metrics.estimate_landing (実ボールが軌跡終点へ
  最初に最接近、8秒以内)、落下点=そのフレームの実ボール座標 (蹴った側
  基準)。終点が未実現の分 (第9節17、種別24の145/393本は3m以内に来ない)
  は最接近距離を明細に残し、3m以内の感度を併記する。ピッチ内=
  |lx|<=34.3125 かつ |ay|<=halfL。
- 回収の主物差し: 第9節3「蹴った後の最初のボールイベント」(同ピリオド、
  30秒以内)。再開フラグつきは外・ファウル経由として分け、
  自軍回収/相手回収/再開経由(自軍・相手)/30秒内なし の5区分。
  最初のイベントが別のクリア等 (跳ね返し) のこともあるため、副次として
  「最初の支配イベント (種別24を除くパス/クロス/シュート)」の側も出す。
  誰が回収したかは次イベントの選手とポジション群代理 (平均縦位置、
  Q-012と同じ代理で公称配置ではない)。
- その後10秒: 着地フレームから10秒 (ピリオド末で切れた分は印)。
  両軍のシュート本数 (xGは付けない)、ボールが蹴った側のファイナルサードへ
  入ったか/自陣サードへ戻ったか (フレーム座標、弾道含む)、窓内の再クリア等、
  10秒時点の保持表示 (補助のみ。Q-066: 表示遅れは通常0.25秒だが
  1〜2秒級の裾が全交代の5.7%以上あり、クロス・クリア直後の時刻の
  細かい判定には使わない)。
- 層: 両軍 / GK・フィールド選手 / 落下サード・レーン / ベレーザ除外 /
  75分前後 / スコア (ノジマ基準) / Q-058部分集合 / ピッチ内着地。
  同じ9試合の発見標本の切り直しなので判定は動かさず、信頼区間も出さず
  試合を1つ抜いた幅を主差に併記する。決定C維持 (記録と検証のみ)。

出力: clearance-recovery-2026-12-11.json / .png。.md は手書き。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("PS", BASE / "press-scenes-2026-12-11.py")
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
S, B, FM, SUBS = PS.S, PS.B, PS.FM, PS.SUBS
STEM = "clearance-recovery-2026-12-11"
HALF_W = 34.3125
RESTART = FM.THROW_BIT | FM.FK_BIT | 32 | FM.CORNER_BIT
CATS = ["自軍回収", "相手回収", "再開経由・自軍", "再開経由・相手", "30秒内イベントなし"]
SIDES = ["ノジマ", "相手"]
EVNAME = PS.EV


def q058_clearance_ticks(M, m):
    """Q-058 extract_rows と同一の門。喪失窓の最後が種別24だった
    イベントtick集合とパス本数を返す。"""
    ticks, n = set(), 0
    for e in M.events:
        if e["eventType"] not in FM.PASS_TYPES:
            continue
        if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
            continue
        team = e["team"]; other = "away" if team == "home" else "home"
        i = e["_i"]
        if M.in_sp(team, i) or e["eventType"] != 7:
            continue
        s = M.s_of(team); per = M.frames[i]["per"]
        lx0, ay0 = M.conv(per, e["lat"], e["lon"]); lx0, ay0 = s * lx0, s * ay0
        if FM.third_of(ay0, M.halfL) != "自陣サード":
            continue
        ci = M.by_tick.get(e.get("completionTick"))
        if ci is None or ci < i or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
            continue
        j = min(ci + 1, len(M.frames) - 1)
        if M.frames[j]["per"] != per or e["receiverId"] not in M.frames[j]["pos"]:
            continue
        end = M.frame_after(j, 10); loss = None
        for k in range(j, end + 1):
            if M.frames[k]["poss"] == other:
                loss = k; break
        if loss is None:
            continue
        own = [x for x in M.events_in(j, loss)
               if x["eventType"] in FM.BALL_TYPES and x["team"] == team]
        if own and own[-1]["eventType"] == FM.CLEAR_TYPE:
            ticks.add(own[-1]["tick"]); n += 1
    return ticks, n


def extract():
    rows, diag, q058_passes = [], collections.Counter(), 0
    for m in B.collect_matches():
        M = S.Match(m, {})
        q_ticks, qn = q058_clearance_ticks(M, m); q058_passes += qn
        # estimate_landing 用のB系ビュー (時刻は単調なclock、ボールはノジマ基準)
        view = [dict(period=f["per"], displayTick=M.clock[k], _ball=(f["blx"], f["bay"]))
                for k, f in enumerate(M.frames)]
        for e in M.events:
            if e["eventType"] != FM.CLEAR_TYPE:
                continue
            diag["種別24全件"] += 1
            team = e["team"]; other = "away" if team == "home" else "home"
            i = e["_i"]; s = M.s_of(team); per = M.frames[i]["per"]
            lx0n, ay0n = M.conv(per, e["lat"], e["lon"])
            lx0, ay0 = s * lx0n, s * ay0n
            in_q058 = e["tick"] in q_ticks
            reason = None
            if FM.third_of(ay0, M.halfL) != "自陣サード":
                reason = "自陣サード発でない"
            elif e["flags"] & RESTART:
                reason = "再開フラグ"
            elif M.in_sp(team, i) or M.in_sp(other, i):
                reason = "セットプレー除外区間"
            if reason:
                diag[f"主母数外_{reason}"] += 1
                if in_q058:
                    diag[f"Q-058分だが主母数外_{reason}"] += 1
                if not in_q058:
                    continue
            elx, eay = (M.conv(per, e["traj"][-1][0], e["traj"][-1][1])
                        if e.get("traj") else (lx0n, ay0n))
            land_i, end_d, land_src = FM.estimate_landing(
                view, dict(frame_idx=i, elx=elx, eay=eay))
            lf = M.frames[land_i]
            llx, lay = s * lf["blx"], s * lf["bay"]
            minute = round(M.frames[i]["dt"] / 240, 1)
            diff = sum(1 if g["team"] == "ノジマ" else -1
                       for g in SUBS["matches"][m["date"]]["goals"] if g["minute"] <= minute)

            def first_ev(types, sec=30):
                for x in M.events_in(i, M.frame_after(i, sec)):
                    if (x["tick"] > e["tick"] and x["eventType"] in types
                            and M.frames[x["_i"]]["per"] == per):
                        return x
                return None

            nxt = first_ev(FM.BALL_TYPES)
            dom = first_ev(tuple(t for t in FM.BALL_TYPES if t != FM.CLEAR_TYPE))
            if nxt is None:
                cat = "30秒内イベントなし"
            else:
                who = "自軍" if nxt["team"] == team else "相手"
                cat = f"再開経由・{who}" if nxt["flags"] & RESTART else f"{who}回収"
            # 着地から10秒
            w_end = M.frame_after(land_i, 10)
            truncated = (M.clock[w_end] - M.clock[land_i]) < 40
            win_ev = [x for x in M.events_in(land_i, w_end) if x["tick"] > e["tick"]]
            ball_ay = [s * M.frames[k]["bay"] for k in range(land_i, w_end + 1)]
            poss10 = M.frames[w_end]["poss"]
            def ev_fields(p, x):
                if x is None:
                    return {f"{p}_{k}": None for k in
                            ("side", "type", "type_name", "flags", "sec", "player_id",
                             "player", "group", "lx", "ay", "third", "lane")}
                xlx, xay = M.conv(per, x["lat"], x["lon"]); xlx, xay = s * xlx, s * xay
                return {f"{p}_side": "自軍" if x["team"] == team else "相手",
                        f"{p}_type": x["eventType"],
                        f"{p}_type_name": EVNAME.get(x["eventType"], str(x["eventType"])),
                        f"{p}_flags": x["flags"],
                        f"{p}_sec": round((M.clock[x["_i"]] - M.clock[i]) / 4, 2),
                        f"{p}_player_id": x["playerId"],
                        f"{p}_player": PS.pname(x["playerId"]),
                        f"{p}_group": M.group.get(x["playerId"], "不明"),
                        f"{p}_lx": round(xlx, 2), f"{p}_ay": round(xay, 2),
                        f"{p}_third": FM.third_of(xay, M.halfL), f"{p}_lane": S.lane5(xlx)}
            r = dict(
                date=m["date"], opponent=m["opponent"],
                side="ノジマ" if team == M.noj else "相手",
                minute=minute, tick=e["tick"], flags=e["flags"],
                kicker_id=e["playerId"], kicker=PS.pname(e["playerId"]),
                kicker_slot=e["playerSlot"], kicker_gk=e["playerSlot"] == 0,
                kicker_group=M.group.get(e["playerId"], "不明"),
                lx0=round(lx0, 2), ay0=round(ay0, 2), lane0=S.lane5(lx0),
                main=reason is None, exclusion=reason, q058_loss_ending=in_q058,
                beleza=m["date"] in FM.BELEZA_DATES,
                score_nojima="リード" if diff > 0 else "ビハインド" if diff < 0 else "同点",
                flight_sec=round((M.clock[land_i] - M.clock[i]) / 4, 2),
                landing_source=land_src, end_closest_m=end_d,
                land_lx=round(llx, 2), land_ay=round(lay, 2),
                land_third=FM.third_of(lay, M.halfL), land_lane=S.lane5(llx),
                land_in_pitch=abs(llx) <= HALF_W and abs(lay) <= M.halfL,
                forward_m=round(lay - ay0, 2),
                clearance_m=round(math.hypot(llx - lx0, lay - ay0), 2),
                recovery=cat,
                shots10_own=sum(x["eventType"] in FM.SHOT_TYPES and x["team"] == team
                                for x in win_ev),
                shots10_opp=sum(x["eventType"] in FM.SHOT_TYPES and x["team"] == other
                                for x in win_ev),
                reclear10=sum(x["eventType"] == FM.CLEAR_TYPE for x in win_ev),
                reached_final10=max(ball_ay) > M.halfL / 3,
                back_own_third10=min(ball_ay) < -M.halfL / 3,
                ball_ay_10s=round(ball_ay[-1], 2),
                poss_display_10s=("自軍" if poss10 == team else
                                  "相手" if poss10 == other else "なし"),
                window_truncated=truncated)
            r.update(ev_fields("next", nxt)); r.update(ev_fields("dom", dom))
            rows.append(r)
        print(m["date"], "累計", len(rows), "Q-058パス累計", q058_passes, flush=True)
    assert q058_passes == 99, ("Q-058クリア等で終わったパス99本と不一致", q058_passes)
    return rows, dict(diag), q058_passes


def pct(k, n): return round(100 * k / n, 1) if n else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def table(rows):
    out = {}
    for s in SIDES:
        rr = [r for r in rows if r["side"] == s]; n = len(rr)
        inp = [r for r in rr if r["land_in_pitch"]]
        out[s] = dict(
            n=n,
            recovery={c: {"n": (k := sum(r["recovery"] == c for r in rr)), "pct": pct(k, n)}
                      for c in CATS},
            own_recovery_pct=pct(sum(r["recovery"] == "自軍回収" for r in rr), n),
            opp_recovery_pct=pct(sum(r["recovery"] == "相手回収" for r in rr), n),
            in_pitch={"n": len(inp),
                      "own": sum(r["recovery"] == "自軍回収" for r in inp),
                      "opp": sum(r["recovery"] == "相手回収" for r in inp),
                      "own_pct": pct(sum(r["recovery"] == "自軍回収" for r in inp), len(inp)),
                      "opp_pct": pct(sum(r["recovery"] == "相手回収" for r in inp), len(inp))},
            dom_side=dict(collections.Counter(r["dom_side"] or "なし" for r in rr)),
            land_third={t: {"n": (k := sum(r["land_third"] == t for r in rr)), "pct": pct(k, n),
                            "own": sum(r["land_third"] == t and r["recovery"] == "自軍回収" for r in rr),
                            "opp": sum(r["land_third"] == t and r["recovery"] == "相手回収" for r in rr)}
                        for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
            land_lane=dict(collections.Counter(r["land_lane"] for r in rr)),
            medians={k: med([r[k] for r in rr]) for k in
                     ("ay0", "land_ay", "forward_m", "clearance_m", "flight_sec",
                      "next_sec", "end_closest_m", "ball_ay_10s")},
            next_type=dict(collections.Counter(r["next_type_name"] or "なし" for r in rr)),
            recoverer_group_opp=dict(collections.Counter(
                r["next_group"] for r in rr if r["recovery"] == "相手回収")),
            recoverer_group_own=dict(collections.Counter(
                r["next_group"] for r in rr if r["recovery"] == "自軍回収")),
            after10=dict(
                shots_own=sum(r["shots10_own"] for r in rr),
                shots_opp=sum(r["shots10_opp"] for r in rr),
                with_opp_shot=sum(r["shots10_opp"] > 0 for r in rr),
                with_own_shot=sum(r["shots10_own"] > 0 for r in rr),
                reached_final=sum(r["reached_final10"] for r in rr),
                back_own_third=sum(r["back_own_third10"] for r in rr),
                reclear=sum(r["reclear10"] > 0 for r in rr),
                poss_display=dict(collections.Counter(r["poss_display_10s"] for r in rr)),
                truncated=sum(r["window_truncated"] for r in rr)),
            after10_by_land_third={t: dict(
                n=len(g := [r for r in rr if r["land_third"] == t]),
                back_own_third=sum(r["back_own_third10"] for r in g),
                reached_final=sum(r["reached_final10"] for r in g),
                shots_opp=sum(r["shots10_opp"] for r in g),
                shots_own=sum(r["shots10_own"] for r in g),
                poss_opp_10s=sum(r["poss_display_10s"] == "相手" for r in g))
                for t in ("自陣サード", "ミドルサード", "ファイナルサード")})
    return out


def figure(rows, tabs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(f).exists():
            font_manager.fontManager.addfont(f)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.2),
                            gridspec_kw={"width_ratios": [1.5, 1, 1]})
    # A 落下点 (蹴った側基準、攻撃→、左が上。相手のクリア=ノジマが拾うか)
    ax = axs[0]
    for s, mk in (("ノジマ", "o"), ("相手", "s")):
        for cat, c in (("自軍回収", "#2e7d32"), ("相手回収", "#c62828")):
            rr = [r for r in rows if r["side"] == s and r["recovery"] == cat]
            ax.scatter([r["land_ay"] for r in rr], [r["land_lx"] for r in rr],
                       s=22, marker=mk, c=c, alpha=.65, edgecolors="none",
                       label=f"{s}が蹴って{'蹴った側が回収' if cat=='自軍回収' else '反対側が回収'} {len(rr)}本")
        rr = [r for r in rows if r["side"] == s and r["recovery"] not in ("自軍回収", "相手回収")]
        ax.scatter([r["land_ay"] for r in rr], [r["land_lx"] for r in rr], s=22,
                   marker=mk, c="#9e9e9e", alpha=.6, edgecolors="none",
                   label=f"{s}・再開等 {len(rr)}本")
    for x in (-50.325, -50.325/3, 0, 50.325/3, 50.325):
        ax.axvline(x, color="#bdbdbd", lw=.8)
    for y in (-HALF_W, HALF_W):
        ax.axhline(y, color="#bdbdbd", lw=.8)
    ax.set_xlim(-58, 58); ax.set_ylim(-42, 42)
    ax.set_xlabel("落下点の縦位置 ay (m、蹴った側基準・攻撃→)")
    ax.set_ylabel("横位置 lx (m、左が上)")
    ax.set_title("A クリア等の落下点と回収 (実ボール・着地フレーム)", fontsize=11)
    ax.legend(fontsize=7.5, loc="lower left")
    # B 回収内訳
    ax = axs[1]; left = [0, 0]
    colors = {"自軍回収": "#2e7d32", "相手回収": "#c62828", "再開経由・自軍": "#a5d6a7",
              "再開経由・相手": "#ef9a9a", "30秒内イベントなし": "#9e9e9e"}
    for c in CATS:
        vals = [tabs["主母数"][s]["recovery"][c]["pct"] or 0 for s in SIDES]
        ax.barh([f"{s}\n{tabs['主母数'][s]['n']}本" for s in SIDES], vals, left=left,
                color=colors[c], label=c.replace("自軍","蹴った側").replace("相手","反対側"))
        for j, (v, l) in enumerate(zip(vals, left)):
            if v >= 6:
                ax.text(l + v/2, j, f"{v:.0f}%", ha="center", va="center", fontsize=9,
                        color="white")
        left = [l + v for l, v in zip(left, vals)]
    ax.set_xlim(0, 100)
    ax.set_title("B 次のボールイベントで見た回収", fontsize=11)
    ax.legend(fontsize=8, loc="lower center", bbox_to_anchor=(.5, -.32), ncol=2)
    # C 落下サード別 相手回収率
    ax = axs[2]; thirds = ["自陣サード", "ミドルサード", "ファイナルサード"]
    for j, s in enumerate(SIDES):
        vals, ns = [], []
        for t in thirds:
            d = tabs["主母数"][s]["land_third"][t]; ns.append(d["n"])
            vals.append(100 * d["opp"] / d["n"] if d["n"] else 0)
        x = [k + (j - .5) * .36 for k in range(3)]
        ax.bar(x, vals, width=.36, label=s,
               color="#1565c0" if s == "ノジマ" else "#ef6c00")
        for xi, v, n in zip(x, vals, ns):
            ax.text(xi, v + 1.5, f"{n}本", ha="center", fontsize=8)
    ax.set_xticks(range(3)); ax.set_xticklabels([t.replace("サード", "") for t in thirds])
    ax.set_ylim(0, 100); ax.set_ylabel("反対側の回収 %")
    ax.set_title("C 落下サード別の反対側回収率", fontsize=11); ax.legend(fontsize=9)
    fig.suptitle("Q-064 クリア等(種別24・自陣サード発オープンプレー)の落下点と回収 — 9試合",
                 fontsize=13)
    fig.text(.01, .01, "落下点=着地フレームの実ボール (第9節2/17、軌跡終点の座標は不使用)。"
             "回収=蹴った後の最初のボールイベント (第9節3)。種別24にはGKの長い配球等が混ざりうる。",
             fontsize=8.5, color="#455a64")
    fig.tight_layout(rect=(0, .05, 1, .94))
    fig.savefig(BASE / f"{STEM}.png", dpi=160)


def main():
    rows, diag, qn = extract()
    main_rows = [r for r in rows if r["main"]]
    dates = sorted({r["date"] for r in main_rows})
    tabs = {
        "主母数": table(main_rows),
        "フィールド選手のみ": table([r for r in main_rows if not r["kicker_gk"]]),
        "GKのみ": table([r for r in main_rows if r["kicker_gk"]]),
        "ベレーザ除外": table([r for r in main_rows if not r["beleza"]]),
        "75分より前": table([r for r in main_rows if r["minute"] < 75]),
        "75分以降": table([r for r in main_rows if r["minute"] >= 75]),
        "Q-058喪失窓の最後だった分": table([r for r in rows if r["q058_loss_ending"]]),
        "着地3m以内感度": table([r for r in main_rows if r["end_closest_m"] <= 3]),
    }
    tabs["スコア"] = {x: table([r for r in main_rows if r["score_nojima"] == x])
                      for x in ("リード", "同点", "ビハインド")}
    tabs["試合別"] = {d: table([r for r in main_rows if r["date"] == d]) for d in dates}
    lomo = {}
    for d in dates:
        t = table([r for r in main_rows if r["date"] != d])
        lomo[d] = {s: {"n": t[s]["n"], "own_pct": t[s]["own_recovery_pct"],
                       "opp_pct": t[s]["opp_recovery_pct"]} for s in SIDES}
    # ノジマが相手クリアを拾った選手 / ノジマのクリアを相手に拾われた後の形
    def top(rr, k="next_player"):
        return collections.Counter(r[k] for r in rr if r[k]).most_common(12)
    people = {
        "相手クリアをノジマが回収した選手": top(
            [r for r in main_rows if r["side"] == "相手" and r["recovery"] == "相手回収"]),
        "ノジマクリアをノジマが回収した選手": top(
            [r for r in main_rows if r["side"] == "ノジマ" and r["recovery"] == "自軍回収"]),
        "蹴った選手_ノジマ": top([r for r in main_rows if r["side"] == "ノジマ"], "kicker"),
    }
    out = dict(title="Q-064 クリア等の落下点と回収率",
               definitions="スクリプト冒頭docstringが正",
               checks=dict(diag=diag, q058_clearance_ending_passes=qn,
                           q058_unique_events=sum(r["q058_loss_ending"] for r in rows),
                           main_n=len(main_rows),
                           main_by_side=dict(collections.Counter(r["side"] for r in main_rows))),
               tables=tabs, leave_one_match_out=lomo, people=people, rows=rows)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    figure(main_rows, tabs)
    print(json.dumps({"checks": out["checks"], "主母数": tabs["主母数"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if "--derived" in sys.argv:
        d = json.loads((BASE / f"{STEM}.json").read_text(encoding="utf-8"))
        rows = d["rows"]; main_rows = [r for r in rows if r["main"]]
        dates = sorted({r["date"] for r in main_rows})
        tabs = {"主母数": table(main_rows),
                "フィールド選手のみ": table([r for r in main_rows if not r["kicker_gk"]]),
                "GKのみ": table([r for r in main_rows if r["kicker_gk"]]),
                "ベレーザ除外": table([r for r in main_rows if not r["beleza"]]),
                "75分より前": table([r for r in main_rows if r["minute"] < 75]),
                "75分以降": table([r for r in main_rows if r["minute"] >= 75]),
                "Q-058喪失窓の最後だった分": table([r for r in rows if r["q058_loss_ending"]]),
                "着地3m以内感度": table([r for r in main_rows if r["end_closest_m"] <= 3])}
        tabs["スコア"] = {x: table([r for r in main_rows if r["score_nojima"] == x])
                          for x in ("リード", "同点", "ビハインド")}
        tabs["試合別"] = {x: table([r for r in main_rows if r["date"] == x]) for x in dates}
        d["tables"] = tabs
        (BASE / f"{STEM}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        figure(main_rows, tabs)
    elif "--figure-only" in sys.argv:
        d = json.loads((BASE / f"{STEM}.json").read_text(encoding="utf-8"))
        figure([r for r in d["rows"] if r["main"]], d["tables"])
    else:
        main()
