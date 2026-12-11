#!/usr/bin/env python3
"""fm27日中2026-12-11 第3巡: スロット番号の全スクリプト監査＋第2巡2本の機械検算。

1) 静的監査: files/配下の全.py（サブフォルダ含む）から playerSlot/receiverSlot/
   holderSlot/gk_slot・gk_own等のGKスロット定数/(0,18)判定/+18変換/slot数値比較を
   機械的に抽出し、イベント側・フレーム側・変換の3種に分類する。分類表は手で
   確認した対応表（CLASSIFY）に照合し、対応表に無い新規ヒットが出たら落とす
   （監査の網羅性チェック）。
2) 実データ確認: ホーム1試合・アウェイ1試合を再パースし、イベント側スロットの
   範囲、フレーム側スロットの範囲、holderSlotの範囲、GK本人IDの一致を確認する。
3) 第2巡検算: daytime-t12-t16 / daytime-t17-t19-f05 のJSON明細から主表を数え直し、
   信頼区間（Wilson）・1試合抜き・ベレーザ除外・しきい値感度・分母の産物チェックを足す。
共有シートは触らない。出力: daytime-slot-audit-scrutiny-2026-12-11.json
"""
import collections, json, math, pathlib, re, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
OUT = {}

# ---------- 共通 ----------
def wilson(k, n, z=1.96):
    if not n: return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h) * 100, 1), round(min(1, c + h) * 100, 1)]

def rate(rows, hit):
    n = len(rows); k = sum(1 for r in rows if hit(r))
    return dict(n=n, k=k, pct=round(100 * k / n, 1) if n else None, wilson95=wilson(k, n))

def med(v):
    v = [x for x in v if x is not None]
    return round(st.median(v), 2) if v else None

# ---------- 1) 静的監査 ----------
PATTERNS = {
    "event_playerSlot": re.compile(r"playerSlot"),
    "event_receiverSlot": re.compile(r"receiverSlot"),
    "holderSlot": re.compile(r"holderSlot"),
    "gk_const_def": re.compile(r"(gk_slot|gk_own|gk_opp|gk_def|gk_d|gk_a)\w*\s*=\s*(0|18) if"),
    "gk_pair_0_18": re.compile(r"in \(0, 18\)|not in \(0, 18\)"),
    "plus18": re.compile(r"\+\s*\(?18 if|\+18 if"),
    "slot_numeric_cmp": re.compile(r'(\["slot"\]|[^_a-z]slot|p\[0\])\s*[=!<>]=?\s*(0|18|17|35|36)\b'),
}
# 手で確認済みの分類（ファイル単位。理由はMD本文）。新規ファイルがヒットしたら未分類として出す。
EVENT_GLOBAL_BUG = {  # イベント側に通し番号18を当てた誤り
    "new-phenomena-scan-2026-12-10.py", "2d-gate-execution-2026-12-10.py",
    "nightly-2d-recheck-2026-12-10.py"}
EVENT_CORRECT_ZERO = {  # イベント側 slot==0 でGK（正しい）
    "press-and-corner-analysis.py", "nightly-gates-t04-t09-2026-12-10.py",
    "metric-definition-audit-2026-12-11.py", "daytime-t12-t16-2026-12-11.py"}
CONVERSION_OK = {  # イベント→フレームへ +18 変換してから使う（正しい向き）
    "data/2029-30/cross-ledger/build_cross_ledger.py",
    "data/2029-30/angle-ledger/build_cross_ledger.py",
    "press-and-corner-analysis.py", "daytime-f15-t18-2026-12-11.py",
    "matches/2029-10-24-urawa/fmlens-unaggregated-analysis.py"}
