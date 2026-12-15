#!/usr/bin/env python3
"""C-06訂正のための測定（2026-12-15、ユーザー承認「測ってから直す」）。

レストディフェンス測定（rest-defense-measurement-2026-12-15.py）の
相手側の鏡像。自チーム側と同じ定義・同じ物差しで、相手のロストを数える。

定義（自チーム側の正本と同一。主語だけを相手へ入れ替えたもの）:
- 母数: fmlensのある全10試合（現象スキャンの10試合。千葉戦10-31は
  自チーム側の母数に含まれていないため、鏡像も同じ10試合に揃える）。
  相手保持局面が終わり、同一ピリオドで次区間がノジマ保持になった境界
  = 相手の「ボールロスト」。ロスト瞬間 = 相手保持の最後のフレーム。
- セットプレー除外: FORMAT §9の除外区間方式（両チーム分を合併）。
  ロストフレームが除外区間内にあるものは主母数から外す。
- 座標はノジマ基準（ay+ = ノジマの攻撃方向）。相手の攻撃方向は ay 減少側で、
  相手の自陣ゴールは ay=+halfL 側。
- ボール後方人数（主）: ロスト瞬間に、ボールより相手の自陣ゴール側
  （ay > ay_ボール + 0.5m）にいる相手選手数（GK除く）。境界感度 0m/1.0m。
  GK込みも併記。
- 配置の横幅・中央レーン人数: 後方グループ（GK除く）について自チーム側と
  同じ（横幅 = lx の最大-最小、中央 = |lx| <= 9.16m）。
- ノジマの前線残留人数: ボールより相手ゴール側（ay > ay_ボール + 0.5m）に
  いるノジマ選手数（GK除く）。= ノジマのカウンター受け手候補。
- 差 = 相手のボール後方人数 − ノジマ前線残留人数。
- ロスト位置のサードは「ロストした側（相手）から見たサード」で表す:
  相手の自陣サード = ay > halfL/3、相手のファイナルサード = ay < -halfL/3。
- 結果との接続（ロスト後15秒 = 60フレーム、同一ピリオド内）:
  (a) ノジマがファイナルサード（ay > halfL/3）へ到達したか、
  (b) ノジマのシュート本数、(c) ノジマの得たxG（シュート単位帰属）。

留保は自チーム側報告書 §6 と同じ（保持表示の遅れ、「奪われたのではない
喪失」の混入、15秒窓の混ざり、自陣サードの到達率は定義上の当然）。

出力: c06-rest-defense-mirror-2026-12-15.json（明細+集計）。
再実行: python3 c06-rest-defense-mirror-2026-12-15.py
"""
import collections, importlib.util, json, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))
         if p.name[:10] in MATCH_INFO}  # 自チーム側と同じ10試合

BOUNDARIES = [0.0, 0.5, 1.0]
MAIN_B = 0.5
WINDOW_FRAMES = 60


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    return round(statistics.median(xs), 2) if xs else None


def behind_counts(frame, nojima, opp, to_nojima, ball):
    """相手視点: 後方 = ay > ball_ay + b（相手の自陣ゴール側）。"""
    bx, by = ball
    own, opps = [], []  # own=相手チーム, opps=ノジマ
    for p in frame["players"]:
        if not p[4] or not p[1]:
            continue
        lx, ay = to_nojima(frame["period"], p[3], p[5])
        if p[2] == opp:
            own.append((lx, ay, p[0]))
        elif p[2] == nojima:
            opps.append((lx, ay, p[0]))
    gk_opp = M.frame_gk_slot(opp)
    gk_noj = M.frame_gk_slot(nojima)
    out = {}
    for b in BOUNDARIES:
        behind = [(lx, ay) for (lx, ay, s) in own if ay > by + b]
        behind_fp = [(lx, ay) for (lx, ay, s) in own if ay > by + b and s != gk_opp]
        stay = sum(1 for (lx, ay, s) in opps if ay > by + b and s != gk_noj)
        out[b] = dict(behind_fp=len(behind_fp), behind_all=len(behind),
                      opp_stay=stay, behind_positions=behind_fp)
    return out


