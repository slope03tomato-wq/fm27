#!/usr/bin/env python3
"""T-12 GK配球: 距離帯ごとに受け手が誰かをまとめる（2026-12-11）。

ユーザー指示「距離ごとに受け手が誰かをまとめてほしい」への集計。
母数・定義は正本 t12-recovery-contrast-2026-12-11（9試合、ノジマ128局面・
相手160局面、保持局面の最初のイベントがGKパス種別7・8・10・11）のまま変えず、
明細JSONと t12-30-40m-audit-2026-12-11.json の母数行を局面単位で照合して使う。
距離帯だけを単独で出さない（FORMAT.md第9節16）ため、前進成分・横成分・
宛先レーン（5レーン）・宛先サードを常に対で出す。

追加でfmlensを読み直して補うのは同定だけである:
- ノジマ選手名: 浦和戦台本JSONのスロット→名前を選手IDへ移し、クロス台帳の
  ID→名前で補う（監査JSONの名前は浦和戦より前の試合で未同定が残っていた）。
- 並び（役割の代理）: その試合で出場中にフィールドプレーヤー10人の中で
  縦位置が平均して何番目に後ろか（1=最後方）と、横位置の中央値。
  平均順位4.5以下=DF列／7.5以下=中盤列／それより前=前線列、
  |横中央値|<=9.16m=中央寄り／それ以外=サイド寄り。公称ポジションではなく
  試合内の平均位置の並びであり、高いWBは中盤列に寄りうる。
- 通らなかった球: 受け手記録が無いため狙った受け手は断定しない。観測できる
  範囲として、軌跡終点のレーン・サード（第9節17: 種別10の終点は未実現の
  行き先または投影が混ざる）、完了時刻の実ボール位置（ボール表示の遅れを
  見て完了フレーム+2）とそのレーン、実ボールに一番近い味方・相手、
  蹴った瞬間に軌跡終点へ一番近い味方、次のボールイベントの実行者を記録する。

出力: t12-receivers-by-distance-2026-12-11.json / -fig1.png / -fig2.png
`--figures-only` で既存JSONから図だけ描き直す。
"""
import bisect, collections, csv, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402
# --- Q-205 乙群読み替え (Q-132/Q-147の前例): 門は既存9試合分の部分集合で旧件数を再現する ---
BASELINE_DATES = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
                  "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"}
SENDAI_DATE = "2029-10-27"
def _base(rows):
    return [r for r in rows if r["date"] in BASELINE_DATES]


BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]
SIDES = ["ノジマ", "相手"]
LANES5 = ["右ワイド", "右ハーフスペース", "中央", "左ハーフスペース", "左ワイド"]
EXPECTED = {  # 正本 t12-recovery-contrast-2026-12-11.md の帯別 (局面, 回収=直接完了)
    "ノジマ": {"30m未満": (55, 55), "30〜40m": (15, 15), "40〜50m": (16, 11), "50m以上": (42, 6)},
    "相手": {"30m未満": (101, 101), "30〜40m": (8, 8), "40〜50m": (14, 8), "50m以上": (37, 9)},
}
OUT_JSON = BASE / "night-q205-t12-receivers-2026-12-14.json"


def lane5(lx):
    ln = FM.lane_of(lx)
    return "中央" if ln == "中央" else ("左" if lx > 0 else "右") + ln


def med(xs, nd=1):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def counter(xs, order=None):
    c = collections.Counter(x for x in xs if x is not None)
    if order:
        return {k: c.get(k, 0) for k in order if c.get(k, 0)}
    return dict(c.most_common())


def role_of(rank, med_lx):
    line = "DF列" if rank <= 4.5 else "中盤列" if rank <= 7.5 else "前線列"
    side = "中央寄り" if abs(med_lx) <= 9.16 else ("左サイド寄り" if med_lx > 0 else "右サイド寄り")
    return line, side