FRAME_GLOBAL_OK = {  # フレーム側（p[0]由来）に 0/18（正しい）
    "long-possession-analysis.py", "t07-entry-receiver-analysis-2026-12-10.py",
    "t07-open-play-recount-2026-12-10.py", "t20-box-entry-method-2026-12-10.py",
    "t20-hypothesis-c-denominator-2026-12-10.py", "t20-209-nontransition-2026-12-11.py",
    "t20-cross-conditions-f13-subs-2026-12-11.py", "t20-opponent-contrast-2026-12-11.py",
    "t20-hypothesis-e-reasons-2026-12-11.py", "t20-post-entry-dynamics-2026-12-11.py",
    "block-exit-and-left-cross-far-post-analysis-2026-12-09.py",
    "nightly-gates-t04-t09-2026-12-10.py", "downstream-t09-t04-f13-2026-12-11.py",
    "daytime-t10-t11-2026-12-11.py", "daytime-t12-t16-2026-12-11.py",
    "data/2029-30/cross-ledger/build_cross_ledger.py",
    "data/2029-30/angle-ledger/build_cross_ledger.py",
    "matches/2029-10-24-urawa/fmlens-unaggregated-analysis.py",
    "press-and-corner-analysis.py"}

def static_audit():
    files = sorted(p for p in BASE.rglob("*.py") if "__pycache__" not in str(p)
                   and p.name != pathlib.Path(__file__).name)
    hits = collections.defaultdict(list)
    for p in files:
        rel = str(p.relative_to(BASE))
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for name, pat in PATTERNS.items():
                if pat.search(line):
                    hits[name].append(dict(file=rel, line=i, text=line.strip()[:160]))
    # GK定数の定義ファイルが分類表で尽きているか
    gk_files = {h["file"] for h in hits["gk_const_def"]}
    known = EVENT_GLOBAL_BUG | FRAME_GLOBAL_OK | {"daytime-t12-t16-2026-12-11.py"}
    pair_files = {h["file"] for h in hits["gk_pair_0_18"]}
    plus_files = {h["file"] for h in hits["plus18"]}
    ev_files = {h["file"] for h in hits["event_playerSlot"] + hits["event_receiverSlot"]}
    return dict(
        py_files_scanned=len(files),
        hit_counts={k: len(v) for k, v in hits.items()},
        gk_const_files=sorted(gk_files),
        gk_const_unclassified=sorted(gk_files - known),
        pair_0_18_files=sorted(pair_files),
        pair_unclassified=sorted(pair_files - FRAME_GLOBAL_OK),
        plus18_files=sorted(plus_files),
        plus18_unclassified=sorted(plus_files - CONVERSION_OK),
        event_slot_files=sorted(ev_files),
        holder_files=sorted({h["file"] for h in hits["holderSlot"]}),
        hits={k: v for k, v in hits.items() if k != "slot_numeric_cmp"},
        slot_numeric_cmp_files=sorted({h["file"] for h in hits["slot_numeric_cmp"]}),
    )

# ---------- 2) 実データ確認（ホーム1・アウェイ1） ----------
def empirical():
    import build_cross_ledger as B
    res = {}
    for m in B.collect_matches():
        if m["date"] not in ("2029-10-24", "2029-10-20"):  # 浦和(ホーム)/ベレーザ(アウェイ)
            continue
        frames, events = B.parse(m["path"])
        evs = events if isinstance(events, list) else [
            e for v in events.values() for e in (v if isinstance(v, list) else [v])]
        fr = [f for f in frames if f["period"] < 3]
        def rng(vals):
            vals = sorted(set(vals)); return dict(min=min(vals), max=max(vals), n=len(vals)) if vals else None
        d = dict(nojima=m["nojima"], opponent=m["opponent"], events=len(evs))
        for t in ("home", "away"):
            d[f"event_playerSlot_{t}"] = rng(e["playerSlot"] for e in evs if e["team"] == t)
            d[f"event_receiverSlot_{t}_excl255"] = rng(
                e["receiverSlot"] for e in evs if e["team"] == t and e["receiverSlot"] != 255)
            d[f"frame_slot_{t}"] = rng(p[0] for f in fr[::50] for p in f["players"] if p[2] == t)
            d[f"event_slot0_pids_{t}"] = sorted({e["playerId"] for e in evs
                                                 if e["team"] == t and e["playerSlot"] == 0})
            gk_frame = 0 if t == "home" else 18
            d[f"frame_gk{gk_frame}_pids_{t}"] = sorted({p[1] for f in fr for p in f["players"]
                                                        if p[0] == gk_frame and p[1]})
        d["holderSlot"] = rng(f["holderSlot"] for f in fr if f["holderSlot"] is not None)
        # holderSlotがフレーム通し番号か: 保持チームとスロット帯の一致率
        ok = tot = 0
        for f in fr:
            h, poss = f["holderSlot"], f["possession"]
            if h is None or not poss: continue
            tot += 1; ok += (h < 18) == (poss == "home")
        d["holder_band_matches_possession"] = dict(ok=ok, total=tot, pct=round(100*ok/tot, 2))
        res[m["date"]] = d
    return res

