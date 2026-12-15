#!/usr/bin/env python3
"""セレッソ戦 試合後の実況噛み合わせ図（保持・非保持）を作る。

replay JSON の実測フレームから、最も長い保持セグメントと非保持
セグメントの中央tickを選び、両チーム全員を実測配置で描く。
座標はノジマの攻撃フレーム（期間ごとの実測の攻撃方向で回転）へ
変換し、render_pitch_figure の 105x68 空間へ等比で写す。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(BASE, "assets"))
sys.path.insert(0, os.path.join(BASE, "clips-library"))
from presentation import render_pitch_figure  # noqa: E402
import segment_match as SM  # noqa: E402

PATH = os.path.join(BASE, "data/2029-30/fmlens/replay-2029-11-03-cerezo.json")
OUTDIR = os.path.join(HERE, "postmatch-visuals")
os.makedirs(OUTDIR, exist_ok=True)
SIGN_HOME = {1: -1, 2: 1}


def main():
    d = json.load(open(PATH))
    fr = d["frames"]
    halfL, halfW = d["meta"]["halfL"], d["meta"]["halfW"]
    players = d["players"]
    per_idxs = {1: [], 2: []}
    for i in range(len(fr["dt"])):
        if fr["per"][i] in (1, 2):
            per_idxs[fr["per"][i]].append(i)

    picks = {}
    for phase, key, zones in (("保持", "possession", ("ディフェンシブサード", "ミドルサード")),
                              ("非保持", "block", ("ミドルサード", "ディフェンシブサード"))):
        best = None
        for per in (1, 2):
            _, rows = SM.main(PATH, per, focus="home")
            for r in rows:
                if (r["phase"] == phase and r["start_zone"] in zones
                        and (best is None or r["duration_s"] > best[0]["duration_s"])):
                    best = (r, per)
        r, per = best
        # セグメント内で選手の広がり（最近傍距離の合計）が最大のフレームを選ぶ
        idxs = per_idxs[per]
        best_k, best_score = None, -1
        for k in range(r["start_tick_in_period"], r["end_tick_in_period"] + 1, 8):
            gi = idxs[k]
            pts = [fr["pos"][gi][j] for j in range(len(fr["idx"][gi]))]
            score = 0.0
            for a in range(len(pts)):
                dmin = min(((pts[a][0] - pts[b][0]) ** 2 +
                            (pts[a][1] - pts[b][1]) ** 2) ** 0.5
                           for b in range(len(pts)) if b != a)
                score += dmin
            if score > best_score:
                best_score, best_k = score, k
        picks[key] = (r, per, idxs[best_k])
        print(key, r["clip_id"], "period", per, "clock", r["start_clock"],
              "-", r["end_clock"], "dur", r["duration_s"], "frame_tick", best_k)

    for key, (r, per, gi) in picks.items():
        s = SIGN_HOME[per]
        idxs = fr["idx"][gi]
        plist = []
        for k, pidx in enumerate(idxs):
            p = players[pidx]
            x, y = fr["pos"][gi][k]
            prog = s * y / 100.0
            lx = s * x / 100.0
            fx = (prog + halfL) / (2 * halfL) * 105
            fy = (lx + halfW) / (2 * halfW) * 68
            team = "gk" if p["isGK"] else ("nojima" if p["team"] == "home"
                                            else "opponent")
            label = p["name"].split()[-1].replace("ł", "l").replace("Ł", "L")
            plist.append({"name": label, "number": p["number"],
                          "team": team, "pos": (fx, fy)})
        bx, by = fr["ball"][gi][0], fr["ball"][gi][1]
        ball = ((s * by / 100.0 + halfL) / (2 * halfL) * 105,
                (s * bx / 100.0 + halfW) / (2 * halfW) * 68)
        if key == "possession":
            title = "保持（実況）: ノジマが握り、セレッソがブロックを敷いた配置"
            notes = ()
            fname = "matchup-possession-actual.png"
        else:
            title = "非保持（実況）: ノジマのブロックの配置"
            notes = ()
            fname = "matchup-block-actual.png"
        img = render_pitch_figure(title, players=plist, ball=ball,
                                  attack_label="ノジマ攻撃 →", notes=notes)
        out = os.path.join(OUTDIR, fname)
        img.convert("RGB").save(out)
        print("saved", out)


if __name__ == "__main__":
    main()
