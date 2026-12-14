#!/usr/bin/env python3
"""Q-090 GK起点で「短く出して結局長く蹴る」形（2026-12-11夜）。

====================================================================
定義・分母（結果を見る前に固定。ここが正本）
====================================================================
母数: t12-remaining-2026-12-11.json の288本（9試合、保持局面の最初の
イベントがGKパス種別7・8・10・11。ノジマ128・相手160）。局面区間と
局面の行方（到達・エリア・シュート・xG）は同母数の
t12-recovery-contrast-2026-12-11.json を (side,date,tick) で結合し、
帯別本数を assert する。局面 = long-possession-analysis.seq_indices
（possession表示が同一チーム、None 2秒超とピリオド境界で切断）。
出所の問い: trend-goalkick-reach-2026-12-11-night.md の二次引用
「短く出してから長い形が一番悪い可能性」。外部の率・係数は輸入しない。

主定義:
- 短い初球 = GK初球の軌跡の弦 30m未満（既存T-12の帯。言語シートの
  ショートパス15m未満とは違うので、15m未満／15〜30mを感度で併記）。
- 「結局長く蹴った」 = 同じ保持局面の中で、初球の後に、自軍のパス
  （種別7・8・10・11）かクリア等（種別24）で軌跡の弦30m以上を
  蹴ったことがある。ただし蹴った場所がファイナルサードのものは数えない
  （運んだ先の長いサイドチェンジ等を「結局蹴った」に混ぜない。件数は
  別列に記録）。クロス（12・13・15・16）と再開（スローイン8・FK16・
  コーナー64の旗）は数えない。GKへ戻して蹴った分は含み、旗を付ける。
- 感度: 40m以上（30〜40mはフリーなSBへの斜めの球が主で競り合い球では
  ない、Q-005の留保）、パスだけ（クリア等24を除く）、初球15m未満。
- 比較群: (a) 短い初球で長く蹴らなかった、(b) 短い初球→結局30m以上、
  (c) 初球から30m以上、補助に初球40m以上と短い→40m以上。

行方（局面単位、分母は各群の全局面）:
- ファイナルサード到達 = 既存 reach_final（局面中の実ボールが
  ay > halfL/3。長い球の飛行で線を越えて失った分も含む）。
- 補助「自軍イベントがファイナルサード」 = 局面内の自軍ボールイベント
  （再開除く）の始点がファイナルサード、または完了パス／クロスの
  軌跡終点がファイナルサード。飛行だけの越境を除く側の物差し。
- エリア到達（シュート飛行除く既存 box）、オープンプレーのシュート
  局面・本数・xG（既存 open_*、セットプレー除外区間方式）。
- 局面の残り時間・最大到達 ay・終了時のボール ay、局面終了後15秒以内の
  相手シュート（重複計上ありうる集中の指標で因果ではない）。

読み方の約束:
- 群は保持の途中で決まる（処置後の量）。「結局長く蹴った」局面は蹴る
  ところまで生き残った局面であり、長く蹴らなかった群には早い喪失と
  成功の両方が入る。率の差を「長く蹴ったせい」「短く出せば良くなる」
  と読まない。TI-07の指標設計材料（初球だけ見ると何が漏れるか）まで。
- 距離は軌跡の弦。未完了の終点は未実現の行き先・投影が混ざる
  （FORMAT第9節17項）ため、宛先レーンを奪われた場所と読まない。
- 保持表示の遅れ（通常0.25秒、裾あり。Q-066）で局面境界付近の
  イベント帰属は動きうる。相手は9試合合算でリーグ平均ではない。
- 決定C維持（記録と検証のみ、TI-07試行の提案なし）。90分制。

出力: gk-short-then-long-2026-12-11.json / .png
再実行: python3 gk-short-then-long-2026-12-11.py（--derived でJSONから図のみ）
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
_spec = importlib.util.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LP)

OUT = BASE / "gk-short-then-long-2026-12-11.json"
RESTART = FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT
SIDES = ["ノジマ", "相手"]
EXPECTED = {"ノジマ": {"30m未満": 55, "30〜40m": 15, "40〜50m": 16, "50m以上": 42},
            "相手": {"30m未満": 101, "30〜40m": 8, "40〜50m": 14, "50m以上": 37}}


def med(xs, nd=1):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def rate(k, n):
    if not n:
        return dict(k=k, n=n, pct=None, wilson95=None)
    p, z = k / n, 1.959964
    d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return dict(k=k, n=n, pct=round(100 * p, 1),
                wilson95=[round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)])


def extract():
    t12 = json.loads((BASE / "t12-remaining-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
    rec = json.loads((BASE / "t12-recovery-contrast-2026-12-11.json").read_text(encoding="utf-8"))
    outcome = {(s, r["date"], r["tick"]): r for s, v in rec["rows"].items() for r in v}
    assert len(t12) == 288 and len(outcome) == 288
    for side in SIDES:
        for b, n in EXPECTED[side].items():
            assert sum(r["side"] == side and r["band"] == b for r in t12) == n, (side, b)
    by_date = collections.defaultdict(list)
    for r in t12:
        by_date[r["date"]].append(r)
    rows = []
    for m in B.collect_matches():
        if m["date"] not in by_date:
            continue
        frames, events = LP.prepare_frames(m)   # ノジマ基準座標
        orient = dict(B.ORIENT); noj = m["nojima"]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        for e in events:
            e["_i"] = by_tick.get(e["tick"])
        events = sorted((e for e in events if e["_i"] is not None),
                        key=lambda e: (e["_i"], e["tick"]))
        halfL = frames[-1]["halfL"]

        def conv(period, x, y, team):
            B.ORIENT.clear(); B.ORIENT.update(orient)
            lx, ay = B.norm(period, x, y)
            s = (1 if noj == "home" else -1) * (1 if team == noj else -1)
            return s * lx, s * ay

        for r in by_date[m["date"]]:
            o = outcome[(r["side"], r["date"], r["tick"])]
            team = r["team"]; a, b = o["seq"]; i0 = by_tick[r["tick"]]
            s = 1 if team == noj else -1
            assert a <= i0 <= b
            evs = []
            for e in events:
                if not (i0 <= e["_i"] <= b) or e["team"] != team:
                    continue
                if e["eventType"] not in FM.BALL_TYPES or (e["flags"] & RESTART):
                    continue
                f = frames[e["_i"]]
                d = dict(sec=round((f["dt"] - frames[i0]["dt"]) / 4, 2), tick=e["tick"],
                         type=e["eventType"], flags=e["flags"], slot=e["playerSlot"],
                         gk=e["playerSlot"] == FM.event_gk_slot,
                         completed=e["receiverSlot"] != FM.EVENT_NO_RECEIVER)
                if e.get("traj"):
                    (x1, y1), (x2, y2) = e["traj"][0], e["traj"][-1]
                    slx, say = conv(f["per"], x1, y1, team)
                    elx, eay = conv(f["per"], x2, y2, team)
                    d.update(dist=round(math.hypot(x2 - x1, y2 - y1), 2),
                             start_lx=round(slx, 2), start_ay=round(say, 2),
                             end_lx=round(elx, 2), end_ay=round(eay, 2),
                             fwd=round(eay - say, 2), start_third=FM.third_of(say, halfL),
                             start_lane=FM.lane_of(slx), end_lane=FM.lane_of(elx),
                             end_third=FM.third_of(eay, halfL))
                else:
                    lx, ay = conv(f["per"], e["lat"], e["lon"], team)
                    d.update(dist=None, start_lx=round(lx, 2), start_ay=round(ay, 2),
                             start_third=FM.third_of(ay, halfL))
                evs.append(d)
            assert evs and evs[0]["tick"] == r["tick"], (r["date"], r["tick"], evs[:1])
            assert abs(evs[0]["dist"] - r["dist"]) <= 0.011
            later = evs[1:]

            def longs(thr, types, pre_final=True):
                return [e for e in later if e["type"] in types and e["dist"] is not None
                        and e["dist"] >= thr
                        and (e["start_third"] != "ファイナルサード" if pre_final
                             else e["start_third"] == "ファイナルサード")]
            L30 = longs(30, FM.PASS_TYPES + (FM.CLEAR_TYPE,))
            L40 = longs(40, FM.PASS_TYPES + (FM.CLEAR_TYPE,))
            L30p = longs(30, FM.PASS_TYPES)
            first = L30[0] if L30 else None
            coords = [(s * frames[k]["blx"], s * frames[k]["bay"]) for k in range(i0, b + 1)]
            opp = "away" if team == "home" else "home"
            end_dt = frames[b]["dt"]
            opp_shots_15 = sum(1 for e in events if e["team"] == opp
                               and e["eventType"] in FM.SHOT_TYPES
                               and frames[e["_i"]]["per"] == frames[b]["per"]
                               and 0 < frames[e["_i"]]["dt"] - end_dt <= 15 * 4)
            own_event_final = any(
                e["start_third"] == "ファイナルサード"
                or (e["completed"] and e.get("end_third") == "ファイナルサード"
                    and e["type"] in FM.PASS_TYPES + FM.CROSS_TYPES)
                for e in evs)
            short = r["dist"] < 30
            rows.append(dict(
                side=r["side"], team=team, date=r["date"], opponent=r["opponent"],
                tick=r["tick"], minute=r["minute"], beleza=r["beleza"],
                first_dist=r["dist"], first_band=r["band"], first_fwd=r["fwd"],
                first_end_lane=r["end_lane"], first_end_third=r["end_third"],
                score_state=r["score_state"], short=short,
                group=("短い→結局30m以上" if L30 else "短い→長く蹴らなかった") if short
                      else "初球から30m以上",
                n_own_events=len(evs), n_later_passes=sum(e["type"] in FM.PASS_TYPES for e in later),
                then_long30=bool(L30), then_long40=bool(L40), then_long30_pass_only=bool(L30p),
                n_long30=len(L30),
                n_long30_in_final=len(longs(30, FM.PASS_TYPES + (FM.CLEAR_TYPE,), False)),
                first_long=first,
                passes_before_long=(sum(e["type"] in FM.PASS_TYPES for e in later[:later.index(first)])
                                    if first else None),
                long_by_gk_return=bool(first and first["gk"]),
                reach_final=o["reach_final"], own_event_final=own_event_final,
                box=o["box"], open_shots=o["open_shots"], open_xg=o["open_xg"],
                remain_sec=o["remain_sec"], max_ay=round(max(y for _, y in coords), 2),
                end_ball_ay=coords[-1][1], opp_shots_15s_after=opp_shots_15,
                halfL=halfL, events=evs))
        print(m["date"], len(by_date[m["date"]]), flush=True)
    assert len(rows) == 288
    return rows


def agg(xs):
    n = len(xs)
    if not n:
        return dict(n=0)
    return dict(
        n=n, matches=len({r["date"] for r in xs}),
        reach_final=rate(sum(r["reach_final"] for r in xs), n),
        own_event_final=rate(sum(r["own_event_final"] for r in xs), n),
        box=rate(sum(r["box"] for r in xs), n),
        shot_seqs=rate(sum(r["open_shots"] > 0 for r in xs), n),
        shots=sum(r["open_shots"] for r in xs),
        xg=round(sum(r["open_xg"] for r in xs), 3),
        remain_sec_med=med([r["remain_sec"] for r in xs]),
        max_ay_med=med([r["max_ay"] for r in xs]),
        end_ball_ay_med=med([r["end_ball_ay"] for r in xs]),
        opp_shot_15s_seqs=rate(sum(r["opp_shots_15s_after"] > 0 for r in xs), n),
        opp_shots_15s=sum(r["opp_shots_15s_after"] for r in xs),
        own_events_med=med([r["n_own_events"] for r in xs]))


def tables(rows):
    T = {}
    for side in SIDES:
        xs = [r for r in rows if r["side"] == side]
        short = [r for r in xs if r["short"]]
        groups = {
            "短い→長く蹴らなかった": [r for r in short if not r["then_long30"]],
            "短い→結局30m以上": [r for r in short if r["then_long30"]],
            "初球から30m以上": [r for r in xs if not r["short"]],
            "短い→結局40m以上": [r for r in short if r["then_long40"]],
            "短い→40m以上なし": [r for r in short if not r["then_long40"]],
            "初球から40m以上": [r for r in xs if r["first_dist"] >= 40],
            "短い全部": short,
            "初球15m未満": [r for r in xs if r["first_dist"] < 15],
            "初球15〜30m": [r for r in xs if 15 <= r["first_dist"] < 30],
        }
        tl = [r for r in short if r["then_long30"]]
        T[side] = dict(
            n=len(xs), short=len(short),
            then_long30_of_short=rate(len(tl), len(short)),
            then_long40_of_short=rate(sum(r["then_long40"] for r in short), len(short)),
            then_long30_pass_only_of_short=rate(
                sum(r["then_long30_pass_only"] for r in short), len(short)),
            then_long30_by_first_band={
                k: rate(sum(r["then_long30"] for r in xs if lo <= r["first_dist"] < hi),
                        sum(lo <= r["first_dist"] < hi for r in xs))
                for k, lo, hi in (("15m未満", 0, 15), ("15〜30m", 15, 30))},
            then_long30_beleza_excluded=rate(
                sum(r["then_long30"] for r in short if not r["beleza"]),
                sum(not r["beleza"] for r in short)),
            groups={k: agg(v) for k, v in groups.items()},
            groups_beleza_excluded={k: agg([r for r in v if not r["beleza"]])
                                    for k, v in groups.items() if k in
                                    ("短い→長く蹴らなかった", "短い→結局30m以上", "初球から30m以上")},
            first_long_detail=dict(
                n=len(tl),
                sec_med=med([r["first_long"]["sec"] for r in tl]),
                passes_before_med=med([r["passes_before_long"] for r in tl]),
                dist_med=med([r["first_long"]["dist"] for r in tl]),
                fwd_med=med([r["first_long"]["fwd"] for r in tl]),
                start_ay_med=med([r["first_long"]["start_ay"] for r in tl]),
                types=dict(collections.Counter(str(r["first_long"]["type"]) for r in tl)),
                start_third=dict(collections.Counter(r["first_long"]["start_third"] for r in tl)),
                start_lane=dict(collections.Counter(r["first_long"]["start_lane"] for r in tl)),
                end_lane=dict(collections.Counter(r["first_long"]["end_lane"] for r in tl)),
                completed=rate(sum(r["first_long"]["completed"] for r in tl), len(tl)),
                by_gk_return=sum(r["long_by_gk_return"] for r in tl),
                central40=sum(r["first_long"]["dist"] >= 40 and r["first_long"]["end_lane"] == "中央"
                              for r in tl),
                score_state=dict(collections.Counter(r["score_state"] for r in tl)),
            ),
            short_score_state={k: rate(sum(r["then_long30"] for r in short if r["score_state"] == k),
                                       sum(r["score_state"] == k for r in short))
                               for k in ("リード", "同点", "ビハインド")},
            long30_in_final_only=sum(bool(r["n_long30_in_final"]) and not r["then_long30"]
                                     for r in short),
            # 結果を見てから追加した記述のみ（境界は既存のサード・種別・実行者）
            then_long_diagnostics={
                "自陣サードから": agg([r for r in tl if r["first_long"]["start_third"] == "自陣サード"]),
                "ミドルサードから": agg([r for r in tl if r["first_long"]["start_third"] == "ミドルサード"]),
                "GKへ戻して": agg([r for r in tl if r["long_by_gk_return"]]),
                "クリア等24": agg([r for r in tl if r["first_long"]["type"] == FM.CLEAR_TYPE]),
                "完了した長い球": agg([r for r in tl if r["first_long"]["completed"]]),
                "完了しなかった長い球": agg([r for r in tl if not r["first_long"]["completed"]]),
            },
            own_third_long_any={str(thr): rate(sum(
                any(e["type"] in FM.PASS_TYPES + (FM.CLEAR_TYPE,) and e.get("dist")
                    and e["dist"] >= thr and e["start_third"] == "自陣サード"
                    for e in r["events"]) for r in xs), len(xs)) for thr in (30, 40)},
            per_match={d: dict(short=sum(r["date"] == d for r in short),
                               then_long=sum(r["date"] == d and r["then_long30"] for r in short))
                       for d in sorted({r["date"] for r in xs})},
        )
    return T


def figure(data):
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
    T = data["tables"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
    groups = ["短い→長く蹴らなかった", "短い→結局30m以上", "初球から30m以上"]
    labels = ["短い→\n長く蹴らず", "短い→\n結局30m以上", "初球から\n30m以上"]
    colors = {"ノジマ": "#1b6ca8", "相手": "#c0392b"}
    for ax, key, title in ((axes[0], "reach_final", "ファイナルサード到達（実ボール、飛行含む）"),
                           (axes[1], "own_event_final", "自軍イベントがファイナルサード"),
                           (axes[2], "shot_seqs", "オープンプレーのシュート局面")):
        for j, side in enumerate(SIDES):
            vals = [T[side]["groups"][g][key] for g in groups]
            x = [i + (j - .5) * .38 for i in range(3)]
            ax.bar(x, [v["pct"] or 0 for v in vals], width=.36, color=colors[side], label=side)
            for xi, v in zip(x, vals):
                if v["wilson95"]:
                    ax.plot([xi, xi], v["wilson95"], color="#333", lw=1.2)
                ax.text(xi, (v["pct"] or 0) + 2, f'{v["k"]}/{v["n"]}', ha="center", fontsize=9)
        ax.set_xticks(range(3), labels, fontsize=9); ax.set_ylim(0, 112)
        ax.set_title(title, fontsize=11); ax.grid(axis="y", alpha=.25); ax.set_axisbelow(True)
    axes[0].set_ylabel("局面の割合（%）／縦線=Wilson 95%")
    axes[0].legend(frameon=False)
    fig.suptitle("GK起点288局面: 短い初球（30m未満）の後に結局30m以上を蹴ったか\n"
                 "群は保持の途中で決まる記述で、長く蹴ったせいとは読まない", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .90))
    fig.savefig(BASE / "gk-short-then-long-2026-12-11.png", dpi=160)


if __name__ == "__main__":
    if "--derived" in sys.argv:
        data = json.loads(OUT.read_text(encoding="utf-8"))
    else:
        rows = extract()
        data = dict(definitions="スクリプト冒頭が正本", tables=tables(rows), rows=rows)
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    figure(data)
    print(json.dumps(data["tables"], ensure_ascii=False, indent=1))