def build_rows():
    sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
    import build_cross_ledger as B
    import importlib.util as ilu
    spec = ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
    LP = ilu.module_from_spec(spec); spec.loader.exec_module(LP)

    contrast = json.loads((BASE / "t12-recovery-contrast-2026-12-11.json").read_text(encoding="utf-8"))
    audit = json.loads((BASE / "night-q205-t12-audit-2026-12-14.json").read_text(encoding="utf-8"))
    old = {(s, r["date"], r["tick"]): r for s, v in contrast["rows"].items() for r in v}
    pop = [r for r in audit["all_rows"] if r["in_population"]]
    assert len(_base(pop)) == 288 and len(pop) == 329 and set(old) == {(r["side"], r["date"], r["tick"]) for r in pop}, (len(pop), len(old))
    mismatch = []
    for r in pop:
        o = old[(r["side"], r["date"], r["tick"])]
        if (abs(o["dist"] - r["dist"]) > 0.011 or o["band"] != r["band"]
                or o["receiver_recorded"] != r["receiver_recorded"]
                or o["end_lane"] != r["end_lane"] or o["type"] != r["type"]):
            mismatch.append((r["side"], r["date"], r["tick"]))
        r["next_ball"] = o["next_ball"]; r["next_ball_sec"] = o["next_ball_sec"]
        r["next_ball_type"] = o["next_ball_type"]; r["end_in_pitch"] = o["end_in_pitch"]
        r["beleza"] = o["beleza"]
    assert not mismatch, mismatch[:5]
    for s in SIDES:
        for b in BANDS:
            xs = [r for r in _base(pop) if r["side"] == s and r["band"] == b]
            got = (len(xs), sum(r["receiver_recorded"] for r in xs))
            assert got == EXPECTED[s][b], (s, b, got, EXPECTED[s][b])
            # 回収=直接完了の一致も帯ごとに再確認
            assert all(r["receiver_recorded"] == (r["next_ball"] == "自チーム") for r in xs)

    # ノジマ選手ID→名前（クロス台帳。浦和戦分は下でスロット経由に上書き）
    id2name = {}
    ledger = list(csv.DictReader((BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
    for r in ledger:
        if r["player"]:
            id2name[int(r["player_id"])] = r["player"]
        if r.get("receiver") and r.get("receiver_id") not in (None, "", "0"):
            id2name[int(r["receiver_id"])] = r["receiver"]
    lineup = json.loads((BASE / "matches/2029-10-24-urawa/fmlens-analysis.json")
                        .read_text(encoding="utf-8"))["lineup"]
    urawa_slot_name = {p["slot"]: p["name"] for p in lineup if p["team"] == "home"}

    by_date = collections.defaultdict(list)
    for r in pop:
        by_date[r["date"]].append(r)
    role_diag = {}
    for m in B.collect_matches():
        frames, events = LP.prepare_frames(m)
        noj = m["nojima"]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        ticks = [f["tick"] for f in frames]
        for e in events:
            e["_i"] = by_tick.get(e["tick"])
        events = [e for e in events if e["_i"] is not None]
        halfL = frames[-1]["halfL"]
        # チーム内スロット→選手ID（イベントの実行者・受け手から）
        slot_pid = {t: {} for t in ("home", "away")}
        for e in events:
            slot_pid[e["team"]][e["playerSlot"]] = e["playerId"]
            if e["receiverSlot"] != FM.EVENT_NO_RECEIVER:
                slot_pid[e["team"]][e["receiverSlot"]] = e["receiverId"]
        if m["date"] == "2029-10-24":
            for slot, name in urawa_slot_name.items():
                if slot in slot_pid[noj]:
                    id2name[slot_pid[noj][slot]] = name
        # 並び: 出場中フレーム（10フレームごと）の縦順位平均と横中央値（自チーム攻撃方向基準）
        prof = {t: {} for t in ("home", "away")}
        for team in ("home", "away"):
            s = 1 if team == noj else -1
            off = 18 if team == "away" else 0
            ranks, lxs, ays = (collections.defaultdict(list) for _ in range(3))
            for f in frames[::10]:
                out = [(slot - off, s * lx, s * ay) for slot, lx, ay in f[team] if slot - off != 0]
                for i, (slot, lx, ay) in enumerate(sorted(out, key=lambda p: p[2]), 1):
                    ranks[slot].append(i); lxs[slot].append(lx); ays[slot].append(ay)
            for slot in ranks:
                rank = round(st.mean(ranks[slot]), 2)
                mlx, may = med(lxs[slot], 1), med(ays[slot], 1)
                line, side = role_of(rank, mlx)
                prof[team][slot] = dict(rank=rank, med_lx=mlx, med_ay=may,
                                        line=line, side=side, role=f"{line}・{side}",
                                        sampled=len(ranks[slot]))
            role_diag[f"{m['date']} {team}"] = {str(k): v for k, v in sorted(prof[team].items())}

        def who(team, slot):
            pid = slot_pid[team].get(slot)
            p = prof[team].get(slot, {})
            return dict(slot=slot, pid=pid,
                        name=id2name.get(pid) if team == noj else None,
                        role=p.get("role"), line=p.get("line"), rank=p.get("rank"),
                        med_lx=p.get("med_lx"), med_ay=p.get("med_ay"))

        def positions(i, team, ref):
            s = 1 if ref == noj else -1
            off = 18 if team == "away" else 0
            return {slot - off: (s * lx, s * ay) for slot, lx, ay in frames[i][team]}

        def nearest(pos, x, y, skip_gk=True):
            cand = [(math.hypot(lx - x, ay - y), slot) for slot, (lx, ay) in pos.items()
                    if not (skip_gk and slot == 0)]
            d, slot = min(cand)
            return slot, round(d, 2)

        for r in by_date[m["date"]]:
            team = r["team"]; dfn = "away" if team == "home" else "home"
            i = by_tick[r["tick"]]; f = frames[i]
            s = 1 if team == noj else -1
            # 境界上の1件で丸めた end_lx と正本のレーンがずれるため、正本のレーンに左右だけ付ける
            r["end_lane5"] = r["end_lane"] if r["end_lane"] == "中央" else ("左" if r["end_lx"] > 0 else "右") + r["end_lane"]
            r["halfL"] = halfL
            if r["receiver_slot"] is not None:
                r["receiver"] = who(team, r["receiver_slot"])
                r["receiver"]["pid"] = r["receiver_pid"]  # 明細のIDを正とする
                if team == noj:
                    r["receiver"]["name"] = id2name.get(r["receiver_pid"]) or r["receiver"]["name"]
            own, opps = positions(i, team, team), positions(i, dfn, team)
            slot, d = nearest(own, r["end_lx"], r["end_ay"])
            r["nearest_own_to_endpoint_at_kick"] = {**who(team, slot), "dist": d}
            slot, d = nearest(opps, r["end_lx"], r["end_ay"])
            r["nearest_opp_to_endpoint_at_kick"] = {**who(dfn, slot), "dist": d}
            # 完了時刻の実ボール（表示遅れ1〜2フレームを見て+2、同じピリオド内）
            j = bisect.bisect_right(ticks, r["completion_tick"]) - 1 if r["completion_tick"] else i
            j = max(i, min(j + 2, len(frames) - 1))
            while j > i and frames[j]["per"] != f["per"]:
                j -= 1
            bx, by = s * frames[j]["blx"], s * frames[j]["bay"]
            r["ball_at_completion"] = [round(bx, 2), round(by, 2)]
            r["ball_lane5_at_completion"] = lane5(bx)
            r["ball_third_at_completion"] = FM.third_of(by, halfL)
            r["ball_to_endpoint"] = round(math.hypot(bx - r["end_lx"], by - r["end_ay"]), 2)
            slot, d = nearest(positions(j, team, team), bx, by)
            r["nearest_own_to_ball_at_completion"] = {**who(team, slot), "dist": d}
            slot, d = nearest(positions(j, dfn, team), bx, by)
            r["nearest_opp_to_ball_at_completion"] = {**who(dfn, slot), "dist": d}
            # 次のボールイベントの実行者（正本の next_ball と照合）
            rows_ev = [dict(tick=e["tick"], period=frames[e["_i"]]["per"],
                            type=e["eventType"], disp=frames[e["_i"]]["dt"], e=e)
                       for e in events if e["tick"] > r["tick"]]
            nb = FM.first_ball_event(rows_ev, r["tick"], f["per"], f["dt"], within_sec=30)
            if nb:
                e = nb["e"]
                r["next_ball_actor"] = {**who(e["team"], e["playerSlot"]),
                                        "team": e["team"], "type": e["eventType"],
                                        "own": e["team"] == team}
                assert (r["next_ball"] == "自チーム") == (e["team"] == team), (r["date"], r["tick"])
            else:
                r["next_ball_actor"] = None
                assert r["next_ball"] not in ("自チーム",), (r["date"], r["tick"], r["next_ball"])
        print(m["date"], "enriched", len(by_date[m["date"]]), flush=True)
    # 浦和戦で学習した名前を全試合へ後付け（監査JSONの未同定の解消）
    for r in pop:
        for key in ("receiver", "nearest_own_to_endpoint_at_kick",
                    "nearest_own_to_ball_at_completion", "nearest_opp_to_endpoint_at_kick",
                    "nearest_opp_to_ball_at_completion", "next_ball_actor"):
            w = r.get(key)
            if w and w.get("pid") in id2name and not w.get("name"):
                # 相手側の同定にノジマ名簿を使わない: ノジマの球の味方/相手の球の相手側だけ
                nojima_person = (r["side"] == "ノジマ") == ("own" in key or key == "receiver"
                                                            or (key == "next_ball_actor" and w.get("own")))
                if key == "next_ball_actor":
                    nojima_person = (r["side"] == "ノジマ") == bool(w.get("own"))
                if nojima_person:
                    w["name"] = id2name[w["pid"]]
    return pop, role_diag, id2name


def label_nojima(w):
    return (w.get("name") or f"未同定(slot{w['slot']})").split()[-1] if w else None


def summarize(pop):
    out = {}
    for s in SIDES:
        out[s] = {}
        for b in BANDS:
            xs = [r for r in pop if r["side"] == s and r["band"] == b]
            ok = [r for r in xs if r["receiver_recorded"]]
            ng = [r for r in xs if not r["receiver_recorded"]]
            d = dict(
                n=len(xs), completed=len(ok), not_completed=len(ng),
                dist_med=med([r["dist"] for r in xs]), fwd_med=med([r["fwd"] for r in xs]),
                fwd_range=[min(r["fwd"] for r in xs), max(r["fwd"] for r in xs)],
                lat_med=med([r["lat"] for r in xs]),
                end_lane5=counter([r["end_lane5"] for r in xs], LANES5),
                end_lane3=counter([r["end_lane"] for r in xs], ["中央", "ハーフスペース", "ワイド"]),
                end_third=counter([r["end_third"] for r in xs],
                                  ["自陣サード", "ミドルサード", "ファイナルサード"]),
                completed_fwd_med=med([r["fwd"] for r in ok]),
                completed_lane5=counter([r["end_lane5"] for r in ok], LANES5),
                receiver_names=counter([label_nojima(r["receiver"]) for r in ok]) if s == "ノジマ" else None,
                receiver_roles=counter([r["receiver"]["role"] for r in ok]),
                receiver_lines=counter([r["receiver"]["line"] for r in ok],
                                       ["DF列", "中盤列", "前線列"]),
                receiver_slots=counter([str(r["receiver_slot"]) for r in ok]),
                receiver_nearest_opp_at_completion_med=med(
                    [r.get("nearest_opp_to_receiver_at_completion") for r in ok]),
                receiver_opp_within3_at_completion=sum(
                    (r.get("nearest_opp_to_receiver_at_completion") or 99) <= 3 for r in ok),
            )
            if ng:
                d["failures"] = dict(
                    n=len(ng), types=counter([str(r["type"]) for r in ng]),
                    fwd_med=med([r["fwd"] for r in ng]), lat_med=med([r["lat"] for r in ng]),
                    endpoint_lane5=counter([r["end_lane5"] for r in ng], LANES5),
                    endpoint_third=counter([r["end_third"] for r in ng],
                                           ["自陣サード", "ミドルサード", "ファイナルサード"]),
                    ball_lane5=counter([r["ball_lane5_at_completion"] for r in ng], LANES5),
                    ball_third=counter([r["ball_third_at_completion"] for r in ng],
                                       ["自陣サード", "ミドルサード", "ファイナルサード"]),
                    ball_to_endpoint_med=med([r["ball_to_endpoint"] for r in ng]),
                    ball_to_endpoint_over3=sum(r["ball_to_endpoint"] > 3 for r in ng),
                    nearest_own_to_ball_names=counter(
                        [label_nojima(r["nearest_own_to_ball_at_completion"]) for r in ng])
                        if s == "ノジマ" else None,
                    nearest_own_to_ball_roles=counter(
                        [r["nearest_own_to_ball_at_completion"]["role"] for r in ng]),
                    nearest_own_to_ball_lines=counter(
                        [r["nearest_own_to_ball_at_completion"]["line"] for r in ng],
                        ["DF列", "中盤列", "前線列"]),
                    nearest_own_to_ball_dist_med=med(
                        [r["nearest_own_to_ball_at_completion"]["dist"] for r in ng]),
                    nearest_own_to_endpoint_at_kick_names=counter(
                        [label_nojima(r["nearest_own_to_endpoint_at_kick"]) for r in ng])
                        if s == "ノジマ" else None,
                    nearest_own_to_endpoint_at_kick_roles=counter(
                        [r["nearest_own_to_endpoint_at_kick"]["role"] for r in ng]),
                    nearest_own_to_endpoint_at_kick_dist_med=med(
                        [r["nearest_own_to_endpoint_at_kick"]["dist"] for r in ng]),
                    nearest_opp_to_ball_dist_med=med(
                        [r["nearest_opp_to_ball_at_completion"]["dist"] for r in ng]),
                    next_ball=counter([r["next_ball"] for r in ng]),
                    next_ball_actor_roles=counter(
                        [r["next_ball_actor"]["role"] for r in ng if r["next_ball_actor"]]),
                    next_ball_actor_names=counter(
                        [label_nojima(r["next_ball_actor"]) for r in ng
                         if r["next_ball_actor"] and r["next_ball_actor"].get("name")]) or None,
                )
            out[s][b] = d
    return out


# ---------------------------------------------------------------- 図
NAVY, TEAL, GREY = "#14365e", "#0e7c7b", "#6b7280"
PALETTE = ["#14365e", "#0e7c7b", "#e8a13a", "#c2504a", "#7a9e43", "#6d6aa8",
           "#b56576", "#4d908e", "#f2cc8f", "#81b29a", "#9d8189", "#577590"]


def setup_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def fig1(data):
    plt = setup_plt()
    summ = data["summary"]
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 11),
                             gridspec_kw=dict(height_ratios=[1.25, 1], hspace=0.55, wspace=0.14))
    # 上段: 受け手の積み上げ（割合。棒の中の数字は実数、名前は凡例）
    for ax, side in zip(axes[0], SIDES):
        key = "receiver_names" if side == "ノジマ" else "receiver_roles"
        cats = []
        for b in BANDS:
            for k in (summ[side][b][key] or {}):
                if k not in cats:
                    cats.append(k)
        totals = {c: sum((summ[side][b][key] or {}).get(c, 0) for b in BANDS) for c in cats}
        cats.sort(key=lambda c: -totals[c])
        colors = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(cats)}
        for x, b in enumerate(BANDS):
            d, bottom = summ[side][b], 0
            for c in cats:
                v = (d[key] or {}).get(c, 0)
                if not v:
                    continue
                h = v / d["n"] * 100
                ax.bar(x, h, bottom=bottom, color=colors[c], width=0.6, edgecolor="white")
                if h >= 4:
                    ax.text(x, bottom + h / 2, str(v), ha="center", va="center",
                            fontsize=10, color="white", weight="bold")
                bottom += h
            if d["not_completed"]:
                h = d["not_completed"] / d["n"] * 100
                ax.bar(x, h, bottom=bottom, color="#d1d5db", width=0.6,
                       edgecolor="#6b7280", hatch="///")
                ax.text(x, bottom + h / 2, f"通らず {d['not_completed']}", ha="center",
                        va="center", fontsize=9.5, color="#374151", weight="bold")
            ax.text(x, 102.5, f"{d['completed']}/{d['n']}本\n前進中央値 {d['fwd_med']}m",
                    ha="center", va="bottom", fontsize=9.5, color=NAVY, weight="bold")
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(color=colors[c], label=f"{c.replace(chr(322), 'l')}（計{totals[c]}）")
                           for c in cats],
                  loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3, frameon=False,
                  fontsize=8.5, handlelength=1.1, columnspacing=0.9)
        ax.set_xticks(range(4)); ax.set_xticklabels(BANDS, fontsize=10.5)
        ax.set_ylabel("帯の中の割合（%）"); ax.set_ylim(0, 118)
        ax.set_title(f"{side}: " + ("受け手（選手名）" if side == "ノジマ" else "受け手（試合内の平均位置の並び）"),
                     fontsize=12, color=NAVY, weight="bold")
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    # 下段: 宛先5レーン（全局面、割合と実数）
    lane_colors = {"右ワイド": "#577590", "右ハーフスペース": "#9db8cc", "中央": "#c2504a",
                   "左ハーフスペース": "#8fc1b5", "左ワイド": "#0e7c7b"}
    for ax, side in zip(axes[1], SIDES):
        for x, b in enumerate(BANDS):
            d, bottom = summ[side][b], 0
            for ln in LANES5:
                v = d["end_lane5"].get(ln, 0)
                if not v:
                    continue
                ax.bar(x, v / d["n"] * 100, bottom=bottom, color=lane_colors[ln], width=0.62,
                       edgecolor="white", label=ln)
                if v / d["n"] >= 0.09:
                    ax.text(x, bottom + v / d["n"] * 50, f"{ln.replace('ハーフスペース','HS')} {v}",
                            ha="center", va="center", fontsize=8.5, color="white", weight="bold")
                bottom += v / d["n"] * 100
            ax.text(x, 102, f"横中央値 {d['lat_med']}m", ha="center", fontsize=9, color=GREY)
        ax.set_xticks(range(4)); ax.set_xticklabels([f"{b}\n({summ[side][b]['n']}本)" for b in BANDS], fontsize=10)
        ax.set_ylabel("宛先レーンの割合（%）"); ax.set_ylim(0, 112)
        ax.set_title(f"{side}: 軌跡終点の5レーン（攻撃方向基準、HS=ハーフスペース）",
                     fontsize=11.5, color=NAVY, weight="bold")
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    fig.suptitle("T-12 GK配球は距離帯で受け手が入れ替わる（9試合、ノジマ128本・相手160本）",
                 fontsize=15, color=NAVY, weight="bold", y=0.985)
    fig.text(0.5, 0.012, "母数=保持局面の最初のイベントがGKパス（種別7・8・10・11）。回収と直接完了は全局面で一致（セカンドボール含まず）。"
                         "斜線=受け手記録なし（狙った受け手は記録されていない）。相手の並びは試合内の平均位置（公称ポジションではない）。",
             ha="center", fontsize=9, color=GREY)
    fig.savefig(BASE / "t12-receivers-by-distance-2026-12-11-fig1.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def draw_pitch(ax, halfL=52.5, halfW=34):
    from matplotlib.patches import Rectangle, Circle, Arc
    ax.set_facecolor("#eef5ee")
    ax.add_patch(Rectangle((-halfW, -halfL), 2 * halfW, 2 * halfL, fill=False, ec="#8aa58a", lw=1.2))
    ax.plot([-halfW, halfW], [0, 0], color="#8aa58a", lw=1)
    ax.add_patch(Circle((0, 0), 9.15, fill=False, ec="#8aa58a", lw=1))
    for s in (-1, 1):
        ax.add_patch(Rectangle((-20.16, s * halfL - (16.5 if s > 0 else 0)), 40.32, 16.5,
                               fill=False, ec="#8aa58a", lw=1))
        ax.add_patch(Rectangle((-9.16, s * halfL - (5.5 if s > 0 else 0)), 18.32, 5.5,
                               fill=False, ec="#8aa58a", lw=1))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.plot([x, x], [-halfL, halfL], color="#b9cdb9", lw=0.7, ls="--")
    for y in (-halfL / 3, halfL / 3):
        ax.plot([-halfW, halfW], [y, y], color="#b9cdb9", lw=0.7, ls=":")
    # lx+ がチームの左。攻撃方向↑では左が画面左に来るようx軸を反転（2026-12-11訂正）
    ax.set_xlim(37, -37); ax.set_ylim(-56, 56); ax.set_aspect("equal"); ax.axis("off")


def fig2(data):
    plt = setup_plt()
    pop, summ = data["rows"], data["summary"]
    fig, axes = plt.subplots(2, 4, figsize=(15.5, 10.5), gridspec_kw=dict(hspace=0.18, wspace=0.06))
    for row, side in enumerate(SIDES):
        for col, b in enumerate(BANDS):
            ax = axes[row][col]; draw_pitch(ax)
            xs = [r for r in pop if r["side"] == side and r["band"] == b]
            for r in xs:
                ax.plot([r["start_lx"], r["end_lx"]], [r["start_ay"], r["end_ay"]],
                        color=TEAL if r["receiver_recorded"] else "#c2504a",
                        lw=0.7, alpha=0.32 if r["receiver_recorded"] else 0.5)
            ok = [r for r in xs if r["receiver_recorded"]]; ng = [r for r in xs if not r["receiver_recorded"]]
            ax.scatter([r["end_lx"] for r in ok], [r["end_ay"] for r in ok], s=34,
                       color=TEAL, edgecolor="white", zorder=5, label="通った（受けた場所の近似）")
            if ng:
                ax.scatter([r["end_lx"] for r in ng], [r["end_ay"] for r in ng], s=62, marker="x",
                           color="#c2504a", linewidths=1.6, zorder=6, label="通らず（軌跡終点）")
                ax.scatter([r["ball_at_completion"][0] for r in ng],
                           [r["ball_at_completion"][1] for r in ng], s=30, marker="s",
                           facecolor="none", edgecolor="#374151", zorder=6,
                           label="通らず（完了時刻の実ボール）")
            d = summ[side][b]
            ax.set_title(f"{side} {b}  {d['completed']}/{d['n']}本\n前進中央値 {d['fwd_med']}m・横 {d['lat_med']}m",
                         fontsize=11, color=NAVY, weight="bold")
            if col == 0:
                ax.text(35, 53, "攻撃方向 ↑", fontsize=9, color=GREY)
                ax.text(24, -54, "左", fontsize=10, color=GREY, weight="bold")
                ax.text(-30, -54, "右", fontsize=10, color=GREY, weight="bold")
    handles, labels = [], []
    for ax in axes.ravel():
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labels:
                handles.append(h); labels.append(l)
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle("GK配球の軌跡と終点: 短い球はCBの脇、30〜40mは大外、40m以上は中央へ（9試合）",
                 fontsize=15, color=NAVY, weight="bold", y=0.985)
    fig.text(0.5, 0.038, "破線=5レーン境界、点線=サード境界。通らなかった球の軌跡終点（×）は種別10では未実現の行き先・投影が混ざるため、"
                         "完了時刻の実ボール（□）も併記（FORMAT.md第9節17）。線は軌跡の始点→終点の弦。",
             ha="center", fontsize=9, color=GREY)
    fig.savefig(BASE / "t12-receivers-by-distance-2026-12-11-fig2.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def main():
    if "--figures-only" in sys.argv:
        data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        for r in data["rows"]:  # 正本レーンとの整合（境界上の1件）
            r["end_lane5"] = r["end_lane"] if r["end_lane"] == "中央" else ("左" if r["end_lx"] > 0 else "右") + r["end_lane"]
        data["summary"] = summarize(data["rows"])
        OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        pop, role_diag, id2name = build_rows()
        keep = ("side", "team", "date", "opponent", "tick", "minute", "type", "flags", "beleza",
                "receiver_recorded", "receiver_slot", "receiver_pid", "completion_tick", "dist",
                "band", "fwd", "lat", "start_lx", "start_ay", "end_lx", "end_ay", "end_lane",
                "end_lane5", "end_third", "end_in_pitch", "next_ball", "next_ball_sec",
                "next_ball_type", "receiver", "receiver_at_kick", "receiver_at_completion",
                "nearest_opp_to_receiver_at_kick", "nearest_opp_to_receiver_at_completion",
                "nearest_own_to_endpoint_at_kick", "nearest_opp_to_endpoint_at_kick",
                "ball_at_completion", "ball_lane5_at_completion", "ball_third_at_completion",
                "ball_to_endpoint", "nearest_own_to_ball_at_completion",
                "nearest_opp_to_ball_at_completion", "next_ball_actor")
        rows = [{k: r.get(k) for k in keep} for r in pop]
        data = dict(
            definitions=dict(
                population="正本 t12-recovery-contrast-2026-12-11 と同一（9試合、保持局面の最初のイベントがGKパス種別7・8・10・11、軌跡あり）。ノジマ128・相手160を局面単位で照合、不一致0件",
                bands="軌跡の弦の長さ 30m未満／30m以上40m未満／40m以上50m未満／50m以上。前進成分・横成分・宛先レーンを併記（FORMAT.md第9節16）",
                recovery="回収と直接完了（受け手記録あり）は288局面すべてで一致。セカンドボールは含まない",
                names="ノジマは浦和戦台本JSONのスロット→名前を選手IDへ移しクロス台帳で補完。相手は選手名を同定せず試合内の平均位置の並びで示す",
                role="並び=出場中（10フレームごと）にフィールドプレーヤー10人の中で縦位置が平均して何番目に後ろか。4.5以下DF列／7.5以下中盤列／それより前 前線列。|横中央値|<=9.16m 中央寄り、それ以外サイド寄り（左右は攻撃方向基準）。公称ポジションではない",
                failures="受け手記録が無いため狙った受け手は断定しない。軌跡終点（種別10は未実現の行き先・投影が混ざる、第9節17）、完了時刻+2フレームの実ボール位置とその最寄り味方・相手、次のボールイベント実行者を観測として記録",
                lane5="攻撃方向基準 lx+が左。|lx|<=9.16 中央／<=20.16 ハーフスペース／ワイド"),
            reproduction=dict(n=len(rows), expected=EXPECTED, mismatch=[],
                              unidentified_nojima_receivers=sum(
                                  1 for r in rows if r["side"] == "ノジマ" and r["receiver_recorded"]
                                  and not (r["receiver"] or {}).get("name"))),
            nojima_id2name={str(k): v for k, v in id2name.items()},
            summary=summarize(rows), role_profiles=role_diag, rows=rows)
        OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    pass  # Q-205: 図は生成しない(既存図の上書き防止)
    print(json.dumps(data["reproduction"], ensure_ascii=False))
    for s in SIDES:
        for b in BANDS:
            print(f"\n== {s} {b}")
            print(json.dumps(data["summary"][s][b], ensure_ascii=False))


if __name__ == "__main__":
    main()
