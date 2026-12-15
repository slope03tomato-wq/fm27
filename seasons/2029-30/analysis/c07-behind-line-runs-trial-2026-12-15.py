#!/usr/bin/env python3
"""C-07訂正のための試行集計（2026-12-15、ユーザー承認「測ってから直す」）。

裏抜けランは測定条件が固定済み（behind-line-runs-measurement-conditions-
2026-12-15.md）だが集計は0件だった。条件文書 §8 の手順どおり、まず
仙台戦（2029-10-27）だけで試行集計する。全試合への展開は、数件の
2D目視照合を経てから（今回は行わない。座標推移での照合に留める）。

条件（条件文書のまま）:
- ライン主基準: オフサイドライン = 相手のうち相手ゴールに2番目に近い
  選手（GK含む）の縦位置、そのフレームで判定。
  感度基準: 最終フィールド選手ライン（GK除く最も後方の相手選手）。
- 開始: (1) ラインより手前に1.0m以上 (2) 相手ゴール方向の速度成分が
  閾値以上 (3) 直前1秒間ライン背後にいない。
- 到達: 開始から3秒以内にラインを越える。未達も別に数える。
- ランの同一性: 背後に入ったままは1ラン。到達後に手前へ1.0m以上
  戻ったら終わり。
- 供給の分類: 窓（開始〜到達または+3秒、到達後2秒まで）内の自チームの
  パス/クロスで (a) 本人宛て (b) 別選手宛て (c) 供給なし、
  宛先が読み取れないものは「宛先不明」。
- 除外: セットプレー除外区間の中で開始したランは数えない。
  保持者は対象外。GKは対象外。

速度成分の操作化（留保として明記）: 条件文書は「fmlensの speed と
angle から成分を出す」とするが、angle は身体の向きであり移動方向では
ない。そのため速度成分は、既存の t04 の物差しと同じく、位置の変位から
出す（0.5秒窓 = 2フレーム先との差 ÷ 0.5秒、相手ゴール方向成分）。
閾値は主2.5m/s、感度2.0/3.0m/s。

出力: c07-behind-line-runs-trial-2026-12-15.json
再実行: python3 c07-behind-line-runs-trial-2026-12-15.py
"""
import collections, importlib.util, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

DATE = "2029-10-27"
INFO = {"date": DATE, "nojima": "away", "opponent": "マイナビ仙台レディース"}
FDIR = BASE / "data/2029-30/fmlens"
PATH = next(p for p in FDIR.glob("*.fmlens") if p.name.startswith(DATE))
REPLAY = json.loads((FDIR / "replay-2029-10-27-sendai.json").read_text(encoding="utf-8"))
NAMES = {p["id"]: p["name"] for p in REPLAY["players"]}

PASS_TYPES = M.PASS_TYPES + M.CROSS_TYPES
THRESHOLDS = (2.0, 2.5, 3.0)
MAIN_TH = 2.5
WIN = 12          # 到達窓 3秒 = 12フレーム
AFTER = 8         # 到達後 2秒 = 8フレーム
VEL_LAG = 2       # 速度の変位窓 0.5秒 = 2フレーム


