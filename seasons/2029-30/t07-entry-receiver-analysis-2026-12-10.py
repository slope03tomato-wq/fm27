#!/usr/bin/env python3
"""T-07 深掘り集計（2026-12-10、ユーザー指示）: 目的意識の分岐の切り分けと
「崩しの入口＝ビルドアップの出口」の検証。

集計前に固定した定義（結果を見て変えない）:
  母数: .fmlens 9試合、ノジマ保持局面のうちファイナルサード到達局面
    （既存T-07集計と同一の646局面。LP.seq_indices／enrich の arrive_ft）。
  入口フレーム: 局面内でボールが初めて bay > halfL/3 になったフレーム。
  入口レーン: 入口フレームのボール横位置（中央 |lx|<=9.16、
    ハーフスペース <=20.16、ワイド それ以外）。
  ハーフスペース受け手の存在（入口フレーム時点）:
    ノジマのフィールドプレーヤー（GKスロット除く）のうち、
    ハーフスペースレーン（9.16<|lx|<=20.16）にいて、縦位置が
    ファイナルサード内（ay > halfL/3）にある選手が1人以上いること。
    ボール保持者本人（ボールから2m以内の最寄り味方）は受け手から除く。
    感度として、縦位置がライン手前5m以内（ay > halfL/3 - 5）も併記する。
  受け手の質の代理（入口フレーム時点）:
    その受け手について、最寄り相手までの距離（3m以上を「空いている」）、
    身体の向き angle（前向き=攻撃方向から45度以内。変換は
    angle-recheck の facing_deg と同じ）。
  「ハーフスペースが選ばれた」（入口後5秒以内）:
    入口後5秒以内に、ボールがハーフスペースレーンかつファイナルサード内に
    到達した局面（経路として選ばれた）か、入口後5秒以内の最初のパス試行の
    受け手が入口時点でハーフスペースにいた選手であることの、いずれか。
    局面全体での到達も併記する。
  ビルドアップの出口としての見方:
    出口レーン＝入口レーン（同一）。出口がワイドになる局面について、
    (a) 入口の5秒前のボールのレーン、(b) ラインを越えた方法
    （パスで越えた＝越境区間にパスイベントの到達点がファイナルサード内／
    運搬＝それ以外）、(c) 入口時点で相手がハーフスペース帯
    （ライン前後10mの帯、ハーフスペースレーン）に置いていた人数、
    (d) 入口時点でノジマが同帯ハーフスペースに置いていた人数、を数える。
出力: t07-entry-receiver-analysis-2026-12-10.json
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402  angle保持版を先に読み、LP側でも共有させる
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

PASS_TYPES = LP.PASS_TYPES


def lane_of(lx):
    return ("中央" if abs(lx) <= 9.16 else
            "ハーフスペース" if abs(lx) <= 20.16 else "ワイド")


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


rows = []
for m in B.collect_matches():
    # LP frames（局面・入口の特定用）
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    opp = "away" if noj == "home" else "home"
    ns = LP.enrich(m, frames, events, noj)
    # raw frames（選手位置・angle 用）
    raw, _ = B.parse(m["path"])
    raw = [f for f in raw if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in raw[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    sign = 1 if noj == "home" else -1
    raw_by_tick = {f["tick"]: f for f in raw}

    def conv(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign * lx, sign * ay

    def facing_fwd(period, ang):
        if ang is None or ang >= 361:
            return None
        s = B.ORIENT.get(period, -1 if period == 1 else 1)
        vy = s * math.cos(math.radians(ang))
        if noj != "home":
            vy = -vy
        deg = math.degrees(math.acos(max(-1.0, min(1.0, vy))))
        return deg <= 45

    gk_slot = 0 if noj == "home" else 18
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        halfL = frames[a]["halfL"]
        entry_k = None
        for k in range(a, b + 1):
            if frames[k]["bay"] > halfL / 3:
                entry_k = k
                break
        if entry_k is None:
            continue
        ef = frames[entry_k]
        entry_lane = lane_of(ef["blx"])
        rf = raw_by_tick.get(ef["tick"])
        if rf is None:
            continue
        # 入口フレームの選手配置（ノジマ攻撃方向基準）
        mates, opps = [], []
        for p in rf["players"]:
            if not p[4]:
                continue
            lx, ay = conv(rf["period"], p[3], p[5])
            rec = dict(pid=p[1], slot=p[0], lx=lx, ay=ay,
                       fwd=facing_fwd(rf["period"], p[6] if len(p) > 6 else 361))
            (mates if p[2] == noj else opps).append(rec)
        ball = (ef["blx"], ef["bay"])
        mates.sort(key=lambda r: math.hypot(r["lx"] - ball[0], r["ay"] - ball[1]))
        carrier_pid = mates[0]["pid"] if mates else None

        def hs_receivers(depth_slack):
            out = []
            for r in mates:
                if r["slot"] == gk_slot or r["pid"] == carrier_pid:
                    continue
                if 9.16 < abs(r["lx"]) <= 20.16 and r["ay"] > halfL / 3 - depth_slack:
                    nd = min((math.hypot(o["lx"] - r["lx"], o["ay"] - r["ay"])
                              for o in opps), default=None)
                    out.append(dict(pid=r["pid"], lx=r["lx"], ay=r["ay"],
                                    nearest_opp=nd, fwd=r["fwd"]))
            return out

        hs0 = hs_receivers(0)
        hs5 = hs_receivers(5)
        # 入口後5秒以内にハーフスペース（FT内）へボールが到達したか／局面全体
        def hs_reached(k_from, k_to):
            return any(9.16 < abs(frames[k]["blx"]) <= 20.16
                       and frames[k]["bay"] > halfL / 3
                       for k in range(k_from, min(k_to, b) + 1))
        dt0 = ef["dt"]
        k5 = entry_k
        while k5 + 1 <= b and frames[k5 + 1]["dt"] - dt0 <= 20:  # 5秒=20tick
            k5 += 1
        hs_in_5s = hs_reached(entry_k, k5)
        hs_in_phase = hs_reached(entry_k, b)
        # 入口後5秒以内の最初のパス試行の受け手が入口時HS受け手か
        hs_pids = {r["pid"] for r in hs0}
        first_pass_to_hs = None
        ev = sorted((e for e in events if e["team"] == noj
                     and ef["tick"] <= e["tick"] <= frames[k5]["tick"]),
                    key=lambda e: e["tick"])
        for e in ev:
            if e["eventType"] in PASS_TYPES:
                first_pass_to_hs = e["receiverId"] in hs_pids if hs_pids else False
                break
        # 出口の作られ方: 5秒前のボールのレーンと越境方法
        k_pre = entry_k
        while k_pre - 1 >= a and frames[entry_k]["dt"] - frames[k_pre - 1]["dt"] <= 20:
            k_pre -= 1
        pre_lane = lane_of(frames[k_pre]["blx"])
        cross_events = [e for e in events if e["team"] == noj
                        and frames[max(a, entry_k - 40)]["tick"] <= e["tick"] <= ef["tick"]
                        and e["eventType"] in PASS_TYPES + LP.CROSS_TYPES]
        crossed_by_pass = False
        for e in cross_events:
            if e["traj"]:
                elx, eay = conv(ef["per"], e["traj"][-1][0], e["traj"][-1][1])
                if eay > halfL / 3:
                    crossed_by_pass = True
        # ライン前後10m帯のハーフスペース人数
        def band_n(side, team_list):
            return sum(1 for r in team_list
                       if 9.16 < abs(r["lx"]) <= 20.16
                       and abs(r["ay"] - halfL / 3) <= 10
                       and r["slot"] != (gk_slot if team_list is mates else (0 if opp == "home" else 18)))
        rows.append(dict(
            lane=entry_lane, beleza=s["beleza"],
            shots=s["shots"], xg=s["xg_seq"],
            hs_present=len(hs0) > 0, hs_n=len(hs0),
            hs5_present=len(hs5) > 0,
            hs_open=any(r["nearest_opp"] is not None and r["nearest_opp"] >= 3 for r in hs0),
            hs_fwd=any(r["fwd"] for r in hs0 if r["fwd"] is not None),
            hs_nearest_opp_min=min((r["nearest_opp"] for r in hs0
                                    if r["nearest_opp"] is not None), default=None),
            hs_in_5s=hs_in_5s, hs_in_phase=hs_in_phase,
            first_pass_to_hs=first_pass_to_hs,
            pre_lane=pre_lane, crossed_by_pass=crossed_by_pass,
            band_opp_hs=band_n("opp", opps), band_mate_hs=band_n("mate", mates),
        ))

print("rows:", len(rows), collections.Counter(r["lane"] for r in rows))


def agg(rs):
    n = len(rs)
    return dict(
        n=n,
        hs_present_pct=pct(sum(r["hs_present"] for r in rs), n),
        hs5_present_pct=pct(sum(r["hs5_present"] for r in rs), n),
        hs_open_pct=pct(sum(r["hs_open"] for r in rs), n),
        hs_fwd_pct=pct(sum(r["hs_fwd"] for r in rs), n),
        hs_in_5s_pct=pct(sum(r["hs_in_5s"] for r in rs), n),
        hs_in_phase_pct=pct(sum(r["hs_in_phase"] for r in rs), n),
        shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
        xg_per=round(sum(r["xg"] for r in rs) / n, 4) if n else None,
    )


non_hs = [r for r in rows if r["lane"] != "ハーフスペース"]
wide = [r for r in rows if r["lane"] == "ワイド"]
out = dict(
    denominator="ノジマ保持局面のうちファイナルサード到達局面（9試合）",
    total=len(rows),
    by_lane={ln: agg([r for r in rows if r["lane"] == ln])
             for ln in ("中央", "ハーフスペース", "ワイド")},
    # 目的分岐の切り分け: ハーフスペース入口でなかった局面で、入口時点で受け手がいたか
    non_hs_entry=dict(
        agg=agg(non_hs),
        hs_present_n=sum(r["hs_present"] for r in non_hs),
        hs_present_and_open_n=sum(r["hs_present"] and r["hs_open"] for r in non_hs),
        hs_present_but_not_reached_5s_n=sum(
            r["hs_present"] and not r["hs_in_5s"] for r in non_hs),
        hs_present_reached_5s_n=sum(
            r["hs_present"] and r["hs_in_5s"] for r in non_hs),
        hs_absent_n=sum(not r["hs_present"] for r in non_hs),
        first_pass_to_hs=dict(collections.Counter(
            str(r["first_pass_to_hs"]) for r in non_hs if r["hs_present"])),
    ),
    hs_entry_lane_phases=agg([r for r in rows if r["lane"] == "ハーフスペース"]),
    # 出口がワイドになる局面の内訳
    wide_exit=dict(
        agg=agg(wide),
        pre_lane_5s=dict(collections.Counter(r["pre_lane"] for r in wide)),
        crossed_by_pass_pct=pct(sum(r["crossed_by_pass"] for r in wide), len(wide)),
        band_opp_hs_median=med([r["band_opp_hs"] for r in wide]),
        band_mate_hs_median=med([r["band_mate_hs"] for r in wide]),
        hs_present_pct=pct(sum(r["hs_present"] for r in wide), len(wide)),
    ),
    hs_exit_band=dict(
        band_opp_hs_median=med([r["band_opp_hs"] for r in rows if r["lane"] == "ハーフスペース"]),
        band_mate_hs_median=med([r["band_mate_hs"] for r in rows if r["lane"] == "ハーフスペース"]),
        crossed_by_pass_pct=pct(
            sum(r["crossed_by_pass"] for r in rows if r["lane"] == "ハーフスペース"),
            sum(1 for r in rows if r["lane"] == "ハーフスペース")),
    ),
)
(BASE / "t07-entry-receiver-analysis-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