def main():
    id2name = {}
    all_rows = []
    diag = collections.Counter()
    for date in sorted(PATHS):
        info = MATCH_INFO[date]
        d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), id2name)
        frames, rows = d["frames"], d["rows"]
        nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
        to_nojima = d["to_nojima"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        ivs.sort()
        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)
        segs, start = [], 0
        for i in range(1, len(frames) + 1):
            if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                    or frames[i]["period"] != frames[start]["period"]:
                segs.append((start, i - 1)); start = i
        shots_by_idx = collections.defaultdict(float)
        shot_cnt_by_idx = collections.Counter()
        for r in rows:
            if r["team"] == nojima and r["type"] in M.SHOT_TYPES:
                shots_by_idx[r["frame_idx"]] += r.get("_xg") or 0.0
                shot_cnt_by_idx[r["frame_idx"]] += 1
        for si, (s, e) in enumerate(segs):
            if frames[s]["_poss"] != opp:
                continue
            if si + 1 >= len(segs):
                continue
            ns, ne = segs[si + 1]
            if frames[ns]["_poss"] != nojima or frames[ns]["period"] != frames[s]["period"]:
                continue
            diag["相手ロスト全件"] += 1
            if in_excl(e):
                diag["セットプレー除外区間内のロスト（主母数外）"] += 1
                continue
            f = frames[e]
            ball = f["_ball"]
            counts = behind_counts(f, nojima, opp, to_nojima, ball)
            main = counts[MAIN_B]
            behind_pos = main["behind_positions"]
            width = (max(lx for lx, ay in behind_pos) - min(lx for lx, ay in behind_pos)) if len(behind_pos) >= 2 else None
            central = sum(1 for lx, ay in behind_pos if abs(lx) <= 9.16)
            w_end = min(e + WINDOW_FRAMES, len(frames) - 1)
            reached = False
            for j in range(e + 1, w_end + 1):
                if frames[j]["period"] != f["period"]:
                    w_end = j - 1; break
                if frames[j]["_ball"][1] > halfL / 3:
                    reached = True
            xg = sum(v for k, v in shots_by_idx.items() if e < k <= w_end)
            nshots = sum(v for k, v in shot_cnt_by_idx.items() if e < k <= w_end)
            # サードはロストした側（相手）から見た呼び方
            third = ("自陣サード" if ball[1] > halfL / 3 else
                     "ファイナルサード" if ball[1] < -halfL / 3 else "ミドルサード")
            all_rows.append(dict(
                date=date, opponent=info["opponent"], period=f["period"],
                minute=round(f["displayTick"] / 240, 2),
                seg_seconds=round((e - s) / 4, 2),
                ball_lx=round(ball[0], 2), ball_ay=round(ball[1], 2),
                ball_third=third,
                behind=main["behind_fp"], behind_gk=main["behind_all"],
                opp_stay=main["opp_stay"], diff=main["behind_fp"] - main["opp_stay"],
                width=round(width, 2) if width is not None else None,
                central=central,
                sens={str(b): dict(behind=counts[b]["behind_fp"], opp_stay=counts[b]["opp_stay"]) for b in BOUNDARIES},
                reached_ft=reached, opp_shots=nshots, conceded_xg=round(xg, 4)))
    def agg(rows):
        n = len(rows)
        return dict(n=n,
                    reached_ft=sum(r["reached_ft"] for r in rows),
                    reached_pct=pct(sum(r["reached_ft"] for r in rows), n),
                    with_shot=sum(1 for r in rows if r["opp_shots"] > 0),
                    shot_pct=pct(sum(1 for r in rows if r["opp_shots"] > 0), n),
                    total_shots=sum(r["opp_shots"] for r in rows),
                    total_xg=round(sum(r["conceded_xg"] for r in rows), 3),
                    xg_per_loss=round(sum(r["conceded_xg"] for r in rows) / n, 4) if n else None)
    by_behind = {}
    for k, sel in [("3人以上", lambda r: r["behind"] >= 3), ("2人", lambda r: r["behind"] == 2),
                   ("1人以下", lambda r: r["behind"] <= 1)]:
        by_behind[k] = agg([r for r in all_rows if sel(r)])
    by_diff = {}
    for k, sel in [("+1以上", lambda r: r["diff"] >= 1), ("同数", lambda r: r["diff"] == 0),
                   ("マイナス", lambda r: r["diff"] < 0)]:
        by_diff[k] = agg([r for r in all_rows if sel(r)])
    by_third = {t: agg([r for r in all_rows if r["ball_third"] == t])
                for t in ("自陣サード", "ミドルサード", "ファイナルサード")}
    # 差×サードの層別（自チーム側 §7 の「次の候補」に対応する読み直しを両側へ）
    by_diff_third = {}
    for t in ("自陣サード", "ミドルサード", "ファイナルサード"):
        by_diff_third[t] = {k: agg([r for r in all_rows if r["ball_third"] == t and sel(r)])
                            for k, sel in [("+1以上", lambda r: r["diff"] >= 1),
                                           ("同数", lambda r: r["diff"] == 0),
                                           ("マイナス", lambda r: r["diff"] < 0)]}
    by_match = {}
    for date in sorted({r["date"] for r in all_rows}):
        by_match[date] = agg([r for r in all_rows if r["date"] == date])
    sens = {}
    for b in BOUNDARIES:
        grp = collections.Counter()
        for r in all_rows:
            bb = r["sens"][str(b)]["behind"]
            grp["3人以上" if bb >= 3 else "2人" if bb == 2 else "1人以下"] += 1
        sens[f"境界{b}m"] = dict(grp)
    out = dict(
        definition=("相手のボールロスト瞬間（保持表示交代の直前フレーム）に、ボールより相手の"
                    "自陣ゴール側（ay > ボールay + 0.5m）にいる相手選手数（GK除く）。"
                    "ノジマ前線残留=ボールより相手ゴール側にいるノジマ選手数（GK除く）。"
                    "下流はロスト後15秒・同一ピリオドのノジマの到達/シュート/xG。"
                    "自チーム側 rest-defense-measurement-2026-12-15 と同一定義・同試合集合。"),
        diag=dict(diag), total_main=len(all_rows),
        overall=agg(all_rows), by_behind=by_behind, by_diff=by_diff, by_third=by_third,
        by_diff_third=by_diff_third, by_match=by_match,
        medians=dict(behind=med([r["behind"] for r in all_rows]),
                     opp_stay=med([r["opp_stay"] for r in all_rows]),
                     diff=med([r["diff"] for r in all_rows]),
                     width=med([r["width"] for r in all_rows if r["width"] is not None]),
                     central=med([r["central"] for r in all_rows])),
        sensitivity=sens, rows=all_rows)
    (BASE / "c06-rest-defense-mirror-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("diag", "total_main", "overall", "by_behind", "by_diff", "by_third", "medians", "sensitivity")}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