def run_trial(frames, rows, nojima, opp, halfL, to_nojima, in_excl, th, line_kind):
    teams = {nojima: +1, opp: -1}  # 攻撃方向（ay の符号）
    # フレームごとに選手位置（pid -> (lx, ay, slot, team)）を前計算
    pos = []
    lines = {nojima: [], opp: []}  # 各チームが攻撃するときの相手ライン
    for f in frames:
        pp = {}
        for p in f["players"]:
            if not p[4] or not p[1]:
                continue
            lx, ay = to_nojima(f["period"], p[3], p[5])
            pp[p[1]] = (lx, ay, p[0], p[2])
        pos.append(pp)
        for atk, dfn in ((nojima, opp), (opp, nojima)):
            days = sorted((ay for (lx, ay, s, t) in pp.values() if t == dfn),
                          reverse=(atk == nojima))
            # atk==nojima: 相手ゴールは +ay 側 → 大きい順。atk==opp: 小さい順にしたいので
            # sorted(reverse=True) の末尾側を使う。ここでは「ゴールに近い順」のリストにする
            if atk == nojima:
                near = days  # 大きい順 = ゴールに近い順
            else:
                near = sorted((ay for (lx, ay, s, t) in pp.values() if t == dfn))
            if line_kind == "offside":
                lines[atk].append(near[1] if len(near) >= 2 else None)
            else:
                gk = M.frame_gk_slot(dfn)
                fp = [ay for (lx, ay, s, t) in pp.values() if t == dfn and s != gk]
                if atk == nojima:
                    lines[atk].append(max(fp) if fp else None)
                else:
                    lines[atk].append(min(fp) if fp else None)
    holder = []
    for f in frames:
        hs = f.get("holderSlot")
        pid = None
        if hs is not None:
            for p in f["players"]:
                if p[0] == hs and p[4] and p[1]:
                    pid = p[1]
        holder.append(pid)
    events_by_team = collections.defaultdict(list)
    for r in rows:
        if r["type"] in PASS_TYPES:
            events_by_team[r["team"]].append(r)

    runs = []
    state = {}  # (team, pid) -> dict(start, achieved, achieved_i, period)
    n = len(frames)
    for i, f in enumerate(frames):
        pp = pos[i]
        for (team, s) in teams.items():
            line = lines[team][i]
            if line is None:
                continue
            gk = M.frame_gk_slot(team)
            for pid, (lx, ay, slot, t) in pp.items():
                if t != team or slot == gk:
                    continue
                key = (team, pid)
                rel = (line - ay) * s  # + = ライン手前（自軍側）、- = 背後
                st = state.get(key)
                if st is not None and st["period"] != f["period"]:
                    runs.append(st); state.pop(key, None); st = None
                if st is None:
                    # 開始条件
                    if rel < 1.0 or in_excl(i) or holder[i] == pid:
                        continue
                    # 直前1秒ライン背後にいない
                    ok = True
                    for j in range(max(0, i - 4), i):
                        pj = pos[j].get(pid)
                        lj = lines[team][j]
                        if pj is None or lj is None or (lj - pj[1]) * s < 0:
                            ok = False; break
                    if not ok or i + VEL_LAG >= n:
                        continue
                    pn = pos[i + VEL_LAG].get(pid)
                    if pn is None:
                        continue
                    vel = s * (pn[1] - ay) / (VEL_LAG * 0.25)
                    if vel < th:
                        continue
                    state[key] = dict(team=team, pid=pid, start=i, period=f["period"],
                                      achieved=False, achieved_i=None,
                                      start_minute=round(f["displayTick"] / 240, 2),
                                      start_rel=round(rel, 2), start_vel=round(vel, 2))
                elif not st["achieved"]:
                    if rel < 0:
                        st["achieved"] = True; st["achieved_i"] = i
                    elif i - st["start"] > WIN:
                        runs.append(st); state.pop(key, None)
                else:
                    if rel >= 1.0:
                        runs.append(st); state.pop(key, None)
    for st in state.values():
        runs.append(st)
    # 供給分類とオフサイド位置フラグ
    for st in runs:
        team = st["team"]
        end = (st["achieved_i"] + AFTER) if st["achieved"] else st["start"] + WIN
        evs = [r for r in events_by_team[team]
               if st["start"] <= r["frame_idx"] <= end]
        if any(r.get("rid") == st["pid"] for r in evs):
            st["supply"] = "a_本人宛て"
        elif any(r.get("rid") not in (None, 0) for r in evs):
            st["supply"] = "b_別選手宛て"
        elif evs:
            st["supply"] = "宛先不明"
        else:
            st["supply"] = "c_供給なし"
        st["offside_pos"] = None
        if st["achieved"]:
            fr = frames[st["achieved_i"]]
            pp = pos[st["achieved_i"]].get(st["pid"])
            if pp is not None:
                ball_ay = fr["_ball"][1]
                st["offside_pos"] = bool((pp[1] - ball_ay) * teams[team] > 0)
        st["name"] = NAMES.get(st["pid"], f"pid{st['pid']}")
        st["side"] = "ノジマ" if team == nojima else "相手"
        st.pop("pid")
    return runs


def summarize(runs):
    out = {}
    for side in ("ノジマ", "相手"):
        rs = [r for r in runs if r["side"] == side]
        ach = [r for r in rs if r["achieved"]]
        out[side] = dict(
            starts=len(rs), achieved=len(ach), unachieved=len(rs) - len(ach),
            achieved_rate=round(len(ach) / len(rs), 3) if rs else None,
            supply=dict(collections.Counter(r["supply"] for r in rs)),
            supply_achieved=dict(collections.Counter(r["supply"] for r in ach)),
            offside_pos_achieved=sum(1 for r in ach if r["offside_pos"]))
    return out


def main():
    d = D.load(dict(path=PATH, nojima=INFO["nojima"], date=DATE), {})
    frames, rows = d["frames"], d["rows"]
    nojima, opp, halfL, to_nojima = d["nojima"], d["opp"], d["halfL"], d["to_nojima"]
    ivs = []
    for t in ("home", "away"):
        ivs += M.setpiece_exclusion_intervals(
            frames, t, [r for r in rows if r["team"] == t],
            per_key="period", poss_key="_poss", idx_key="frame_idx")
    ivs.sort()
    def in_excl(i):
        return any(a <= i <= b for a, b, *_ in ivs)
    sens = {}
    main_runs = None
    for lk in ("offside", "lastfp"):
        for th in THRESHOLDS:
            runs = run_trial(frames, rows, nojima, opp, halfL, to_nojima, in_excl, th, lk)
            key = f"{lk}_{th}"
            sens[key] = summarize(runs)
            if lk == "offside" and th == MAIN_TH:
                main_runs = runs
    out = dict(
        title="C-07訂正: 裏抜けランの試行集計（仙台戦2029-10-27のみ）",
        date="2026-12-15",
        definition=("条件文書 behind-line-runs-measurement-conditions-2026-12-15.md のまま。"
                    "主基準=オフサイドライン（GK含む後方2人目）、開始=手前1.0m以上+"
                    "ゴール方向速度成分2.5m/s以上+直前1秒背後にいない、到達=3秒以内に"
                    "ライン越え。速度成分は位置変位（0.5秒窓）から算出（angleは身体の"
                    "向きのため）。セットプレー除外区間内の開始は数えない。"),
        main_key="offside_2.5",
        sensitivity=sens,
        main_summary=sens["offside_2.5"],
        main_runs=sorted(main_runs, key=lambda r: (r["start_minute"], r["side"])))
    (BASE / "c07-behind-line-runs-trial-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(sens, ensure_ascii=False, indent=1))
    print("main runs:", len(main_runs))

if __name__ == "__main__":
    main()
