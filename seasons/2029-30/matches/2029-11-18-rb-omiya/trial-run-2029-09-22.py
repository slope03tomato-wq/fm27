#!/usr/bin/env python3
"""Q-1269試し実行ハーネス: 大宮戦試合後検証の入力経路の検証だけを行う。

目的は「既存試合データで回せる範囲」の確認であり、検証判定はしない。
前回対戦（2029-09-22 ノジマ vs RB大宮、0-0）の .fmlens を、仙台戦
postmatch-verification.py と同じ土台（t20-opponent-contrast 冒頭部の
Match／パーサー）で読み込み、フレーム・イベントの基本量だけを出す。
大宮戦（2029-11-18）の本番スクリプト postmatch-verification.py は
postmatch-verification-procedure.md の仕様で別途実装する（本ハーネスは
その代替ではない）。
"""
import collections, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parents[1]                      # files/
sys.path.insert(0, str(BASE))

_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep, "opponent-contrast の区切りが見つからない"
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head, "t20-opponent-contrast(head)", "exec"), G)
Match, B = G["Match"], G["B"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]

FMLENS = BASE / "data/2029-30/fmlens/2029-09-22-Nojima_Stella_Sagamihara-vs-RB_Omiya_Ardija-0-0.fmlens"


def main():
    m = dict(date="2029-09-22", path=str(FMLENS), opponent="RB大宮アルディージャ",
             nojima="home", score="0-0")
    M = Match(m)
    out = {"match": {"date": m["date"], "opponent": m["opponent"], "nojima": M.noj,
                     "fmlens": str(FMLENS), "halfL": M.frames[-1]["halfL"]},
           "frames": len(M.frames),
           "periods": sorted({f["period"] for f in M.raw}),
           "events_total": len(M.events)}
    for team, label in ((M.noj, "ノジマ"), (M.opp, "RB大宮")):
        ev = M.team_events(team)
        shots = [e for e in ev if e["eventType"] in SHOT]
        out[label] = {
            "events": len(ev),
            "passes": sum(1 for e in ev if e["eventType"] in PASS),
            "crosses": sum(1 for e in ev if e["eventType"] in CROSS),
            "shots": len(shots),
            "goals": sum(1 for e in shots if e["eventType"] == 1),
            "xg_sum_event_attr": (round(sum(e.get("_xg", 0.0) for e in shots), 3)
                                  if any("_xg" in e for e in shots) else None),
        }
    out["check"] = ("既知の結果 0-0 と得点数が一致するか: "
                    + ("一致" if out["ノジマ"]["goals"] == 0 and out["RB大宮"]["goals"] == 0 else "不一致（要確認）"))
    out_dir = HERE / "test-run-2029-09-22"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "trial-facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
