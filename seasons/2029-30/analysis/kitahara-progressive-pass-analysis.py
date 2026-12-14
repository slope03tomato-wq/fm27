#!/usr/bin/env python3
"""Kitaharaのプログレッシブパス分析（戦術担当ノエル、2026-12-09）。

対象: 取得済み .fmlens 9試合、ノジマのみ（比較のFM照合だけ両チーム）。
既存パーサ build_cross_ledger.py を import 再利用する。

判定基準（集計前に固定。「効果的でない」の支持条件）:
  1. 受け手がワイドで孤立（到達レーン=ワイド かつ 最寄り味方>10m、または
     最寄り相手<=5m）する割合が比較対象より高い
  2. 受け手の次行動が後ろ向きパス／喪失に寄る割合が比較対象より高い
  3. 到達ゾーンの入る価値（ゲームモデル2軸表）が低い割合が高い
  4. 受領後15秒以内のシュート率・xG増分が比較対象より低い
  5. 中央喪失回避（H-1禁止条件）に反する喪失（自陣/ミドルサード中央・
     ハーフスペースでの喪失）が比較対象より多い
反証条件: 上記が比較対象と同等以下、または15秒以内シュート/xGが同等以上。

定義:
  完了パス = イベント種別7 かつ flags bit3（スローイン）なし。
    検証: 9試合18チーム分のFM passesCompleted と完全一致。
  パス試行 = 種別7/8/10/11、スローイン除外（FM passes との差は
    18チーム分合計-78本。クロス種別12/13/15/16は含めない）。
  主定義（Wyscout式）: 完了パスで、攻撃方向への前進量が
    始点・終点とも自陣ハーフで30m以上、ハーフを跨いで15m以上、
    ともに相手ハーフで10m以上。
    出典: Wyscout Glossary https://dataglossary.wyscout.com/progressive_pass/
  感度1（FM近似・経験的）: 完了パスで前進量が自陣サード25m以上、
    ミドルサード15m以上、ファイナルサード10m以上。
    FM progressivePasses への近さで選んだ近似であり、FMの公式定義ではない。
  感度2（単純）: 完了パスで前進量がファイナルサード外10m以上、
    ファイナルサード内5m以上。
  感度3（単純）: 完了パスで前進量10m以上。

ゾーン: 5レーン（中央 d<=9.16m、ハーフスペース d<=20.16m、ワイド d>20.16m）
  ×3サード。距離: ショート<15m、ミドル15-30m、ロング>30m。
受領後15秒: 試合時計（displayTick 4tick=1秒）で60tick以内、同一ピリオド、
  保持が相手へ移った時点で打ち切る（喪失フレームまで含む）。
出力: 同フォルダ kitahara-progressive-pass-analysis.json と標準出力の表。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_ATTEMPT_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_IN_BIT = 8


def gain(r):
    return r["eay"] - r["ay"]


def is_completed(r):
    return r["type"] == 7 and not (r["flags"] & THROW_IN_BIT)


def is_attempt(r):
    return r["type"] in PASS_ATTEMPT_TYPES and not (r["flags"] & THROW_IN_BIT)


DEFS = {
    "主定義Wyscout式30/15/10": lambda r: gain(r) >= (30 if r["eay"] <= 0 else 15 if r["ay"] < 0 else 10),
    "感度1 FM近似25/15/10": lambda r: gain(r) >= (10 if r["ay"] > r["halfL"] / 3 else 15 if r["ay"] > -r["halfL"] / 3 else 25),
    "感度2 単純10/5": lambda r: gain(r) >= (5 if r["ay"] > r["halfL"] / 3 else 10),
    "感度3 単純10m": lambda r: gain(r) >= 10,
    "感度4 単純5m": lambda r: gain(r) >= 5,
}


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def zone_value(third, lane):
    """ゲームモデル ゾーン2軸表の入る価値（高/中/低）。"""
    if third == "自陣サード":
        return "低"
    if lane == "ワイド":
        return "中"
    return "高"


def extract_match(match, id2name):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    nojima = match["nojima"]
    opp = "away" if nojima == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        sign = 1 if nojima == "home" else -1
        return sign * lx, sign * ay

    # 出場フレーム数（分換算用）と浦和戦の選手ID学習
    minutes_frames = collections.Counter()
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}
    for f in frames:
        for p in f["players"]:
            if p[4]:
                minutes_frames[p[1]] += 1
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]

    # ボール位置（ノジマ基準）を各フレームに付与
    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)

    # イベントをノジマ基準座標へ（両チーム分。FM照合用に相手も保持）
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == "home" else -1
        lx, ay = B.norm(f["period"], e["lat"], e["lon"])
        lx, ay = sign * lx, sign * ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        rows.append(dict(
            date=match["date"], team=e["team"], type=e["eventType"], flags=e["flags"],
            tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
            period=f["period"], pid=e["playerId"], rid=e["receiverId"],
            lx=lx, ay=ay, elx=elx, eay=eay, halfL=halfL,
            frame_idx=by_tick[e["tick"]],
        ))
    rows.sort(key=lambda r: (r["tick"], r["type"]))

    # ノジマ完了パスへ受領後15秒の結末を付与
    events_by_pid = collections.defaultdict(list)
    for r in rows:
        events_by_pid[r["pid"]].append(r)
    nojima_shots = [r for r in rows if r["team"] == nojima and r["type"] in SHOT_TYPES]
    for r in rows:
        if r["team"] != nojima or not is_completed(r):
            continue
        start_i = by_tick.get(r["comp"], r["frame_idx"])
        sf = frames[start_i]
        # 15秒窓の終端と喪失フレーム
        end_i = start_i
        loss_i = None
        j = start_i
        while j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"] \
                and frames[j + 1]["displayTick"] - sf["displayTick"] <= 60:
            j += 1
            if frames[j]["possession"] == opp:
                loss_i = j
                break
        end_i = loss_i if loss_i is not None else j
        ef = frames[end_i]
        r["loss15"] = loss_i is not None
        if loss_i is not None:
            blx, bay = frames[loss_i]["_ball"]
            r["loss_zone"] = B.zone_of(blx, bay, halfL)
            r["central_loss15"] = (third_of(bay, halfL) in ("自陣サード", "ミドルサード")
                                   and B.lane_of(abs(blx)) in ("中央", "ハーフスペース"))
        else:
            r["loss_zone"] = ""
            r["central_loss15"] = False
        r["xg15"] = max(0.0, ef[nojima]["xg"] - sf[nojima]["xg"])
        r["shot15"] = any(r["comp"] < s["tick"] <= ef["tick"] for s in nojima_shots)
        r["ft15"] = any(frames[k]["_ball"][1] > halfL / 3 for k in range(start_i, end_i + 1))
        r["ft_new15"] = r["eay"] <= halfL / 3 and r["ft15"]
        # 受け手の最寄り相手／味方（受領フレーム）
        recv_pos = None
        opp_d, mate_d = [], []
        for p in sf["players"]:
            if not p[4]:
                continue
            plx, pay = to_nojima(sf["period"], p[3], p[5])
            if p[1] == r["rid"]:
                recv_pos = (plx, pay)
            elif p[2] == opp:
                opp_d.append((plx, pay))
            elif p[1] != r["pid"]:
                mate_d.append((plx, pay))
        base = recv_pos if recv_pos else (r["elx"], r["eay"])
        r["nearest_opp_m"] = min((math.hypot(x - base[0], y - base[1]) for x, y in opp_d), default=None)
        r["nearest_mate_m"] = min((math.hypot(x - base[0], y - base[1]) for x, y in mate_d), default=None)
        # 受け手の次行動（喪失／15秒以内）
        nxt = None
        for s in events_by_pid.get(r["rid"], []):
            if s["tick"] <= r["comp"]:
                continue
            if s["tick"] > ef["tick"]:
                break
            if s["type"] in PASS_ATTEMPT_TYPES + CROSS_TYPES + SHOT_TYPES and not (s["flags"] & THROW_IN_BIT):
                nxt = s
                break
        if nxt is None:
            r["next_action"] = "喪失（受け手の次行動なし）" if r["loss15"] else "保持継続（15秒以内に次行動なし）"
        elif nxt["type"] in CROSS_TYPES:
            r["next_action"] = "クロス"
        elif nxt["type"] in SHOT_TYPES:
            r["next_action"] = "シュート"
        elif nxt["type"] == 24:
            r["next_action"] = "クリア等"
        else:
            g = gain(nxt)
            r["next_action"] = "前向きパス" if g > 2 else "後ろ向きパス" if g < -2 else "横向きパス"
            r["next_completed"] = is_completed(nxt)

    stat = {team: dict(frames[-1][team]) for team in ("home", "away")}
    return rows, stat, minutes_frames, nojima


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def summarize(rs, label):
    """完了パスの集合（主定義で絞った後など）の結末集計。"""
    n = len(rs)
    if not n:
        return dict(label=label, n=0)
    opp_ds = [r["nearest_opp_m"] for r in rs if r["nearest_opp_m"] is not None]
    mate_ds = [r["nearest_mate_m"] for r in rs if r["nearest_mate_m"] is not None]
    wide = [r for r in rs if B.lane_of(abs(r["elx"])) == "ワイド"]
    return dict(
        label=label, n=n,
        end_lane=dict(collections.Counter(B.lane_of(abs(r["elx"])) for r in rs)),
        end_third=dict(collections.Counter(third_of(r["eay"], r["halfL"]) for r in rs)),
        end_value=dict(collections.Counter(
            zone_value(third_of(r["eay"], r["halfL"]), B.lane_of(abs(r["elx"]))) for r in rs)),
        start_third=dict(collections.Counter(third_of(r["ay"], r["halfL"]) for r in rs)),
        dist_class=dict(collections.Counter(
            B.dist_class(math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"])) for r in rs)),
        gain_median_m=round(statistics.median(gain(r) for r in rs), 1),
        nearest_opp_median_m=round(statistics.median(opp_ds), 2) if opp_ds else None,
        nearest_opp_le3_pct=pct(sum(d <= 3 for d in opp_ds), len(opp_ds)),
        nearest_opp_le5_pct=pct(sum(d <= 5 for d in opp_ds), len(opp_ds)),
        nearest_mate_median_m=round(statistics.median(mate_ds), 2) if mate_ds else None,
        wide_end_pct=pct(len(wide), n),
        wide_and_opp_le5_pct=pct(sum(r["nearest_opp_m"] is not None and r["nearest_opp_m"] <= 5 for r in wide), n),
        wide_and_mate_gt10_pct=pct(sum(r["nearest_mate_m"] is not None and r["nearest_mate_m"] > 10 for r in wide), n),
        next_action=dict(collections.Counter(r["next_action"] for r in rs)),
        next_back_or_loss_pct=pct(sum(r["next_action"].startswith(("後ろ向き", "喪失")) for r in rs), n),
        shot15_n=sum(r["shot15"] for r in rs), shot15_pct=pct(sum(r["shot15"] for r in rs), n),
        xg15_sum=round(sum(r["xg15"] for r in rs), 3),
        xg15_per_pass=round(sum(r["xg15"] for r in rs) / n, 4),
        ft15_pct=pct(sum(r["ft15"] for r in rs), n),
        ft_new15_pct=pct(sum(r["ft_new15"] for r in rs), n),
        loss15_n=sum(r["loss15"] for r in rs), loss15_pct=pct(sum(r["loss15"] for r in rs), n),
        central_loss15_n=sum(r["central_loss15"] for r in rs),
        central_loss15_pct=pct(sum(r["central_loss15"] for r in rs), n),
    )


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    all_rows, match_stats = [], []
    minutes_frames = collections.Counter()
    minutes_frames_by_date = {}
    nojima_by_date = {}
    for m in ordered:
        rows, stat, mf, nojima = extract_match(m, id2name)
        all_rows += rows
        minutes_frames.update(mf)
        minutes_frames_by_date[m["date"]] = mf
        nojima_by_date[m["date"]] = nojima
        match_stats.append(dict(date=m["date"], opponent=m["opponent"], nojima=nojima,
                                home=stat["home"], away=stat["away"]))
        print(m["date"], m["opponent"], "events", len(rows))
    for r in all_rows:
        r["player"] = id2name.get(r["pid"], "")
        r["receiver"] = id2name.get(r["rid"], "")
    minutes = {pid: round(fr / 240, 1) for pid, fr in minutes_frames.items()}

    # --- FM照合（両チーム、18チーム分） ---
    calib = {}
    for name, fn in DEFS.items():
        errs = []
        for ms in match_stats:
            for team in ("home", "away"):
                n = sum(1 for r in all_rows if r["date"] == ms["date"] and r["team"] == team
                        and is_completed(r) and fn(r))
                errs.append(n - ms[team]["progressivePasses"])
        calib[name] = dict(total=sum(errs) + sum(ms[t]["progressivePasses"] for ms in match_stats for t in ("home", "away")),
                           fm_total=sum(ms[t]["progressivePasses"] for ms in match_stats for t in ("home", "away")),
                           diff=sum(errs), mae=round(sum(abs(e) for e in errs) / len(errs), 2), errs=errs)
    completed_err = [sum(1 for r in all_rows if r["date"] == ms["date"] and r["team"] == team and is_completed(r))
                     - ms[team]["passesCompleted"] for ms in match_stats for team in ("home", "away")]
    attempt_err = [sum(1 for r in all_rows if r["date"] == ms["date"] and r["team"] == team and is_attempt(r))
                   - ms[team]["passes"] for ms in match_stats for team in ("home", "away")]

    # --- ノジマのみ ---
    nojima_rows = [r for r in all_rows if r["team"] == nojima_by_date[r["date"]]]
    completed = [r for r in nojima_rows if is_completed(r)]
    attempts = [r for r in nojima_rows if is_attempt(r)]
    main_fn = DEFS["主定義Wyscout式30/15/10"]

    def player_rows(name):
        return [r for r in completed if r["player"].endswith(name)]

    back_names = ["Kitahara", "Shimabukuro", "Tsutsui", "Sokołowska", "Barreiros", "Iwasaki"]
    players = {}
    for name in back_names:
        rs = player_rows(name)
        att = [r for r in attempts if r["player"].endswith(name)]
        pid = rs[0]["pid"] if rs else None
        prog = [r for r in rs if main_fn(r)]
        players[name] = dict(
            minutes=minutes.get(pid), attempts=len(att), completed=len(rs),
            completion_pct=pct(len(rs), len(att)),
            progressive_main=len(prog),
            progressive_per90=round(len(prog) / minutes[pid] * 90, 2) if pid and minutes.get(pid) else None,
            progressive_rate_of_completed_pct=pct(len(prog), len(rs)),
            by_def={d: sum(1 for r in rs if fn(r)) for d, fn in DEFS.items()},
            crosses=sum(1 for r in nojima_rows if r["player"].endswith(name) and r["type"] in CROSS_TYPES),
            prog_summary=summarize(prog, name),
            nonprog_summary=summarize([r for r in rs if not main_fn(r)], name + " 非プログレッシブ"),
            receivers=dict(collections.Counter(r["receiver"] or "未同定" for r in prog).most_common()),
            zone_transition=dict(collections.Counter(
                f"{B.zone_of(r['lx'], r['ay'], r['halfL'])}→{B.zone_of(r['elx'], r['eay'], r['halfL'])}"
                for r in prog).most_common(12)),
        )

    kit = [r for r in completed if r["player"].endswith("Kitahara")]
    kit_prog = [r for r in kit if main_fn(r)]
    team_prog = [r for r in completed if main_fn(r)]
    others_prog = [r for r in team_prog if not r["player"].endswith("Kitahara")]
    back_prog = [r for r in team_prog if any(r["player"].endswith(n) for n in back_names[1:])]

    # 定義感度（Kitahara / Shimabukuro / チーム、結末つき）
    sensitivity = {}
    for dname, fn in DEFS.items():
        sensitivity[dname] = dict(
            kitahara=summarize([r for r in kit if fn(r)], "Kitahara"),
            shimabukuro=summarize([r for r in player_rows("Shimabukuro") if fn(r)], "Shimabukuro"),
            team=summarize([r for r in completed if fn(r)], "チーム"),
        )

    # プログレッシブ試行の完了率（試行の軌跡終点で判定、主定義）
    attempt_prog = {}
    for name in back_names + ["チーム"]:
        att = attempts if name == "チーム" else [r for r in attempts if r["player"].endswith(name)]
        pa = [r for r in att if main_fn(r)]
        attempt_prog[name] = dict(attempts=len(att), progressive_attempts=len(pa),
                                  progressive_completed=sum(1 for r in pa if is_completed(r)),
                                  progressive_completion_pct=pct(sum(1 for r in pa if is_completed(r)), len(pa)))

    out = dict(
        scope=dict(matches=len(match_stats), dates=[ms["date"] for ms in match_stats],
                   nojima_completed_passes=len(completed), nojima_attempts=len(attempts),
                   fm_nojima_progressive=sum(ms[ms["nojima"]]["progressivePasses"] for ms in match_stats)),
        calibration=dict(completed_err=completed_err, attempt_err=attempt_err, definitions=calib),
        players=players,
        comparisons=dict(
            kitahara_prog=summarize(kit_prog, "Kitahara"),
            shimabukuro_prog=summarize([r for r in player_rows("Shimabukuro") if main_fn(r)], "Shimabukuro"),
            other_back_prog=summarize(back_prog, "他の後方選手(Shimabukuro/Tsutsui/Sokołowska/Barreiros/Iwasaki)"),
            team_prog=summarize(team_prog, "チーム全体"),
            team_excl_kitahara_prog=summarize(others_prog, "Kitahara以外のチーム"),
            kitahara_nonprog=summarize([r for r in kit if not main_fn(r)], "Kitahara非プログレッシブ"),
            kitahara_all_completed=summarize(kit, "Kitahara全完了パス"),
        ),
        sensitivity=sensitivity,
        attempt_progressive=attempt_prog,
        kitahara_by_match=[dict(date=d,
                                completed=sum(1 for r in kit if r["date"] == d),
                                progressive=sum(1 for r in kit_prog if r["date"] == d))
                           for d in sorted(set(r["date"] for r in kit))],
        pre_urawa_8=dict(
            kitahara_progressive=sum(1 for r in kit_prog if r["date"] != "2029-10-24"),
            kitahara_minutes=round(sum(mf[kit[0]["pid"]] for d, mf in minutes_frames_by_date.items()
                                       if d != "2029-10-24") / 240, 1) if kit else None,
            shimabukuro_progressive=sum(1 for r in player_rows("Shimabukuro")
                                        if main_fn(r) and r["date"] != "2029-10-24"),
        ),
        kitahara_prog_by_receiver={name: summarize([r for r in kit_prog if (r["receiver"] or "未同定") == name], name)
                                   for name in sorted(set(r["receiver"] or "未同定" for r in kit_prog))},
        kitahara_prog_by_end_lane={lane: summarize([r for r in kit_prog if B.lane_of(abs(r["elx"])) == lane], lane)
                                   for lane in ("ワイド", "ハーフスペース", "中央")},
        kitahara_prog_by_end_third={th: summarize([r for r in kit_prog if third_of(r["eay"], r["halfL"]) == th], th)
                                    for th in ("自陣サード", "ミドルサード", "ファイナルサード")},
        shimabukuro_prog_by_receiver={name: summarize(
            [r for r in player_rows("Shimabukuro") if main_fn(r) and (r["receiver"] or "未同定") == name], name)
            for name in sorted(set(r["receiver"] or "未同定" for r in player_rows("Shimabukuro") if main_fn(r)))},
    )
    (BASE / "kitahara-progressive-pass-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
