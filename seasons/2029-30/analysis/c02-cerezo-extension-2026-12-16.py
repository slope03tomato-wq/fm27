#!/usr/bin/env python3
"""C-02 次条件の測定 (Q-239): セレッソ戦 (2029-11-03、Kitahara不在) で
GK配球の受け手・30〜40m帯・斜め配球を、T-12段階3と同一定義で数える。

定義は t12-jef-stage3-2026-12-15.py と同一 (母数=保持局面の最初のイベントが
GKパスだった局面のGK配球、軌跡あり)。段階3の正本束は書き換えず、本ファイルは
セレッソ戦1試合分だけを同じ物差しで追加計測する。
受け手名は同試合の replay JSON の players (id→name) を使う。
斜め配球 = 30〜40m帯 かつ lat>=20m (C-02測定スクリプトの操作化と同一)。
"""
import bisect, collections, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]


def band_of(d):
    return "30m未満" if d < 30 else "30〜40m" if d < 40 else "40〜50m" if d < 50 else "50m以上"


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)
        self.orient = dict(B.ORIENT)
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.ticks = [f["tick"] for f in self.frames]
        self.halfL = self.frames[-1]["halfL"]
        self.sign = 1 if self.noj == "home" else -1
        for e in self.events:
            e["_i"] = self.by_tick.get(e["tick"])
        self.events = [e for e in self.events if e["_i"] is not None]
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}

    def conv(self, period, x, y, team):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        s = self.sign * (1 if team == self.noj else -1)
        return s * lx, s * ay


def population_keys(M, team):
    pop, firsts = set(), set()
    for a, b in M.seqs[team]:
        fa, fb = M.frames[a], M.frames[b]
        ev = [e for e in M.events if e["team"] == team and fa["tick"] <= e["tick"] <= fb["tick"]]
        if not ev:
            continue
        e = min(ev, key=lambda e: e["tick"])
        firsts.add(e["eventIndex"])
        if (e["eventType"] in FM.PASS_TYPES and e["traj"]
                and e["playerSlot"] == FM.event_gk_slot):
            pop.add(e["eventIndex"])
    return pop, firsts


def main():
    m = [x for x in B.collect_matches() if x["date"] == "2029-11-03"][0]
    # collect_matches の名前ベース判定は日本語ファイル名で反転するため、replay JSON の
    # meta (home=ノジマ) で明示上書きする (2026-12-16 初回実行で反転を検出・訂正)。
    m = dict(m, nojima="home", opponent="セレッソ大阪")
    replay = json.loads((BASE / "data/2029-30/fmlens/replay-2029-11-03-cerezo.json")
                        .read_text(encoding="utf-8"))
    id2name = {p["id"]: p["name"] for p in replay["players"]}
    home_names = {p["name"] for p in replay["players"] if p["team"] == "home"}
    M = Match(m)
    rows = []
    for team, side in ((M.noj, "ノジマ"), (M.opp, "相手")):
        pop, firsts = population_keys(M, team)
        for e in M.events:
            if e["team"] != team or e["playerSlot"] != FM.event_gk_slot:
                continue
            if e["eventIndex"] not in pop or not e["traj"]:
                continue
            f = M.frames[e["_i"]]
            (x1, y1), (x2, y2) = e["traj"][0], e["traj"][-1]
            dist = math.hypot(x2 - x1, y2 - y1)
            slx, say = M.conv(f["per"], x1, y1, team)
            elx, eay = M.conv(f["per"], x2, y2, team)
            pid = None if e["receiverSlot"] == 255 else e["receiverId"]
            rows.append(dict(side=side, minute=round(f["dt"] / 240, 1),
                             dist=round(dist, 2), band=band_of(dist),
                             lat=round(abs(elx - slx), 2),
                             end_lx=round(elx, 2),
                             receiver=id2name.get(pid) if pid else None))
    nj = [r for r in rows if r["side"] == "ノジマ"]
    op = [r for r in rows if r["side"] == "相手"]
    for r in nj:
        r["diag"] = r["band"] == "30〜40m" and r["lat"] >= 20
        r["diag_side"] = ("左" if r["end_lx"] > 0 else "右") if r["diag"] else None
    out = dict(
        title="C-02 次条件の測定: セレッソ戦 (2029-11-03) のGK配球",
        date="2026-12-16",
        definition=("母数・帯・斜め配球の定義は t12-jef-stage3 / c02-gk-distribution-receiver と同一。"
                    "Kitaharaは欠場 (左SBは Nonoka Nagao)。"),
        kitahara_in_roster="Shuka Kitahara" in home_names,
        nagao_in_roster="Nonoka Nagao" in home_names,
        nojima=dict(n=len(nj), bands=dict(collections.Counter(r["band"] for r in nj)),
                    receivers=dict(collections.Counter(r["receiver"] for r in nj)),
                    nagao_receptions=sum(1 for r in nj if r["receiver"] == "Nonoka Nagao"),
                    diag=[r for r in nj if r["diag"]]),
        opponent=dict(n=len(op), bands=dict(collections.Counter(r["band"] for r in op))),
        rows=rows,
    )
    (BASE / "c02-cerezo-extension-2026-12-16.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("kitahara_in_roster", "nagao_in_roster", "nojima", "opponent")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
