#!/usr/bin/env python3
"""C-12訂正のための測定（2026-12-15、ユーザー承認「測ってから直す」）。

C-12は「セレッソの得点減少は昨季16得点の選手（Ademiluyi）が今季
使われていないことと結びつく可能性」で、鍵の前提（所属・起用）が
未確認のまま候補の根拠に入っていた。ここでは、こちらのデータで
測れる部分だけを数値で確認する:

1) 2029-09-26 クラシエカップ（セレッソ対ノジマ）の .fmlens から、
   セレッソ側のシュート・xG（シュート単位帰属）・得点を選手別に集計。
2) 同試合の replay JSON の選手一覧と .fmlens のフレーム在場に
   Ademiluyi がいるかどうか（この試合の枠にいたかだけを確認する。
   所属・リーグ起用の確認にはならない）。

昨季・今季のチーム得点や今季スタッツは、登録済みの転記
（teams/cerezo-osaka.md §2・§3、順位表画像No.20の転記）が出所で、
本スクリプトでは作らない。

出力: c12-cerezo-attack-measurement-2026-12-15.json
再実行: python3 c12-cerezo-attack-measurement-2026-12-15.py
"""
import collections, importlib.util, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

DATE = "2029-09-26"
FDIR = BASE / "data/2029-30/fmlens"
PATH = next(p for p in FDIR.glob("*.fmlens") if p.name.startswith(DATE))
REPLAY = json.loads((FDIR / "replay-2029-09-26-cerezo.json").read_text(encoding="utf-8"))
NAMES = {p["id"]: p["name"] for p in REPLAY["players"]}


def main():
    d = D.load(dict(path=PATH, nojima="away", date=DATE), {})
    frames, rows = d["frames"], d["rows"]
    cerezo = d["opp"]  # ノジマが away のためセレッソは home 側
    shots = [r for r in rows if r["team"] == cerezo and r["type"] in M.SHOT_TYPES]
    by_player = collections.defaultdict(lambda: dict(shots=0, xg=0.0, goals=0))
    for r in shots:
        a = by_player[NAMES.get(r["pid"], f"pid{r['pid']}")]
        a["shots"] += 1
        a["xg"] += r.get("_xg") or 0.0
        if r["type"] == 1:
            a["goals"] += 1
    # Ademiluyi の在場確認（この試合の枠だけ）
    roster_names = sorted(NAMES.values())
    adem_in_roster = any("Ademiluyi" in n for n in roster_names)
    adem_pids = [pid for pid, n in NAMES.items() if "Ademiluyi" in n]
    adem_on_frames = 0
    if adem_pids:
        adem_on_frames = sum(1 for f in frames
                             if any(pid in f["_on"] for pid in adem_pids))
    out = dict(
        title="C-12訂正: セレッソの攻撃の測定（2029-09-26カップ対ノジマ戦）",
        date="2026-12-15",
        match=DATE,
        cerezo_team=cerezo,
        cerezo_shots=len(shots),
        cerezo_xg=round(sum(r.get("_xg") or 0.0 for r in shots), 3),
        cerezo_goals=sum(1 for r in shots if r["type"] == 1),
        by_player={k: dict(shots=v["shots"], xg=round(v["xg"], 3), goals=v["goals"])
                   for k, v in sorted(by_player.items(), key=lambda kv: -kv[1]["xg"])},
        ademiluyi_in_match_roster=adem_in_roster,
        ademiluyi_on_frames=adem_on_frames,
        roster_count=len(roster_names))
    (BASE / "c12-cerezo-attack-measurement-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
