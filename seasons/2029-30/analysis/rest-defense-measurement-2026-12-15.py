#!/usr/bin/env python3
"""レストディフェンス測定（2026-12-15、参謀会議室の実施指示・最優先）。

定義は結果を見る前にここで固定した（事前検死＝ルチル視点の穴も末尾に明記）。

辞書定義（football-language.md 2026-12-09ユーザー指示）:
  レストディフェンス = 保持中にボールを失った直後の守備に備え、ボールより
  後方（自陣ゴール側）に残しておく守備の配置。人数と配置で表す。
  ボール後方の人数が、前方に残る相手の人数を下回る状態と分けて書く。

母数（主サンプル）:
- fmlensのある全10試合。ノジマ保持局面（保持表示 _poss の区間）が終わり、
  同一ピリオドで次区間が相手保持になった境界 = 「ボールロスト」。
  ロスト瞬間 = ノジマ保持の最後のフレーム（表示交代の直前フレーム）。
- セットプレー除外: FORMAT §9の除外区間方式（fmlens_metrics.
  setpiece_exclusion_intervals、両チーム分を合併）。ロストフレームが
  除外区間内にあるものは主母数から外し、件数を診断に残す。
- 座標はノジマ基準（ay+ = ノジマの攻撃方向、自陣ゴールは ay=-halfL 側、
  lx+ = ノジマ左）。FORMAT §9-18の既存変換（daytime load()）をそのまま使う。

算定（ロストフレーム）:
- ボール後方人数（主）: ピッチ上のノジマ選手（GKを除く）のうち
  ay_選手 < ay_ボール - 0.5m の人数。ボールとほぼ同ライン（±0.5m以内）は
  後方に数えない（境界の扱い）。GK込み人数も感度として併記。
  感度: 境界 0m / 1.0m でも数え直す。
- 配置の横幅: 後方グループ（GK除く主定義）の lx の最大-最小（2人未満は欠測）。
- 中央レーン人数: 後方グループのうち |lx| <= 9.16m（5レーン定義の中央レーン。
  ハーフスペースは 9.16 < |lx| <= 20.16、ワイドはそれ以外）の人数。
- 相手の前線残留人数: 相手選手（GK除く）のうち、ボールよりノジマゴール側
  （ay_相手 < ay_ボール - 0.5m）にいる人数。= カウンターの受け手候補。
- 差 = ボール後方人数（主） - 相手残留人数。
- 分類: 後方 3人以上 / 2人 / 1人以下。差 +1以上 / 同数 / マイナス。

結果との接続（ロスト後15秒 = 60フレーム、同一ピリオド内）:
- 相手のファイナルサード到達: 窓内のボール位置 ay < -halfL/3 のフレームが
  1つでもあれば到達（ノジマ基準なので相手の攻撃方向は ay 減少側）。
- 相手シュート: 窓内の相手ボールイベント種別1〜5の件数。
- 被xG: シュート単位帰属（fmlens_metrics.assign_shot_xg、load() 済み）の合計。

留保（結果の読みに先に置く）:
- ロストの同定は保持表示の交代に依存する。保持表示には通常0.25秒・少数に
  1〜2秒級の遅れがある（既存Q-066）。4tick/秒の粒度ではロスト瞬間の位置は
  最大で約0.25秒ずれる。境界±0.5mの選手は「同ライン」として後方に数えて
  いないため、境界を動かす感度（0m/1.0m）を併記する。
- 保持表示の交代には、タッチラインを割った・ファウルで止まった等の
  「奪われたのではない喪失」も混ざる（イベント記録では判別不能）。主母数は
  表示交代の全件であり、純粋な奪取だけの部分集合ではない。
- 15秒窓の到達・シュートは、ロスト直後の守備トランジションの結果の近似で、
  セットプレー再開を挟む場合は窓内に再開後のプレーも混ざりうる。
- 既存の未解決項目（F-05等）とは分母を混ぜない。本測定は独立の母数。

出力: rest-defense-measurement-2026-12-15.json（明細+集計）。 .md は手書き。
再実行: python3 rest-defense-measurement-2026-12-15.py
"""
import collections, importlib.util, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}

BOUNDARIES = [0.0, 0.5, 1.0]  # 主は0.5m
MAIN_B = 0.5
WINDOW_FRAMES = 60  # 15秒 x 4fps


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    return round(statistics.median(xs), 2) if xs else None


