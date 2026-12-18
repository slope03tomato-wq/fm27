#!/usr/bin/env python3
"""C-06/C-23/C-24共通測定の実施（Q-301）: ロスト後の進み方をフレーム側で計算する。

設計は c06-c23-c24-common-measurement-design-2026-12-18.md（Q-300で固定）。
母数・除外・座標は rest-defense-measurement-2026-12-15.py（ノジマ側）と
c06-rest-defense-mirror-2026-12-15.py（相手側）の正本と同一の機械を使い、
両方向のロストを1本で数える。既存明細とは混ぜない別レイヤー。

物差し:
 1. 到達秒数: ロスト後15秒窓で奪った側がファイナルサードへ最初に入るまでの秒数（到達件のみ中央値、到達率併記）
 2. 5秒時点の人数回復: ロスト+5秒のフレームでロスト側FPのうちボールより自陣ゴール側（+0.5m）にいる人数と、ロスト瞬間からの差。5秒以内に保持が戻った件は打ち切りとして別掲
 3. 最初の前進速度: ロスト後2秒間（戻しがあればそこまで）のボールの攻撃方向移動量÷時間（m/s）

検証ゲート: 再検出件数が既存束（ノジマ側880件／相手側891件）と一致すること。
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
         if p.name[:10] in MATCH_INFO}  # C-06と同じ10試合

FPS = 4
WIN = 60          # 15秒
REC = 20          # 5秒
FWD = 8           # 2秒
B = 0.5           # 後方判定の余裕（C-06主境界）


def med(xs):
    return round(statistics.median(xs), 2) if xs else None


def behind_fp(frame, team, to_nojima, ball_ay, direction):
    """team のFPのうち、ボールより自陣ゴール側（direction: ノジマ=-1側が自陣…下記）にいる人数。
    direction=+1: そのチームの自陣ゴールは ay+ 側（相手）→ ay > ball+B が後方
    direction=-1: 自陣ゴールは ay- 側（ノジマ）→ ay < ball-B が後方"""
    gk = M.frame_gk_slot(team)
    n = 0
    for p in frame["players"]:
        if not p[4] or not p[1] or p[2] != team or p[0] == gk:
            continue
        lx, ay = to_nojima(frame["period"], p[3], p[5])
        if direction == 1 and ay > ball_ay + B:
            n += 1
        elif direction == -1 and ay < ball_ay - B:
            n += 1
    return n


def main():
    id2name = {}
    rows = []  # loser: 'nojima' or 'opp'
    diag = collections.Counter()
    for date in sorted(PATHS):
        info = MATCH_INFO[date]
        d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), id2name)
        frames, erows = d["frames"], d["rows"]
        nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
        to_nojima = d["to_nojima"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in erows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        ivs.sort()

        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)

        segs, start = [], 0
        for i in range(1, len(frames) + 1):
            if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                    or frames[i]["period"] != frames[start]["period"]:
                segs.append((start, i - 1)); start = i
        for si, (s, e) in enumerate(segs):
            loser_team = frames[s]["_poss"]
            if loser_team not in (nojima, opp) or si + 1 >= len(segs):
                continue
            ns, ne = segs[si + 1]
            gainer_team = frames[ns]["_poss"]
            if gainer_team not in (nojima, opp) or gainer_team == loser_team:
                continue
            if frames[ns]["period"] != frames[s]["period"]:
                continue
            loser = "nojima" if loser_team == nojima else "opp"
            diag[f"ロスト全件-{loser}"] += 1
            if in_excl(e):
                diag[f"除外-{loser}"] += 1
                continue
            f = frames[e]
            ball = f["_ball"]
            # 奪った側の攻撃方向: ノジマは ay+、相手は ay-
            gdir = 1 if gainer_team == nojima else -1
            # ロスト側の自陣方向: ノジマは ay-、相手は ay+
            ldir = -gdir
            # 1. 到達秒数
            reach_sec = None
            w_end = min(e + WIN, len(frames) - 1)
            for j in range(e + 1, w_end + 1):
                if frames[j]["period"] != f["period"]:
                    break
                ay = frames[j]["_ball"][1]
                if (gdir == 1 and ay > halfL / 3) or (gdir == -1 and ay < -halfL / 3):
                    reach_sec = (j - e) / FPS
                    break
            # 保持が戻る最初のフレーム
            regain = None
            for j in range(e + 1, min(e + WIN, len(frames) - 1) + 1):
                if frames[j]["period"] != f["period"]:
                    break
                if frames[j]["_poss"] == loser_team:
                    regain = j - e
                    break
            # 2. 5秒時点の人数回復
            behind0 = behind_fp(f, loser_team, to_nojima, ball[1], ldir)
            rec_val, rec_diff, rec_censored = None, None, False
            if regain is not None and regain <= REC:
                rec_censored = True
            elif e + REC < len(frames) and frames[e + REC]["period"] == f["period"]:
                f5 = frames[e + REC]
                rec_val = behind_fp(f5, loser_team, to_nojima, f5["_ball"][1], ldir)
                rec_diff = rec_val - behind0
            # 3. 最初の前進速度
            fend = FWD if regain is None else min(FWD, regain)
            fend = min(fend, len(frames) - 1 - e)
            if fend > 0 and frames[e + fend]["period"] == f["period"]:
                disp = (frames[e + fend]["_ball"][1] - ball[1]) * gdir
                speed = disp / (fend / FPS)
            else:
                speed = None
            rows.append(dict(
                date=date, opponent=info["opponent"], loser=loser,
                period=f["period"], minute=round(f["displayTick"] / 240, 2),
                seg_seconds=round((e - s) / FPS, 2),
                ball_lx=round(ball[0], 2), ball_ay=round(ball[1], 2),
                middle_third=abs(ball[1]) <= halfL / 3,
                halfspace=9.16 < abs(ball[0]) <= 20.16,
                reach_sec=reach_sec, reached=reach_sec is not None,
                regain_frames=regain,
                behind_at_loss=behind0, recovery5=rec_val, recovery5_diff=rec_diff,
                recovery_censored=rec_censored, fwd_speed=round(speed, 2) if speed is not None else None))
    gate = dict(nojima_losses=sum(1 for r in rows if r["loser"] == "nojima"),
                opp_losses=sum(1 for r in rows if r["loser"] == "opp"),
                expected=dict(nojima=880, opp=891))
    gate["pass"] = (gate["nojima_losses"] == 880 and gate["opp_losses"] == 891)

    def agg(sel):
        g = [r for r in rows if sel(r)]
        reached = [r["reach_sec"] for r in g if r["reached"]]
        rec = [r for r in g if r["recovery5"] is not None]
        spd = [r["fwd_speed"] for r in g if r["fwd_speed"] is not None]
        return dict(
            n=len(g),
            reached_n=len(reached), reached_pct=round(100 * len(reached) / len(g), 1) if g else None,
            reach_sec_median=med(reached),
            recovery5_median=med([r["recovery5"] for r in rec]),
            recovery5_diff_median=med([r["recovery5_diff"] for r in rec]),
            recovery_censored=sum(1 for r in g if r["recovery_censored"]),
            fwd_speed_median=med(spd))

    summary = dict(
        overall={k: agg(lambda r, k=k: r["loser"] == k) for k in ("nojima", "opp")},
        long_possession={k: agg(lambda r, k=k: r["loser"] == k and r["seg_seconds"] > 29.75)
                         for k in ("nojima", "opp")},
        middle_halfspace={k: agg(lambda r, k=k: r["loser"] == k and r["middle_third"] and r["halfspace"])
                          for k in ("nojima", "opp")},
    )
    out = dict(design="c06-c23-c24-common-measurement-design-2026-12-18.md",
               gate=gate, diag=dict(diag), summary=summary, rows=rows)
    (BASE / "c06-c23-c24-progress-measurement-2026-12-18.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("GATE:", gate)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