# ---------- 3a) T-12 / T-16 検算 ----------
def scrutiny_a():
    a = json.loads((BASE / "daytime-t12-t16-2026-12-11.json").read_text(encoding="utf-8"))
    R = a["T-12（旧U-12）"]["rows"]; S = a["T-16（旧U-16）"]["rows"]
    o = {}
    long = [r for r in R if r["long30"]]; short = [r for r in R if not r["long30"]]
    o["t12_recount"] = dict(
        n=len(R), long=len(long), short=len(short),
        long_shots=sum(r["shots"] for r in long), short_shots=sum(r["shots"] for r in short),
        short_shot_seqs=sum(1 for r in short if r["shots"]),
        long_shot_rate=rate(long, lambda r: r["shots"] > 0),
        short_shot_rate=rate(short, lambda r: r["shots"] > 0),
        defended=sum(1 for r in R if r["defended"]),
        away=sum(1 for r in R if not r["home"]),
        dup_ticks=len(R) - len({(r["date"], r["tick"]) for r in R}),
        player_slots=sorted({r["player_slot"] for r in R}),
        # シュート「本数」と「局面」の混同チェック: 8本は何局面か
        short_shots_per_seq=collections.Counter(r["shots"] for r in short).__class__ and
            dict(collections.Counter(r["shots"] for r in short)),
        short_xg=round(sum(r["xg"] for r in short), 3),
        short_xg_top1_share=round(max(r["xg"] for r in short) / sum(r["xg"] for r in short), 3),
        short_shot_dates=dict(collections.Counter(r["date"] for r in short if r["shots"])),
        short_no_beleza=rate([r for r in short if not r["beleza"]], lambda r: r["shots"] > 0),
        long_no_beleza_n=len([r for r in long if not r["beleza"]]),
        # 完了分だけの変換差の重み
        long_completed=rate([r for r in long if r["receiver_recorded"]], lambda r: r["shots"] > 0),
        long_completed_reach=rate([r for r in long if r["receiver_recorded"]],
                                  lambda r: r["reach_final"]),
        short_reach=rate(short, lambda r: r["reach_final"]),
        # 到達した局面の中でのシュート率（上流の差を除いた変換）
        reached_long=rate([r for r in long if r["reach_final"]], lambda r: r["shots"] > 0),
        reached_short=rate([r for r in short if r["reach_final"]], lambda r: r["shots"] > 0),
    )
    # 距離帯を細かく（境界の事後性チェック）＋種別・開始位置の交絡
    bands = [(0, 20), (20, 30), (30, 40), (40, 45), (45, 50), (50, 60), (60, 999)]
    o["t12_distance_fine"] = {}
    for lo, hi in bands:
        v = [r for r in R if lo <= r["dist"] < hi]
        o["t12_distance_fine"][f"{lo}-{hi if hi<999 else ''}m"] = dict(
            n=len(v), incomplete=sum(1 for r in v if not r["receiver_recorded"]),
            reach=sum(1 for r in v if r["reach_final"]), shots=sum(r["shots"] for r in v),
            defended=sum(1 for r in v if r["defended"]),
            start_ay_med=med([r["start_ay"] for r in v]),
            types=dict(collections.Counter(r["type"] for r in v)),
            flags=dict(collections.Counter(r["flags"] for r in v)))
    o["t12_by_type"] = {str(t): dict(n=len(v), dist_med=med([r["dist"] for r in v]),
                                     incomplete=sum(1 for r in v if not r["receiver_recorded"]),
                                     shots=sum(r["shots"] for r in v),
                                     defended=sum(1 for r in v if r["defended"]))
                        for t, v in sorted(collections.defaultdict(list, {
                            t: [r for r in R if r["type"] == t] for t in {r["type"] for r in R}}).items())}
    # 「短いつなぎ先38/38」の判別力と感度: 基礎率（短く選んだ側・全体）と厳しい条件
    dl = [r for r in R if r["defended"] and r["long30"]]
    ds = [r for r in R if r["defended"] and not r["long30"]]
    def outlet(rows, cond):
        return sum(1 for r in rows if any(cond(m, r) for m in
                   (r["short_outlet"] or {}).get("mates_within30_detail", [])))
    conds = {
        "現行(30m内・相手3m以上・コース2m超)": lambda m, r: m["free"] and m["course_open"],
        "相手5m以上・コース3m超": lambda m, r: m["nearest_opp_m"] >= 5 and m["course_clearance_m"] > 3,
        "現行+20m以内": lambda m, r: m["free"] and m["course_open"] and m["dist"] <= 20,
        "現行+前向き90度以内": lambda m, r: m["free"] and m["course_open"] and m["facing_goal_deg"] <= 90,
        "現行+前向き45度以内": lambda m, r: m["free"] and m["course_open"] and m["forward"],
        "現行+GKより10m以上前": lambda m, r: m["free"] and m["course_open"] and m["ay"] >= r["start_ay"] + 10,
        "現行+前向き90度+GKより10m以上前": lambda m, r: (m["free"] and m["course_open"]
            and m["facing_goal_deg"] <= 90 and m["ay"] >= r["start_ay"] + 10),
        "現行+中央レーンでない": lambda m, r: m["free"] and m["course_open"] and m["lane"] != "中央",
    }
    o["t12_outlet_sensitivity"] = {k: dict(defended_long=f"{outlet(dl,c)}/{len(dl)}",
                                           defended_short=f"{outlet(ds,c)}/{len(ds)}",
                                           all128=f"{outlet(R,c)}/{len(R)}")
                                   for k, c in conds.items()}
    # つなぎ先の「質」: 現行条件を満たす味方のうち最も前の選手のayと向き
    def best(rows):
        ays, degs, nfree = [], [], []
        for r in rows:
            ms = [m for m in (r["short_outlet"] or {}).get("mates_within30_detail", [])
                  if m["free"] and m["course_open"]]
            nfree.append(len(ms))
            if ms:
                ays.append(max(m["ay"] for m in ms) - r["start_ay"])
                degs.append(min(m["facing_goal_deg"] for m in ms))
        return dict(n_free_open_med=med(nfree), furthest_outlet_ahead_m_med=med(ays),
                    best_facing_deg_med=med(degs))
    o["t12_outlet_quality"] = dict(defended_long=best(dl), defended_short=best(ds))
    o["t12_long_choice_context"] = dict(
        defended_long=dict(press_on_gk=med([r["short_outlet"]["press_on_gk_m"] for r in dl]),
                           sec_from_seq_start=med([r["sec_from_seq_start"] for r in dl]),
                           start_ay=med([r["start_ay"] for r in dl]),
                           minute=med([r["minute"] for r in dl]),
                           score=dict(collections.Counter(r["score"] for r in dl))),
        defended_short=dict(press_on_gk=med([r["short_outlet"]["press_on_gk_m"] for r in ds]),
                            sec_from_seq_start=med([r["sec_from_seq_start"] for r in ds]),
                            start_ay=med([r["start_ay"] for r in ds]),
                            minute=med([r["minute"] for r in ds]),
                            score=dict(collections.Counter(r["score"] for r in ds))),
        # 長く蹴った先: 受け手競り合いの場所（落下点）がどこか
        long50_end=dict(n=len([r for r in R if r["dist"] >= 50]),
                        end_ay_med=med([r["end_ay"] for r in R if r["dist"] >= 50]),
                        end_lane=dict(collections.Counter(r["end_lane"] for r in R if r["dist"] >= 50))),
        # 直後の被シュート: 次の相手局面1つだけの窓の薄さ
        next_opp=dict(long_def_shots=sum(r["next_opp_shots"] or 0 for r in dl),
                      short_def_shots=sum(r["next_opp_shots"] or 0 for r in ds),
                      long_def_xg=round(sum(r["next_opp_xg"] or 0 for r in dl), 3),
                      short_def_xg=round(sum(r["next_opp_xg"] or 0 for r in ds), 3)))
    # --- T-16 ---
    op = [r for r in S if r["open_exists"]]
    def xg(rows, key="open_shots"): return round(sum(s["xg"] for r in rows for s in r[key]), 3)
    o["t16_recount"] = dict(n=len(S), open_n=len(op),
        bands={b: dict(open_n=len([r for r in op if r["band"] == b]),
                       shot_seqs=sum(1 for r in op if r["band"] == b and r["open_shots"]),
                       xg=xg([r for r in op if r["band"] == b]),
                       dur_med=med([r["open_dur"] for r in op if r["band"] == b]),
                       # 分母の産物: 保持時間あたりで見ると順位はどうなるか
                       poss_min=round(sum(r["open_dur"] for r in op if r["band"] == b) / 60, 1),
                       xg_per_poss_min=round(xg([r for r in op if r["band"] == b]) /
                           (sum(r["open_dur"] for r in op if r["band"] == b) / 60), 4),
                       shots_per_poss_min=round(sum(len(r["open_shots"]) for r in op if r["band"] == b) /
                           (sum(r["open_dur"] for r in op if r["band"] == b) / 60), 3))
               for b in ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]})
    late = [r for r in op if r["band"] == "75-90+分"]
    tied = [r for r in late if r["score"] == "同点"]
    o["t16_late"] = dict(
        by_score={s: dict(**rate([r for r in late if r["score"] == s], lambda r: bool(r["open_shots"])),
                          xg=xg([r for r in late if r["score"] == s]),
                          start_ay_med=med([r["start_ay"] for r in late if r["score"] == s]),
                          ft_start=sum(1 for r in late if r["score"] == s and r["start_third"] == "ファイナルサード"),
                          dates=dict(collections.Counter(r["date"] for r in late if r["score"] == s)))
                  for s in ("同点", "リード", "ビハインド")},
        tied_leave_one_match_out={d: rate([r for r in tied if r["date"] != d],
                                          lambda r: bool(r["open_shots"]))
                                  for d in sorted({r["date"] for r in tied})},
        tied_xg_concentration=dict(total=xg(tied),
            shots=sorted([s["xg"] for r in tied for s in r["open_shots"]], reverse=True)),
        # 開始サードを揃えると同点の山は残るか
        by_start_third={t: {s: rate([r for r in late if r["start_third"] == t and r["score"] == s],
                                    lambda r: bool(r["open_shots"]))
                            for s in ("同点", "リード")}
                        for t in sorted({r["start_third"] for r in late})},
        # 全帯で「同点はもともと高い」か（終盤固有か）
        tied_all_bands={b: rate([r for r in op if r["band"] == b and r["score"] == "同点"],
                                lambda r: bool(r["open_shots"]))
                        for b in ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]},
        lead_all_bands={b: rate([r for r in op if r["band"] == b and r["score"] == "リード"],
                                lambda r: bool(r["open_shots"]))
                        for b in ["45-60分", "60-75分", "75-90+分"]},
        own_sub_5=rate([r for r in late if r["own_since_class"] == "交代から5分以内"],
                       lambda r: bool(r["open_shots"])),
        # 交代区間の事後境界: 3分/7分でも向きが同じか（45分以降・自軍）
        sub_window_sensitivity={})
    after45 = [r for r in op if r["minute"] >= 45]
    for w in (3, 5, 7, 10, 15):
        inside = [r for r in after45 if r["since_own_sub"] is not None and r["since_own_sub"] <= w]
        outside = [r for r in after45 if r not in inside]
        o["t16_late"]["sub_window_sensitivity"][f"自軍{w}分以内"] = dict(
            inside=rate(inside, lambda r: bool(r["open_shots"])),
            outside=rate(outside, lambda r: bool(r["open_shots"])))
        ins_o = [r for r in after45 if r["since_opp_sub"] is not None and r["since_opp_sub"] <= w]
        o["t16_late"]["sub_window_sensitivity"][f"相手{w}分以内"] = dict(
            inside=rate(ins_o, lambda r: bool(r["open_shots"])),
            outside=rate([r for r in after45 if r not in ins_o], lambda r: bool(r["open_shots"])))
    return o

