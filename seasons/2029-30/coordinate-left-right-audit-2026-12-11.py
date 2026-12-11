#!/usr/bin/env python3
"""左右・座標系の根本精査（2026-12-11）。

既存の norm() を前提にせず、.fmlens 生座標から測り直す。
変換の候補は2つだけ（縦方向 s が決まれば、左右は lx=-s*x か lx=+s*x か）。
どちらが「チームの左」かを、fmlens 外の情報（FM戦術画面の DF(L)/DF(R) 等）
で同定した選手の実位置で判定する。あわせて
- 生座標の原点・軸・寸法、イベント座標(lat/lon)とフレーム座標(x/y)の符号一致
- 攻撃方向 s の判定（GK位置／シュート・コーナー・得点の到達端で三重に）
- ハーフ・ホーム/アウェイで生符号が実際に反転し、正規化後だけ安定するか
- キックオフ布陣、スロット並び（相手含む）、身体の向き角の手系
を9試合で出す。出力: 同名 .json。決定C維持（戦術試行なし）。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402  parse/collect_matches のみ使用（normは使わない）

# FM戦術画面（2029-10-24、data/2029-30/images/
# Football_Manager_27_2026_12_07_22_47_33_5_dhik.png）で読める公称配置。
# fmlens座標とは無関係な外部情報。背番号も同じ画面。
SCREEN = {  # name: (背番号, 公称, 期待する側 +1=左/-1=右/0=中央寄り)
    "Shuka Kitahara": (3, "DF(L)", +1),
    "Namie Shimabukuro": (17, "DF(R)", -1),
    "Emma Viklund": (14, "AM(L)", +1),
    "Moe Tomoe": (32, "AM(R)", -1),
    "Nonoka Nagao": (19, "DF(L)控え", +1),
    "Aki Kiryu": (25, "WB(R)控え", -1),
    "Riko Tsutsui": (2, "DF(C)・画面ではCBの左", +1),
    "Daria Sokołowska": (4, "DF(C)・画面ではCBの右", -1),
    "Yuna Hazekawa": (15, "MF(C)・画面ではCMの左", +1),
    "Yua Sasai": (12, "MF(C)・画面ではCMの右", -1),
    "Mayu Otake": (10, "ST(C)", 0),
    "Uruha Iwasaki": (1, "GK", 0),
}
SHOT, PASS, CROSS = (1, 2, 3, 4, 5), (7, 8, 10, 11), (12, 13, 15, 16)


def mean(xs):
    xs = list(xs)
    return round(statistics.mean(xs), 2) if xs else None


def main():
    matches = B.collect_matches()
    lineup = json.loads((BASE / "matches/2029-10-24-urawa/fmlens-analysis.json")
                        .read_text())["lineup"]
    out = dict(matches=[], screen_vs_lineup=[], notes=[])
    # 同定チェーンの検算: 戦術画面の背番号 = fmlensメタデータ名簿の背番号か
    for name, (shirt, pos, side) in SCREEN.items():
        row = next((r for r in lineup if r["name"] == name), None)
        out["screen_vs_lineup"].append(dict(
            name=name, screen_shirt=shirt, screen_pos=pos,
            lineup_shirt=row and row["shirtNumber"], lineup_slot=row and row["slot"],
            metadata_position=row and row["metadataPosition"],
            shirt_match=bool(row and row["shirtNumber"] == shirt)))

    pid2name = {}
    parsed = {}
    for m in matches:
        frames, events = B.parse(m["path"])
        frames = [f for f in frames if f["period"] < 3]
        parsed[m["date"]] = (frames, events)
        if m["date"] == "2029-10-24":
            slot2name = {r["slot"]: r["name"] for r in lineup}
            for f in frames[:50]:
                for p in f["players"]:
                    if p[0] in slot2name:
                        pid2name.setdefault(p[1], slot2name[p[0]])
    out["pid_count"] = len(pid2name)

    angle_err = {"sin_cos": [], "mirrored": []}
    for m in matches:
        frames, events = parsed[m["date"]]
        noj = m["nojima"]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        halfW = max(f["halfW"] for f in frames); halfL = max(f["halfL"] for f in frames)
        rec = dict(date=m["date"], opponent=m["opponent"], nojima=noj,
                   score=m.get("score"), frames=len(frames),
                   halfW=halfW, halfL=halfL,
                   raw_player_x=[min(p[3] for f in frames[::50] for p in f["players"] if p[4]),
                                 max(p[3] for f in frames[::50] for p in f["players"] if p[4])],
                   raw_player_y=[min(p[5] for f in frames[::50] for p in f["players"] if p[4]),
                                 max(p[5] for f in frames[::50] for p in f["players"] if p[4])],
                   raw_ball_x=[min(f["ballX"] for f in frames) / 100, max(f["ballX"] for f in frames) / 100],
                   raw_ball_y=[min(f["ballY"] for f in frames) / 100, max(f["ballY"] for f in frames) / 100],
                   periods={})

        # ---- 攻撃方向 s: GK位置（全フレーム／既存の200間引き）・シュート・コーナー・得点
        S = {}
        for per in (1, 2):
            pf = [f for f in frames if f["period"] == per]
            gk = {}
            for slot, team in ((0, "home"), (18, "away")):
                ys = [p[5] for f in pf for p in f["players"] if p[0] == slot and p[4]]
                xs = [p[3] for f in pf for p in f["players"] if p[0] == slot and p[4]]
                gk[team] = dict(mean_raw_y=mean(ys), mean_raw_x=mean(xs), n=len(ys))
            sampled = [p[5] for f in frames[::200] if f["period"] == per
                       for p in f["players"] if p[0] == 0 and p[4]]
            s = -1 if gk["home"]["mean_raw_y"] > 0 else 1   # ay=s*y がホーム攻撃方向
            S[per] = s
            rec["periods"][str(per)] = dict(
                s_home_attack=s, gk=gk,
                s_existing_sampled_method=(-1 if statistics.mean(sampled) > 0 else 1),
                sampled_n=len(sampled), frames=len(pf))

        def conv(per, x, y, team="home", cand=-1):
            """cand=-1: 現行 lx=-s*x / cand=+1: 鏡像 lx=+s*x。team基準へは180度回転。"""
            s = S[per]; lx, ay = cand * s * x, s * y
            return (lx, ay) if team == "home" else (-lx, -ay)

        # シュート／コーナー／得点がどちらの端か（GK判定を使わず s を検算）
        ev = [e for e in events if e["tick"] in by_tick]
        for label, sel in (("shots", lambda e: e["eventType"] in SHOT),
                           ("corners", lambda e: bool(e["flags"] & 64) and e["eventType"] in CROSS)):
            rows = []
            for e in ev:
                if not sel(e):
                    continue
                per = frames[by_tick[e["tick"]]]["period"]
                lx, ay = conv(per, e["lat"], e["lon"], e["team"])
                rows.append((e["team"], per, lx, ay))
            rec[label] = dict(
                n=len(rows),
                ay_positive_attacking_half=sum(r[3] > 0 for r in rows),
                ay_median=round(statistics.median([r[3] for r in rows]), 1) if rows else None,
                abs_lx_median=round(statistics.median([abs(r[2]) for r in rows]), 1) if rows else None)
        goals = []
        for i in range(1, len(frames)):
            for team in ("home", "away"):
                if frames[i][team]["goals"] > frames[i - 1][team]["goals"]:
                    per = frames[i]["period"]
                    # 得点登録の直前20フレームでボールが最もゴール端へ寄った位置
                    cand = [conv(per, frames[j]["ballX"] / 100, frames[j]["ballY"] / 100, team)
                            for j in range(max(0, i - 25), i + 1) if frames[j]["period"] == per]
                    best = max(cand, key=lambda c: c[1]) if cand else (None, None)
                    goals.append(dict(team=team, period=per,
                                      minute=round(frames[i]["displayTick"] / 240, 1),
                                      ball_lx=round(best[0], 1), ball_ay=round(best[1], 1),
                                      halfL=halfL))
        rec["goals"] = goals

        # ---- イベント座標(lat/lon) とフレーム座標の符号一致
        # 蹴った瞬間のボール・実行者との距離を、素のまま／x反転／y反転／軸入替で比べる
        d = collections.defaultdict(list)
        for e in ev:
            if e["eventType"] not in SHOT + PASS + CROSS:
                continue
            f = frames[by_tick[e["tick"]]]
            bx, by = f["ballX"] / 100, f["ballY"] / 100
            d["as_is"].append(math.hypot(e["lat"] - bx, e["lon"] - by))
            d["x_flipped"].append(math.hypot(-e["lat"] - bx, e["lon"] - by))
            d["y_flipped"].append(math.hypot(e["lat"] - bx, -e["lon"] - by))
            d["axes_swapped"].append(math.hypot(e["lon"] - bx, e["lat"] - by))
            slot = e["playerSlot"] + (18 if e["team"] == "away" else 0)
            p = next((p for p in f["players"] if p[0] == slot), None)
            if p:
                d["kicker_as_is"].append(math.hypot(e["lat"] - p[3], e["lon"] - p[5]))
                d["kicker_x_flipped"].append(math.hypot(-e["lat"] - p[3], e["lon"] - p[5]))
        rec["event_vs_frame_median_m"] = {k: round(statistics.median(v), 2)
                                          for k, v in d.items()}
        rec["event_n"] = len(d["as_is"])

        # ---- 名指し選手: 試合×ハーフの平均位置（ノジマ基準、現行候補と鏡像）
        named = {}
        for per in (1, 2):
            acc = collections.defaultdict(lambda: [[], [], [], []])
            for f in frames:
                if f["period"] != per:
                    continue
                for p in f["players"]:
                    name = pid2name.get(p[1])
                    if not p[4] or name not in SCREEN or p[2] != noj:
                        continue
                    lx, ay = conv(per, p[3], p[5], noj)
                    a = acc[name]; a[0].append(lx); a[1].append(ay)
                    a[2].append(p[3]); a[3].append(p[5])
            named[str(per)] = {n: dict(lx=mean(a[0]), ay=mean(a[1]), raw_x=mean(a[2]),
                                       raw_y=mean(a[3]), frames=len(a[0]),
                                       lx_positive_share=round(sum(v > 0 for v in a[0]) / len(a[0]), 3))
                               for n, a in acc.items() if len(a[0]) >= 200}
        rec["named"] = named

        # ---- キックオフ布陣（各ハーフ、ボールがセンター付近の最初のフレーム）
        ko = {}
        for per in (1, 2):
            f = next((f for f in frames if f["period"] == per
                      and abs(f["ballX"]) < 300 and abs(f["ballY"]) < 300), None)
            if f is None:
                continue
            rows = []
            for p in f["players"]:
                if not p[4]:
                    continue
                lx, ay = conv(per, p[3], p[5], p[2])
                rows.append(dict(team=p[2], slot=p[0], name=pid2name.get(p[1], ""),
                                 lx=round(lx, 1), ay=round(ay, 1),
                                 raw_x=p[3], raw_y=p[5]))
            ko[str(per)] = dict(display_min=round(f["displayTick"] / 240, 2),
                                ball_raw=[f["ballX"] / 100, f["ballY"] / 100],
                                players=sorted(rows, key=lambda r: (r["team"], r["slot"])))
        rec["kickoff"] = ko

        # ---- スロット並び（両軍、自軍基準の平均 lx。交代で同じスロットに複数人）
        slots = {}
        for team in ("home", "away"):
            acc = collections.defaultdict(lambda: [[], []])
            for f in frames:
                for p in f["players"]:
                    if p[4] and p[2] == team:
                        lx, ay = conv(f["period"], p[3], p[5], team)
                        acc[p[0] % 18][0].append(lx); acc[p[0] % 18][1].append(ay)
            slots[team] = {str(k): dict(lx=mean(v[0]), ay=mean(v[1]), frames=len(v[0]))
                           for k, v in sorted(acc.items()) if len(v[0]) >= 500}
        rec["slots_own_basis"] = slots

        # ---- 身体の向き角の手系: 速く動いた区間の進行方向と angle
        for i in range(0, len(frames) - 4, 7):
            f, g = frames[i], frames[i + 4]
            if f["period"] != g["period"]:
                continue
            gp = {p[0]: p for p in g["players"]}
            for p in f["players"]:
                q = gp.get(p[0])
                if not p[4] or q is None or len(p) < 7 or p[6] > 360:
                    continue
                dx, dy = q[3] - p[3], q[5] - p[5]
                if math.hypot(dx, dy) < 4.0:      # 1秒で4m以上
                    continue
                for key, head in (("sin_cos", math.degrees(math.atan2(dx, dy)) % 360),
                                  ("mirrored", math.degrees(math.atan2(-dx, dy)) % 360)):
                    e = abs((p[6] - head + 180) % 360 - 180)
                    angle_err[key].append(e)
        out["matches"].append(rec)

    out["angle_handedness"] = {
        k: dict(n=len(v), median_err_deg=round(statistics.median(v), 1),
                within30=round(sum(e <= 30 for e in v) / len(v), 3))
        for k, v in angle_err.items() if v}

    # ---- 総合判定: 現行候補で「左の選手が lx+ / 右が lx-」が何単位で成り立つか
    units = []
    for rec in out["matches"]:
        for per, named in rec["named"].items():
            for name, v in named.items():
                side = SCREEN[name][2]
                if side:
                    units.append(dict(date=rec["date"], nojima=rec["nojima"],
                                      period=int(per), name=name, expected=side,
                                      lx=v["lx"], raw_x=v["raw_x"],
                                      ok=(v["lx"] > 0) == (side > 0),
                                      raw_ok=(v["raw_x"] > 0) == (side > 0)))
    out["verdict_units"] = units
    out["verdict"] = dict(
        units=len(units), ok=sum(u["ok"] for u in units),
        raw_x_alone_ok=sum(u["raw_ok"] for u in units),
        by_name={n: dict(units=len([u for u in units if u["name"] == n]),
                         ok=sum(u["ok"] for u in units if u["name"] == n),
                         lx_range=[min(u["lx"] for u in units if u["name"] == n),
                                   max(u["lx"] for u in units if u["name"] == n)])
                 for n in SCREEN if any(u["name"] == n for u in units)},
        failures=[u for u in units if not u["ok"]])
    p = BASE / "coordinate-left-right-audit-2026-12-11.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out["verdict"], ensure_ascii=False, indent=1))
    print("angle", out["angle_handedness"])
    for r in out["matches"]:
        print(r["date"], r["nojima"], "halfW/L", r["halfW"], r["halfL"],
              "s", [r["periods"][k]["s_home_attack"] for k in "12"],
              "GKrawY", [(r["periods"][k]["gk"]["home"]["mean_raw_y"],
                          r["periods"][k]["gk"]["away"]["mean_raw_y"]) for k in "12"],
              "shots", r["shots"], "corners", r["corners"],
              "goals", [(g["team"], g["period"], g["minute"], g["ball_ay"]) for g in r["goals"]],
              "ev", r["event_vs_frame_median_m"], r["event_n"])


if __name__ == "__main__":
    main()
