#!/usr/bin/env python3
"""Q-058 後方喪失の終わり方内訳 (2026-12-11夜)。

問い: Q-027 の自陣サード起点・完了パスの10秒以内喪失の非対称
(ノジマ229/1,171本19.6% 対 相手509/1,699本30.0%) は、どんな終わり方で
できているか。Q-051 の目視4場面では喪失3場面の終わり方が全部違い
(クリア回収 / ミドルサードでの競り合い / ワイドの未完了パス)、
「窓の最後のボールイベントで分ける別集計が要る」と残されていた。

母数と判定は既存の再利用のみ (判定は動かさない):
- press-scenes-2026-12-11.py (Q-051) の再抽出と同一の門。オープンプレー
  完了パス (種別7、スローイン/FK/コーナーのフラグとセットプレー区間を除外)、
  起点=蹴った位置の自陣サード、受け手=完了+1フレームの実位置、
  10秒以内喪失=受領から10秒以内に保持表示が相手へ交代、時刻は蹴った瞬間の分。
  Q-047 JSON明細の自陣サード行と日付・分・出し手・起点座標・判定・スコア状態が
  一致することを assert する。
- セットプレーの扱い: 起点パスは上記のとおりオープンプレー限定。窓の中の
  終わり方イベントはフラグで除外しない (窓内で再開フラグつきイベントが
  出ればそれ自体が終わり方の材料なので、flags を明細に残して数える)。

新規の定義は終わり方分類のみ。結果を見る前にここで固定した:
- 終わり方 = 受領フレームから保持表示交代フレームまでの間に、失った側の
  ボールイベント (FM.BALL_TYPES) があればその最後の1件の種別で分ける。
    クリア等 (24) / 未完了パス (8・10・11) / クロス (12・13・15・16) /
    シュート (1〜5) / 完了パス後の記録なし喪失 (7。つないだ後に
    ボールイベントの記録なしに表示が交代)
  失った側のボールイベントが1件も無ければ「イベント記録なし」。
  ドリブル喪失・タックル・競り合い・タッチのずれ・ファウル・外に出た球は
  イベント記録では互いに判別できないので、記録なし系2分類は判別不能のまま
  残し、「奪取」とは呼ばない。種別24は「クリア等」で、クリア以外の
  大きな蹴り出しが混ざりうる (FORMAT第9節)。
- 副次的な記述 (分類には使わない): 喪失フレームのボール位置のサード
  (失った側基準)、窓内の完了パス本数、喪失までの秒数、窓内の相手側
  ボールイベント数、喪失後30秒以内・同じピリオドの最初のボールイベントの
  チームと flags (スローイン8/FK16・32/コーナー64 が付けば外・ファウル
  経由の示唆だが、表示交代の時刻自体に0.2〜0.25秒の遅れがありうるので
  示唆止まり)。
- 単位は2つ併記する。①パス単位 (Q-027の分母そのまま。10秒窓は同じ保持の
  パス同士で重なるため、1回の喪失が複数本に数えられる。非対称の差
  10.4ポイントを終わり方別に分解できるのはこの単位) ②喪失局面単位
  (日付×側×保持表示交代フレームで一意化。代表行は受領が最も早い行とし、
  同じ局面の行同士で分類が食い違う局面数を併記する)。
- 層: 全体 / 75分より前・75〜84分・84分以降 (Q-047と同じ帯。84分は事後の境) /
  ベレーザ除外 / スコア状態 (ノジマ基準) / 試合別。同じ9試合の発見標本の
  切り直しなので判定はせず、内訳の記述と母数まで。信頼区間は出さず、
  試合を1つ抜いた幅を主な差に併記する。決定C維持 (記録と検証のみ)。

出力: loss-endings-2026-12-11.json (明細込み) / .png (図1枚)。
.md は結果の読みを含むため手書き。再実行: python3 loss-endings-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("PS", BASE / "press-scenes-2026-12-11.py")
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
S, B, FM, PRESS, SUBS = PS.S, PS.B, PS.FM, PS.PRESS, PS.SUBS
STEM = "loss-endings-2026-12-11"

CATS = ["クリア等", "未完了パス", "クロス", "シュート",
        "完了パス後の記録なし喪失", "イベント記録なし"]
SIDES = ["ノジマ", "相手"]
EPOCHS = [("全体", 0, 999), ("75分より前", 0, 75), ("75〜84分", 75, 84),
          ("84分以降", 84, 999), ("75分以降", 75, 999)]


def category(ev):
    if ev is None:
        return "イベント記録なし"
    t = ev["eventType"]
    if t == FM.CLEAR_TYPE:
        return "クリア等"
    if t in (8, 10, 11):
        return "未完了パス"
    if t in FM.CROSS_TYPES:
        return "クロス"
    if t in FM.SHOT_TYPES:
        return "シュート"
    if t == 7:
        return "完了パス後の記録なし喪失"
    return f"その他(種別{t})"


def extract_rows():
    """Q-051 extract_rows と同一の門で、喪失行に終わり方を足す。"""
    rows = []
    for m in B.collect_matches():
        M = S.Match(m, {})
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
            if M.frames[j]["per"] != per:
                continue
            f = M.frames[j]; rp = f["pos"].get(e["receiverId"])
            if rp is None:
                continue
            lx1, ay1 = s * rp["lx"], s * rp["ay"]
            nearest = min(math.hypot(p["lx"] - rp["lx"], p["ay"] - rp["ay"])
                          for p in f["pos"].values() if p["team"] == other)
            end = M.frame_after(j, 10); loss = None
            for k in range(j, end + 1):
                if M.frames[k]["poss"] == other:
                    loss = k; break
            minute = round(M.frames[i]["dt"] / 240, 1)
            diff = sum(1 if g["team"] == "ノジマ" else -1
                       for g in SUBS["matches"][m["date"]]["goals"] if g["minute"] <= minute)
            r = dict(
                date=m["date"], opponent=m["opponent"],
                side="ノジマ" if team == M.noj else "相手",
                minute=minute, passer_id=e["playerId"], receiver_id=e["receiverId"],
                lx0=round(lx0, 2), ay0=round(ay0, 2), lane0=S.lane5(lx0),
                lx1=round(lx1, 2), ay1=round(ay1, 2), third1=FM.third_of(ay1, M.halfL),
                lane1=S.lane5(lx1), pass_m=round(math.hypot(lx1 - lx0, ay1 - ay0), 2),
                nearest_def_m=round(nearest, 2), loss_10s=loss is not None,
                beleza=m["date"] in FM.BELEZA_DATES,
                score_diff_nojima=diff,
                score_nojima="リード" if diff > 0 else "ビハインド" if diff < 0 else "同点",
                _j=j, _loss_i=loss)
            if loss is not None:
                win = [x for x in M.events_in(j, loss) if x["eventType"] in FM.BALL_TYPES]
                own = [x for x in win if x["team"] == team]
                last = own[-1] if own else None
                lf = M.frames[loss]
                nxt = None
                for x in M.events_in(loss, M.frame_after(loss, 30)):
                    if x["eventType"] in FM.BALL_TYPES and x["_i"] > loss \
                            and M.frames[x["_i"]]["per"] == per:
                        nxt = x; break
                r.update(
                    ending=category(last),
                    last_event_type=last["eventType"] if last else None,
                    last_event_flags=last["flags"] if last else None,
                    last_event_player_id=last["playerId"] if last else None,
                    last_event_sec=round((M.clock[last["_i"]] - M.clock[j]) / 4, 2)
                    if last else None,
                    loss_sec=round((M.clock[loss] - M.clock[j]) / 4, 2),
                    n_completed_in_window=sum(x["eventType"] == 7 for x in own),
                    n_own_events_in_window=len(own),
                    n_opp_events_in_window=len(win) - len(own),
                    loss_ball_ay=round(s * lf["bay"], 2),
                    loss_ball_lx=round(s * lf["blx"], 2),
                    loss_third=FM.third_of(s * lf["bay"], M.halfL),
                    loss_lane=S.lane5(s * lf["blx"]),
                    next_event_side=("ノジマ" if nxt["team"] == M.noj else "相手")
                    if nxt else None,
                    next_event_type=nxt["eventType"] if nxt else None,
                    next_event_flags=nxt["flags"] if nxt else None,
                    next_event_sec=round((M.clock[nxt["_i"]] - M.clock[loss]) / 4, 2)
                    if nxt else None)
            rows.append(r)
        print(m["date"], "累計", len(rows), flush=True)
    jr = [r for r in PRESS["rows"] if r["third0"] == "自陣サード"]
    key = lambda r: (r["date"], r["side"], r["minute"], r["passer_id"], r["lx0"],
                     r["ay0"], r["loss_10s"], r["score_nojima"])
    a, b = collections.Counter(map(key, rows)), collections.Counter(map(key, jr))
    assert a == b, ("Q-047明細と不一致", list((a - b).items())[:3],
                    list((b - a).items())[:3])
    return rows


def breakdown(rows):
    """側ごとの分母・喪失・終わり方内訳 (喪失内シェアと分母あたり率)。"""
    out = {}
    for s in SIDES:
        rr = [r for r in rows if r["side"] == s]
        ll = [r for r in rr if r["loss_10s"]]
        cats = {}
        for c in CATS + sorted({r["ending"] for r in ll} - set(CATS)):
            n = sum(r["ending"] == c for r in ll)
            cats[c] = {"n": n,
                       "share_of_loss_pct": round(100 * n / len(ll), 1) if ll else None,
                       "per_denominator_pct": round(100 * n / len(rr), 2) if rr else None}
        out[s] = {"denominator": len(rr), "loss": len(ll),
                  "loss_pct": round(100 * len(ll) / len(rr), 1) if rr else None,
                  "endings": cats}
    out["差_相手マイナスノジマ_ポイント"] = {
        "喪失率": round(out["相手"]["loss_pct"] - out["ノジマ"]["loss_pct"], 1)
        if all(out[s]["denominator"] for s in SIDES) else None,
        "終わり方別_分母あたり": {
            c: round(out["相手"]["endings"].get(c, {}).get("per_denominator_pct", 0)
                     - out["ノジマ"]["endings"].get(c, {}).get("per_denominator_pct", 0), 2)
            for c in CATS}}
    return out


def episodes(rows):
    """喪失局面単位: 日付×側×交代フレームで一意化、代表=受領が最も早い行。"""
    groups = collections.defaultdict(list)
    for r in rows:
        if r["loss_10s"]:
            groups[(r["date"], r["side"], r["_loss_i"])].append(r)
    eps, disagree = [], 0
    for k, g in sorted(groups.items()):
        g.sort(key=lambda r: r["_j"])
        rep = dict(g[0]); rep["n_passes_counted"] = len(g)
        rep["endings_in_episode"] = sorted({r["ending"] for r in g})
        disagree += len(rep["endings_in_episode"]) > 1
        eps.append(rep)
    return eps, disagree


def ep_breakdown(eps):
    out = {}
    for s in SIDES:
        ll = [r for r in eps if r["side"] == s]
        out[s] = {"episodes": len(ll),
                  "passes_counted_median": st.median([r["n_passes_counted"] for r in ll])
                  if ll else None,
                  "passes_counted_max": max([r["n_passes_counted"] for r in ll], default=None),
                  "endings": {c: {"n": (n := sum(r["ending"] == c for r in ll)),
                                  "pct": round(100 * n / len(ll), 1) if ll else None}
                              for c in CATS}}
    return out


def main():
    rows = extract_rows()
    eps, disagree = episodes(rows)
    loss = [r for r in rows if r["loss_10s"]]
    dates = sorted({r["date"] for r in rows})

    tables = {name: breakdown([r for r in rows if a <= r["minute"] < b])
              for name, a, b in EPOCHS}
    tables["ベレーザ除外"] = breakdown([r for r in rows if not r["beleza"]])
    tables["ベレーザ除外_75分より前"] = breakdown(
        [r for r in rows if not r["beleza"] and r["minute"] < 75])
    score = {x: breakdown([r for r in rows if r["score_nojima"] == x])
             for x in ("リード", "同点", "ビハインド")}
    per_match = {d: {"opponent": next(r["opponent"] for r in rows if r["date"] == d)}
                 | breakdown([r for r in rows if r["date"] == d]) for d in dates}
    lomo = {}
    for c in CATS + ["喪失率"]:
        vals = {}
        for d in dates:
            bd = breakdown([r for r in rows if r["date"] != d])
            vals[d] = (bd["差_相手マイナスノジマ_ポイント"]["喪失率"] if c == "喪失率"
                       else bd["差_相手マイナスノジマ_ポイント"]["終わり方別_分母あたり"][c])
        lomo[c] = {"range": [min(vals.values()), max(vals.values())], "by_dropped": vals}

    def describe(rr):
        out = {}
        for s in SIDES:
            for c in CATS:
                g = [r for r in rr if r["side"] == s and r.get("ending") == c]
                if not g:
                    continue
                out[f"{s}/{c}"] = {
                    "n": len(g),
                    "喪失まで秒中央値": round(st.median(r["loss_sec"] for r in g), 2),
                    "喪失位置サード": dict(collections.Counter(r["loss_third"] for r in g)),
                    "窓内完了パス中央値": st.median(r["n_completed_in_window"] for r in g),
                    "起点縦位置中央値m": round(st.median(r["ay0"] for r in g), 1),
                    "受け手最寄り相手中央値m": round(st.median(r["nearest_def_m"] for r in g), 1)}
        return out

    flags_check = {
        "窓の最後のイベントのflags": dict(collections.Counter(
            str(r["last_event_flags"]) for r in loss if r["last_event_flags"] is not None)),
        "窓内に相手側ボールイベントあり": f"{sum(r['n_opp_events_in_window'] > 0 for r in loss)}/{len(loss)}本",
        "喪失後の次イベントflags": {s: dict(collections.Counter(
            str(r["next_event_flags"]) for r in loss if r["side"] == s))
            for s in SIDES},
        "次イベントが再開フラグつき(8/16/32/64)": {
            s: f"{sum(bool((r['next_event_flags'] or 0) & (8|16|32|64)) for r in loss if r['side'] == s)}"
               f"/{sum(r['side'] == s for r in loss)}本" for s in SIDES},
        "次イベントなし(30秒以内)": {
            s: sum(r["next_event_type"] is None for r in loss if r["side"] == s)
            for s in SIDES},
    }
    ep_tables = {name: ep_breakdown([r for r in eps if a <= r["minute"] < b])
                 for name, a, b in EPOCHS}
    ep_tables["ベレーザ除外"] = ep_breakdown([r for r in eps if not r["beleza"]])

    strip = lambda rr: [{k: v for k, v in r.items() if not k.startswith("_")} for r in rr]
    out = {
        "title": "Q-058 後方喪失の終わり方内訳: 窓の最後のボールイベントで分ける",
        "definitions": "スクリプト冒頭のdocstringが正 (母数・判定はQ-027/Q-047/Q-051の"
                       "再利用でassert照合済み、新規は終わり方分類のみ事前固定。"
                       "記録なし系はドリブル喪失・タックル・競り合い・ファウル・外を"
                       "判別できないため「奪取」と呼ばない。パス単位と喪失局面単位を併記)",
        "checks": {
            "Q-047明細一致": True, "行数": len(rows),
            "期待": "ノジマ229/1,171本19.6% 対 相手509/1,699本30.0%",
            "分類の合計が喪失本数と一致": all(
                sum(tables["全体"][s]["endings"][c]["n"] for c in tables["全体"][s]["endings"])
                == tables["全体"][s]["loss"] for s in SIDES),
            "喪失局面数": len(eps), "局面内で分類が食い違う局面": disagree,
            "その他分類": sorted({r["ending"] for r in loss} - set(CATS))},
        "pass_level": tables, "score_sensitivity": score,
        "per_match": per_match, "leave_one_match_out_diff": lomo,
        "episode_level": ep_tables,
        "ending_description_pass_level": describe(loss),
        "ending_description_episode_level": describe(eps),
        "flags_check": flags_check,
        "rows": strip(rows), "episodes": strip(eps)}
    out = derived(out)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    make_figure(tables, ep_tables)
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "episodes")},
                     ensure_ascii=False, indent=1))


def make_figure(tables, ep_tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    colors = {"クリア等": "#b03a2e", "未完了パス": "#e67e22", "クロス": "#f2c14e",
               "シュート": "#8e44ad", "完了パス後の記録なし喪失": "#2e6da4",
               "イベント記録なし": "#7f8c8d"}
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 5.0))
    # 左: 分母あたり率の積み上げ (非対称の分解)
    groups = [("全体", "ノジマ"), ("全体", "相手"), ("75分より前", "ノジマ"),
              ("75分より前", "相手"), ("75分以降", "ノジマ"), ("75分以降", "相手")]
    ax = axes[0]
    for x, (ep, s) in enumerate(groups):
        t, bottom = tables[ep][s], 0
        for c in CATS:
            v = t["endings"].get(c, {}).get("per_denominator_pct") or 0
            ax.bar(x, v, bottom=bottom, color=colors[c],
                   label=c if x == 0 else None, width=0.72)
            if v >= 1.6:
                ax.text(x, bottom + v / 2, f"{v:.1f}", ha="center", va="center",
                        fontsize=8, color="white", fontweight="bold")
            bottom += v
        ax.text(x, bottom + 0.7, f"{t['loss_pct']:.1f}%\n{t['loss']}/{t['denominator']}",
                ha="center", fontsize=8.5, fontweight="bold")
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([f"{e.replace('75分より前','75分前')}\n{s}" for e, s in groups], fontsize=9)
    ax.set_ylabel("自陣起点完了パス分母あたり (%)")
    ax.set_title("10秒以内喪失率を終わり方で分解 (パス単位)", fontsize=11)
    ax.set_ylim(0, max(tables[e][s]["loss_pct"] for e, s in groups) * 1.22)
    ax.grid(axis="y", alpha=0.25)
    handles, labels_ = ax.get_legend_handles_labels()
    # 中: 喪失局面単位のシェア
    ax = axes[1]
    egroups = [("全体", "ノジマ"), ("全体", "相手"), ("75分より前", "ノジマ"),
               ("75分より前", "相手"), ("75分以降", "ノジマ"), ("75分以降", "相手")]
    for x, (ep, s) in enumerate(egroups):
        t, bottom = ep_tables[ep][s], 0
        for c in CATS:
            v = t["endings"][c]["pct"] or 0
            ax.bar(x, v, bottom=bottom, color=colors[c], width=0.72)
            if v >= 6:
                ax.text(x, bottom + v / 2, f"{t['endings'][c]['n']}", ha="center",
                        va="center", fontsize=8, color="white", fontweight="bold")
            bottom += v
        ax.text(x, 102, f"{t['episodes']}局面", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_xticks(range(len(egroups)))
    ax.set_xticklabels([f"{e.replace('75分より前','75分前')}\n{s}" for e, s in egroups], fontsize=9)
    ax.set_ylabel("喪失局面の内訳 (%)"); ax.set_ylim(0, 112)
    ax.set_title("重なりを除いた喪失局面単位 (数字は局面数)", fontsize=11)
    ax.grid(axis="y", alpha=0.25)
    # 右: 差の寄与
    ax = axes[2]
    for k, (ep, col) in enumerate((("全体", "#0b2535"), ("75分より前", "#0b6e4f"),
                                   ("75分以降", "#b03a2e"))):
        d = tables[ep]["差_相手マイナスノジマ_ポイント"]["終わり方別_分母あたり"]
        ys = [i + (k - 1) * 0.26 for i in range(len(CATS))]
        ax.barh(ys, [d[c] for c in CATS], height=0.24, color=col, label=ep)
        for y, c in zip(ys, CATS):
            ax.text(d[c] + (0.12 if d[c] >= 0 else -0.12), y, f"{d[c]:+.1f}",
                    va="center", ha="left" if d[c] >= 0 else "right", fontsize=8)
    ax.axvline(0, color="#333", lw=1)
    ax.set_yticks(range(len(CATS))); ax.set_yticklabels(CATS, fontsize=9)
    ax.invert_yaxis(); ax.set_xlabel("相手−ノジマ (ポイント、分母あたり)")
    ax.set_title("非対称への寄与 (正=相手の方が多い終わり方)", fontsize=11)
    ax.grid(axis="x", alpha=0.25); ax.legend(fontsize=9)
    fig.legend(handles, labels_, fontsize=9, ncol=6, loc="lower center", bbox_to_anchor=(0.5, -0.035))
    fig.suptitle("後方喪失の終わり方: 窓の最後のボールイベント (9試合・オープンプレー起点・"
                 "発見標本の切り直し、判定なし。記録なし系は奪取と判別不能)", fontsize=12)
    fig.tight_layout()
    fig.savefig(BASE / f"{STEM}.png", dpi=170, bbox_inches="tight")


def derived(out):
    """明細から作る副次表 (分類には使わない記述)。"""
    loss = [r for r in out["rows"] if r["loss_10s"]]
    tab = {}
    for s in SIDES:
        for c in CATS:
            g = [r for r in loss if r["side"] == s and r["ending"] == c]
            if not g:
                continue
            tab[f"{s}/{c}"] = {
                "n": len(g),
                "次イベントが再開フラグつき": sum(
                    bool((r["next_event_flags"] or 0) & (8 | 16 | 32 | 64)) for r in g),
                "窓内に相手側イベントあり": sum(r["n_opp_events_in_window"] > 0 for r in g),
                "喪失位置サード": dict(collections.Counter(r["loss_third"] for r in g)),
                "最後のイベント種別": dict(collections.Counter(
                    str(r["last_event_type"]) for r in g))}
    out["ending_secondary_pass_level"] = tab
    out["window_opp_events_distribution"] = dict(collections.Counter(
        str(r["n_opp_events_in_window"]) for r in loss))
    return out


if __name__ == "__main__":
    if "--derived" in sys.argv:  # 抽出済みJSONへ副次表だけ足し直す
        p = BASE / f"{STEM}.json"
        p.write_text(json.dumps(derived(json.loads(p.read_text())),
                                ensure_ascii=False, indent=1))
        d = json.loads(p.read_text()); make_figure(d["pass_level"], d["episode_level"])
        print("derived tables and figure updated")
    else:
        main()