def behind_counts(frame, nojima, opp, to_nojima, ball):
    """境界ごとに (自軍後方GK除く, 自軍後方GK込み, 相手残留) を返す。"""
    bx, by = ball
    own, opps = [], []
    for p in frame["players"]:
        if not p[4] or not p[1]:
            continue
        lx, ay = to_nojima(frame["period"], p[3], p[5])
        if p[2] == nojima:
            own.append((lx, ay, p[0]))
        elif p[2] == opp:
            opps.append((lx, ay, p[0]))
    gk_slot = M.frame_gk_slot(nojima)
    out = {}
    for b in BOUNDARIES:
        behind = [(lx, ay) for (lx, ay, s) in own if ay < by - b]
        behind_fp = [(lx, ay) for (lx, ay, s) in own if ay < by - b and s != gk_slot]
        stay = sum(1 for (lx, ay, s) in opps if ay < by - b and s != M.frame_gk_slot(opp))
        out[b] = dict(behind_fp=len(behind_fp), behind_all=len(behind), opp_stay=stay,
                      behind_positions=behind_fp)
    return out, own, opps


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
        # セットプレー除外区間（両チーム合併、フレームindex範囲）
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        ivs.sort()
        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)
        # 保持区間
        segs, start = [], 0
        for i in range(1, len(frames) + 1):
            if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                    or frames[i]["period"] != frames[start]["period"]:
                segs.append((start, i - 1)); start = i
        shots_by_idx = collections.defaultdict(float)
        shot_cnt_by_idx = collections.Counter()
        for r in rows:
            if r["team"] == opp and r["type"] in M.SHOT_TYPES:
                shots_by_idx[r["frame_idx"]] += r.get("_xg") or 0.0
                shot_cnt_by_idx[r["frame_idx"]] += 1
        for si, (s, e) in enumerate(segs):
            if frames[s]["_poss"] != nojima:
                continue
            if si + 1 >= len(segs):
                continue
            ns, ne = segs[si + 1]
            if frames[ns]["_poss"] != opp or frames[ns]["period"] != frames[s]["period"]:
                continue
            diag["ロスト全件"] += 1
            if in_excl(e):
                diag["セットプレー除外区間内のロスト（主母数外）"] += 1
                continue
            f = frames[e]
            ball = f["_ball"]
            counts, own, opps = behind_counts(f, nojima, opp, to_nojima, ball)
            main = counts[MAIN_B]
            behind_pos = main["behind_positions"]
            width = (max(lx for lx, ay in behind_pos) - min(lx for lx, ay in behind_pos)) if len(behind_pos) >= 2 else None
            central = sum(1 for lx, ay in behind_pos if abs(lx) <= 9.16)
            # 下流15秒
            w_end = min(e + WINDOW_FRAMES, len(frames) - 1)
            reached = False
            for j in range(e + 1, w_end + 1):
                if frames[j]["period"] != f["period"]:
                    w_end = j - 1; break
                if frames[j]["_ball"][1] < -halfL / 3:
                    reached = True
            xg = sum(v for k, v in shots_by_idx.items() if e < k <= w_end)
            nshots = sum(v for k, v in shot_cnt_by_idx.items() if e < k <= w_end)
            all_rows.append(dict(
                date=date, opponent=info["opponent"], period=f["period"],
                minute=round(f["displayTick"] / 240, 2),
                seg_seconds=round((e - s) / 4, 2),
                ball_lx=round(ball[0], 2), ball_ay=round(ball[1], 2),
                ball_third=("自陣サード" if ball[1] < -halfL / 3 else
                            "ファイナルサード" if ball[1] > halfL / 3 else "ミドルサード"),
                behind=main["behind_fp"], behind_gk=main["behind_all"],
                opp_stay=main["opp_stay"], diff=main["behind_fp"] - main["opp_stay"],
                width=round(width, 2) if width is not None else None,
                central=central,
                sens={str(b): dict(behind=counts[b]["behind_fp"], opp_stay=counts[b]["opp_stay"]) for b in BOUNDARIES},
                reached_ft=reached, opp_shots=nshots, conceded_xg=round(xg, 4)))
    # 集計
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
    sens = {}
    for b in BOUNDARIES:
        key = f"境界{b}m"
        grp = collections.Counter()
        for r in all_rows:
            bb = r["sens"][str(b)]["behind"]
            grp["3人以上" if bb >= 3 else "2人" if bb == 2 else "1人以下"] += 1
        sens[key] = dict(grp)
    out = dict(
        definition="ボールロスト瞬間（保持表示交代の直前フレーム）に、ボールより自陣ゴール側（ay < ボールay - 0.5m）にいるノジマ選手数（GK除く）。中央レーン=|lx|<=9.16m。相手残留=ボールよりノジマゴール側にいる相手選手数（GK除く）。下流はロスト後15秒・同一ピリオド。",
        diag=dict(diag), total_main=len(all_rows),
        overall=agg(all_rows), by_behind=by_behind, by_diff=by_diff, by_third=by_third,
        medians=dict(behind=med([r["behind"] for r in all_rows]),
                     opp_stay=med([r["opp_stay"] for r in all_rows]),
                     diff=med([r["diff"] for r in all_rows]),
                     width=med([r["width"] for r in all_rows if r["width"] is not None]),
                     central=med([r["central"] for r in all_rows])),
        sensitivity=sens, rows=all_rows)
    (BASE / "rest-defense-measurement-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("diag", "total_main", "overall", "by_behind", "by_diff", "by_third", "medians", "sensitivity")}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
