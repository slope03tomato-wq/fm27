#!/usr/bin/env python3
"""対ノジマ戦（2029-11-18 RB大宮戦）の大宮トランジション再集計（Q-1363、2026-12-29）。
定義は前回対戦分（omiya-transition-recount-2026-12-17.py、Q-261）と同一で、日付と出力先だけを差し替えた複製。

大宮戦レポート構成案（prematch-report-plan.md）の作成時宿題1。スライド7・8の材料。
定義（本スクリプトで固定し、レポートではこの定義を明記する）:
- 保持系列は loader の _poss（前方補完済み保持チーム）で切る。period が変わる箇所も系列の境界。
- 攻撃トランジション: 保持が大宮へ切り替わった系列の開始1件。奪回ゾーンは開始フレームの
  ボール位置を大宮の攻撃方向へ直したサード（自陣／ミドル／ファイナル）。
  結果は開始から10秒（40フレーム）以内かつ系列内での、ファイナルサード到達とシュート有無。
- 守備トランジション: 保持が大宮から相手（ノジマ）へ切り替わった系列の開始1件。喪失ゾーンは
  大宮の攻撃方向基準のサード。結果は10秒以内かつ系列内での、ノジマのファイナルサード到達
  （=大宮の自陣サードへの侵入）とノジマのシュート有無。
- セットプレー起因の系列開始（開始フレームが大宮・ノジマいずれかのセットプレー除外区間に
  入るもの）は主表から外し、件数だけ併記する。
出力: omiya-transition-recount-2029-11-18.json
再実行: python3 omiya-transition-recount-2029-11-18.py
"""
import collections, importlib.util, json, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M
spec = importlib.util.spec_from_file_location("trial", BASE / "c07-behind-line-runs-trial-2026-12-15.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
D = T.D
FDIR = BASE / "data/2029-30/fmlens"
date = "2029-11-18"
meta = json.loads((FDIR / "replay-2029-11-18-omiya.json").read_text(encoding="utf-8"))["meta"]
nojima_side = "home" if "Nojima" in meta["home"] or "ノジマ" in meta["home"] else "away"
path = next(p for p in FDIR.glob("*.fmlens") if p.name.startswith(date))
d = D.load(dict(path=path, nojima=nojima_side, date=date), {})
frames, rows = d["frames"], d["rows"]
nojima, omiya, halfL = d["nojima"], d["opp"], d["halfL"]
ivs = []
for t in ("home", "away"):
    ivs += M.setpiece_exclusion_intervals(frames, t, [r for r in rows if r["team"] == t],
                                          per_key="period", poss_key="_poss", idx_key="frame_idx")
def in_sp(i): return any(a <= i <= b for a, b, *_ in ivs)
shots = collections.defaultdict(list)
for r in rows:
    if r["type"] in M.SHOT_TYPES: shots[r["team"]].append(r["frame_idx"])
# 系列の境界
starts = []
for i in range(1, len(frames)):
    if frames[i]["_poss"] != frames[i-1]["_poss"] or frames[i]["period"] != frames[i-1]["period"]:
        if frames[i]["_poss"] in (nojima, omiya):
            starts.append(i)
def third_omiya(i):
    lx, ay = frames[i]["_ball"]  # ノジマ攻撃方向基準。大宮は逆向き
    return M.third_of(-ay, halfL)
def outcome(start, team, want_ft_sign):
    # 系列の終わり
    per = frames[start]["period"]; e = start
    while e + 1 < len(frames) and frames[e+1]["period"] == per and frames[e+1]["_poss"] == team:
        e += 1
    hi = min(e, start + 40)
    ft = False
    for i in range(start, hi + 1):
        lx, ay = frames[i]["_ball"]
        v = ay if want_ft_sign > 0 else -ay
        if v > halfL / 3: ft = True
    shot = any(start <= s <= hi for s in shots[team])
    return ft, shot
atk, dfn, sp_excl = [], [], 0
for s in starts:
    if in_sp(s): sp_excl += 1; continue
    if frames[s]["_poss"] == omiya:
        ft, shot = outcome(s, omiya, -1)
        atk.append(dict(start=s, zone=third_omiya(s), ft10=ft, shot10=shot))
    else:
        ft, shot = outcome(s, nojima, +1)
        dfn.append(dict(start=s, zone=third_omiya(s), opp_ft10=ft, opp_shot10=shot))
def tab(rows_, zkey="zone"):
    out = {}
    for z in ("自陣サード", "ミドルサード", "ファイナルサード"):
        sub = [r for r in rows_ if r[zkey] == z]
        out[z] = len(sub)
    return out
def rate(rows_, key):
    return round(sum(1 for r in rows_ if r[key]) / len(rows_), 4) if rows_ else None
res = dict(
    definition="保持系列の切替を開始とする定義は本ファイル冒頭のとおり。10秒窓・系列内のみ。",
    match=date, opponent=meta["away"] if nojima_side == "home" else meta["home"],
    setpiece_excluded_starts=sp_excl,
    attack_transition=dict(n=len(atk), by_zone=tab(atk),
                           ft_rate_by_zone={z: rate([r for r in atk if r["zone"] == z], "ft10") for z in ("自陣サード", "ミドルサード", "ファイナルサード")},
                           shot_rate=rate(atk, "shot10")),
    defence_transition=dict(n=len(dfn), by_zone=tab(dfn),
                            opp_ft_rate_by_zone={z: rate([r for r in dfn if r["zone"] == z], "opp_ft10") for z in ("自陣サード", "ミドルサード", "ファイナルサード")},
                            opp_shot_rate=rate(dfn, "opp_shot10")),
    rows=dict(attack=atk, defence=dfn))
(BASE / "omiya-transition-recount-2029-11-18.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
