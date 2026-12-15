#!/usr/bin/env python3
"""C-03測定: 相手の交代直後5分の窓を全11試合で測る。

C-03は千葉戦1試合の観察（62:14の2枚替え直後5分で千葉の8局面中6局面が
ファイナルサード到達）をもとにした候補。全11試合で同じ定義で測り、
交代直後の窓・交代直前の窓・それ以外の時間帯（基準）を比べる。

定義（既存の物差し。新規の物差しは作らない）:
- 局面 = オープンプレー保持局面（セットプレー除外は除外区間方式）。
  土台は千葉戦 postmatch-verification.py と同一（t20-opponent-contrast
  の頭部を内部参照し、Match／View／LP／除外区間関数をそのまま使う）。
- 交代の窓 = 相手選手がフレームに初めて現れた時刻（先発は試合開始から
  いる選手）。±0.6分以内の投入は1回の交代機会にまとめる
  （substitutions-canonical-2026-12-11.json の検出手順と同一で、
  同ファイルの相手の窓の件数と突き合わせて検算する）。
- 窓の効果 = 窓の開始から5分以内に始まる相手局面について、
  ファイナルサード到達（局面中にボールの ay が halfL/3 を超える）・
  シュート・xG を数える。対照は (a) 窓の直前5分に始まる局面、
  (b) どの窓の直後5分にも入らない局面（基準）。
- ハーフタイム交代（後半開始フレームで初めて現れる選手）の窓は
  halftime フラグを付けて分けて読む。
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head, "t20-opponent-contrast(head)", "exec"), G)
LP, Match, View = G["LP"], G["Match"], G["View"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
SHOT = G["SHOT"]

FMLENS = BASE / "data" / "2029-30" / "fmlens"
MATCHES = [
    ("2029-08-26", "2029-08-26-Nojima_Stella_Sagamihara-vs-AC_Nagano_Parceiro-3-0_14_mhiq.fmlens", "home", "AC長野パルセイロ・レディース"),
    ("2029-09-01", "2029-09-01-Albirex_Niigata-vs-Nojima_Stella_Sagamihara-0-2_13_doir.fmlens", "away", "アルビレックス新潟レディース"),
    ("2029-09-16", "2029-09-16-Nojima_Stella_Sagamihara-vs-Nippon_TV_Tokyo_Beleza-0-0_12_82da.fmlens", "home", "日テレ・東京ヴェルディベレーザ"),
    ("2029-09-22", "2029-09-22-Nojima_Stella_Sagamihara-vs-RB_Omiya_Ardija-0-0.fmlens", "home", "RB大宮アルディージャWOMEN"),
    ("2029-09-26", "2029-09-26-Cerezo_Osaka_Yanmar-vs-Nojima_Stella_Sagamihara-1-4_11_wjyw.fmlens", "away", "セレッソ大阪ヤンマーレディース"),
    ("2029-10-07", "2029-10-07-Nojima_Stella_Sagamihara-vs-Chifure_AS_Elfen_Saitama-1-0_10_naf3.fmlens", "home", "ちふれASエルフェン埼玉"),
    ("2029-10-13", "2029-10-13-Nojima_Stella_Sagamihara-vs-JEF_United_Chiba-1-1_9_7fz8.fmlens", "home", "ジェフユナイテッド市原・千葉レディース"),
    ("2029-10-20", "2029-10-20-_______________-vs-____________-3-1_8_pzu9.fmlens", "away", "日テレ・東京ヴェルディベレーザ"),
    ("2029-10-24", "2029-10-24-nojima-vs-urawa-1-0.fmlens", "home", "三菱重工浦和レッズレディース"),
    ("2029-10-27", "2029-10-27-Mynavi_Sendai_Ladies-vs-Nojima_Stella-1-2.fmlens", "away", "マイナビ仙台レディース"),
    ("2029-10-31", "2029-10-31-Nojima_Stella_Sagamihara-vs-JEF_United_Chiba-1-2.fmlens", "home", "ジェフユナイテッド市原・千葉レディース"),
]

canon = json.loads((BASE / "substitutions-canonical-2026-12-11.json").read_text(encoding="utf-8"))


def clock(dt):
    s = int(round(dt / 4))
    return f"{s // 60}:{s % 60:02d}"


def agg(rows):
    n = len(rows)
    return dict(phases=n,
                ft=sum(r["reached_ft"] for r in rows),
                ft_rate=round(sum(r["reached_ft"] for r in rows) / n, 3) if n else None,
                shots=sum(r["shots"] for r in rows),
                xg=round(sum(r["xg"] for r in rows), 4),
                xg_per_phase=round(sum(r["xg"] for r in rows) / n, 4) if n else None)


def main():
    all_windows, per_match = [], []
    pooled_post, pooled_pre, pooled_base = [], [], []
    pooled_post_noht, pooled_pre_noht = [], []
    for date, fname, nojima, opp_name in MATCHES:
        M = Match(dict(date=date, path=str(FMLENS / fname), opponent=opp_name,
                       nojima=nojima, score=""))
        F, opp = M.frames, M.opp
        V = View(M, opp)
        halfL = F[-1]["halfL"] or 50.325
        tev = M.team_events(opp)
        iv = setpiece_exclusion_intervals(F, opp, tev)
        phases = []
        for a, b in LP.seq_indices(F, opp):
            sp = apply_setpiece_split(a, b, iv)
            ob = sp["open_b"]
            if ob < a:
                continue
            reached = any(V.ball(F[j])[1] > halfL / 3 for j in range(a, ob + 1))
            sh = [e for e in M.events if e["team"] == opp and a <= e["_i"] <= ob
                  and e["eventType"] in SHOT]
            phases.append(dict(start_dt=F[a]["dt"], clock=clock(F[a]["dt"]),
                               reached_ft=bool(reached), shots=len(sh),
                               xg=round(sum(e.get("_xg", 0.0) for e in sh), 4)))
        # 交代の窓（フレーム初出。先発は dt<=4）
        first_seen = {}
        for rf in M.raw:
            for p in rf["players"]:
                if p[4] and p[2] == opp:
                    first_seen.setdefault(p[1], rf["displayTick"])
        first_p2 = min((rf["displayTick"] for rf in M.raw if rf["period"] == 2), default=None)
        entries = sorted(dt for dt in first_seen.values() if dt > 4)
        windows = []
        for dt in entries:
            if windows and dt - windows[-1][-1] <= 144:   # ±0.6分を1機会に
                windows[-1].append(dt)
            else:
                windows.append([dt])
        win_rows = []
        post_idx, pre_idx = set(), set()
        for w in windows:
            w0 = w[0]
            post = [r for r in phases if 0 <= r["start_dt"] - w0 <= 1200]
            pre = [r for r in phases if -1200 <= r["start_dt"] - w0 < 0]
            post_idx.update(id(r) for r in post)
            pre_idx.update(id(r) for r in pre)
            wr = dict(date=date, opponent=opp_name, clock=clock(w0),
                      minute=round(w0 / 240, 1), n_players=len(w),
                      halftime=bool(first_p2 is not None and w0 == first_p2),
                      post=agg(post), pre=agg(pre))
            win_rows.append(wr)
            all_windows.append(wr)
            pooled_post.extend(post)
            pooled_pre.extend(pre)
            if not wr["halftime"]:
                pooled_post_noht.extend(post)
                pooled_pre_noht.extend(pre)
        base = [r for r in phases if id(r) not in post_idx]
        pooled_base.extend(base)
        # 正本（交代明細）との検算: 相手の窓の件数
        canon_n = None
        cm = canon["matches"].get(date)
        if cm:
            for tname, tdata in cm["teams"].items():
                if tname != "ノジマ":
                    canon_n = len(tdata.get("windows", []))
        per_match.append(dict(date=date, opponent=opp_name,
                              opp_phases=len(phases), windows=win_rows,
                              windows_detected=len(win_rows),
                              windows_canonical=canon_n,
                              baseline=agg(base)))
        print(f"{date} {opp_name}: phases={len(phases)} windows={len(win_rows)} "
              f"(canonical={canon_n})", flush=True)
    out = dict(
        title="C-03測定: 相手の交代直後5分の窓（全11試合）",
        date="2026-12-15",
        definition=("局面=オープンプレー保持局面（セットプレー除外区間方式）。"
                    "窓=相手選手のフレーム初出を±0.6分でまとめた交代機会。"
                    "post=窓開始から5分以内に始まる相手局面、pre=直前5分、"
                    "baseline=どの窓の直後5分にも入らない相手局面。"),
        pooled=dict(post=agg(pooled_post), pre=agg(pooled_pre),
                    baseline=agg(pooled_base),
                    post_excl_halftime=agg(pooled_post_noht),
                    pre_excl_halftime=agg(pooled_pre_noht),
                    windows_total=len(all_windows),
                    windows_halftime=sum(w["halftime"] for w in all_windows)),
        windows=all_windows,
        per_match=per_match,
    )
    (BASE / "c03-opponent-sub-window-measurement-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out["pooled"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