# ---------- 3b) T-17 / T-19 / F-05 検算 ----------
def scrutiny_b():
    b = json.loads((BASE / "daytime-t17-t19-f05-2026-12-11.json").read_text(encoding="utf-8"))
    o = {}
    t17 = b["t17"]
    # 標準化の算術検算＋「本人が回していた分」の機械的説明力
    abs_, both = t17["absent"], t17["both"]
    o["t17"] = dict(
        standardized=t17["both_standardized_to_absent"],
        by_match=t17["by_match"],
        # 不在区間の試合集中: 189分の内訳
        absent_minutes_by_match={k: v.get("absent", {}).get("minutes") if isinstance(v, dict) else v
                                 for k, v in t17["by_match"].items()} if isinstance(t17["by_match"], dict) else t17["by_match"],
        pass_gap_per90=round(both["passes_completed_per90"] - abs_["passes_completed_per90"], 1),
        poss_min_absent=round(abs_["minutes"] * abs_["possession_pct"] / 100, 1),
        # シュート本数の小ささ: 同点xG逆転の1本感度は集計値しか無いため本数と平均で示す
        tied=dict(absent=t17["by_score"]["同点"]["absent"], both=t17["by_score"]["同点"]["both"]),
        lead=dict(absent=t17["by_score"]["リード"]["absent"], both=t17["by_score"]["リード"]["both"]),
        bands=t17["by_band"], composition=t17["composition"])
    # Hazekawa本人の取り分（T-19のpeers/contextから拾える範囲）
    o["t19"] = dict(peers=b["t19"]["peers_same_bins"], context=b["t19"]["team_context"],
                    adjustment=b["t19"]["context_adjustment"], co=b["t19"]["co_presence"],
                    segments=[dict(date=s["date"], minutes=s["minutes"],
                                   share=s["kiryu"]["share_of_team_completed_pct"],
                                   recv=s["kiryu"]["receptions_n"],
                                   team_passes=s["team"]["passes_completed_n"],
                                   prog=s["kiryu"]["progressive_n"]) for s in b["t19"]["segments"]])
    segs = o["t19"]["segments"]
    # 取り分の試合間ばらつきと、短い区間を除いた値
    tot_r = sum(s["recv"] for s in segs); tot_p = sum(s["team_passes"] for s in segs)
    long_segs = [s for s in segs if s["minutes"] >= 20]
    o["t19"]["share_recount"] = dict(
        all_pct=round(100 * tot_r / tot_p, 1), recv=tot_r, team_passes=tot_p,
        share_wilson95=wilson(tot_r, tot_p),
        long_segments_only=dict(n=len(long_segs),
            pct=round(100 * sum(s["recv"] for s in long_segs) / sum(s["team_passes"] for s in long_segs), 1)),
        leave_one_out={s["date"]: round(100 * (tot_r - s["recv"]) / (tot_p - s["team_passes"]), 1)
                       for s in segs},
        # 11人中1人の素朴な期待値（GK含む/フィールドのみ）との距離
        naive=dict(eleven=round(100/11, 1), field_ten=10.0))
    # --- F-05 ---
    F = b["f05_segments"]
    with1 = [r for r in F if r["first_dir"]]
    def cell(rows):
        n = len(rows); sh = sum(r["shots_n"] for r in rows); x = sum(r["xg"] for r in rows)
        return dict(n=n, shot_seqs=sum(1 for r in rows if r["shot"]),
                    shot_rate=rate(rows, lambda r: bool(r["shot"])), shots=sh,
                    xg=round(x, 3), xg_per_seq=round(x / n, 4) if n else None,
                    xg_per_shot=round(x / sh, 3) if sh else None,
                    top1_seq_share=round(max((r["xg"] for r in rows), default=0) / x, 3) if x else None,
                    top3_seq_share=round(sum(sorted((r["xg"] for r in rows), reverse=True)[:3]) / x, 3) if x else None,
                    multi_shot_seqs=sum(1 for r in rows if r["shots_n"] >= 2))
    a1 = [r for r in F if r["winner_facing"] == "後ろ向き" and r["first_dir"] == "後ろ"
          and r["safety_receiver"]]
    back = [r for r in F if r["first_dir"] == "後ろ"]
    o["f05"] = dict(
        recount=dict(total=len(F), with_first=len(with1),
                     dirs=dict(collections.Counter(r["first_dir"] for r in with1)),
                     no_first=len(F) - len(with1)),
        # セーフティ条件の判別力: そもそも何割が満たすか
        safety_base_rate={d: rate([r for r in with1 if r["first_dir"] == d],
                                  lambda r: bool(r["safety_receiver"]))
                          for d in ("後ろ", "横", "前")},
        safety_in_a1_parent=rate([r for r in F if r["winner_facing"] == "後ろ向き"
                                  and r["first_dir"] == "後ろ"],
                                 lambda r: bool(r["safety_receiver"])),
        a1=cell(a1), back_all=cell(back),
        back_rest=cell([r for r in back if r not in a1]),
        side=cell([r for r in F if r["first_dir"] == "横"]),
        fwd=cell([r for r in F if r["first_dir"] == "前"]),
        fwd_facing_side=cell([r for r in F if r["winner_facing"] == "前向き" and r["first_dir"] == "横"]),
        side_facing_back=cell([r for r in F if r["winner_facing"] == "横向き" and r["first_dir"] == "後ろ"]),
        back_facing_fwd=cell([r for r in F if r["winner_facing"] == "後ろ向き" and r["first_dir"] == "前"]),
        # ベレーザ除外と1試合抜き（xG/局面の順位が保たれるか）
        no_beleza={d: cell([r for r in F if r["first_dir"] == d and "ベレーザ" not in r["opponent"]])
                   for d in ("後ろ", "横", "前")},
        a1_no_beleza=cell([r for r in a1 if "ベレーザ" not in r["opponent"]]),
        a1_by_date=dict(collections.Counter(r["date"] for r in a1)),
        a1_shot_dates=dict(collections.Counter(r["date"] for r in a1 if r["shot"])),
        a1_xg_by_date={d: round(sum(r["xg"] for r in a1 if r["date"] == d), 3)
                       for d in sorted({r["date"] for r in a1})},
        # 上位セル「前向き→横」の脆さ: 大きい1局面を抜くと
        top_cell_leave_top1=None,
        minute_med={d: med([r["minute"] for r in with1 if r["first_dir"] == d])
                    for d in ("後ろ", "横", "前")},
        reached_ft={d: rate([r for r in with1 if r["first_dir"] == d],
                            lambda r: bool(r["reached_ft"])) for d in ("後ろ", "横", "前")},
        # 到達した局面の中だけのxG（上流と変換の分離）
        xg_given_ft={d: cell([r for r in with1 if r["first_dir"] == d and r["reached_ft"]])
                     for d in ("後ろ", "横", "前")},
        a1_given_ft=cell([r for r in a1 if r["reached_ft"]]))
    tc = [r for r in F if r["winner_facing"] == "前向き" and r["first_dir"] == "横"]
    tc_sorted = sorted(tc, key=lambda r: -r["xg"])
    o["f05"]["top_cell_leave_top1"] = dict(full=cell(tc), without_top1=cell(tc_sorted[1:]),
                                           without_top2=cell(tc_sorted[2:]),
                                           top_xgs=[round(r["xg"], 3) for r in tc_sorted[:5]])
    sb = [r for r in F if r["winner_facing"] == "横向き" and r["first_dir"] == "後ろ"]
    sb_sorted = sorted(sb, key=lambda r: -r["xg"])
    o["f05"]["side_back_leave_top"] = dict(full=cell(sb), without_top1=cell(sb_sorted[1:]),
                                           top_xgs=[round(r["xg"], 3) for r in sb_sorted[:5]])
    return o

if __name__ == "__main__":
    OUT["static_audit"] = static_audit()
    OUT["empirical"] = empirical()
    OUT["scrutiny_t12_t16"] = scrutiny_a()
    OUT["scrutiny_t17_t19_f05"] = scrutiny_b()
    p = BASE / "daytime-slot-audit-scrutiny-2026-12-11.json"
    p.write_text(json.dumps(OUT, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("wrote", p)
    sa = OUT["static_audit"]
    print("py", sa["py_files_scanned"], "unclassified", sa["gk_const_unclassified"],
          sa["pair_unclassified"], sa["plus18_unclassified"])
