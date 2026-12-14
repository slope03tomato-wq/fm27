#!/usr/bin/env python3
"""データストック索引の欠け整備（2026-12-11承認束22、Q-009。安い順）。

analysis-data-index.md §5-6 の (b)〜(e)。新しい判定は作らず、既存明細の
寄せ・ID追加・表の現行化・台帳のずれ修正だけをする。境界・分母・帯は
既存のままで、発見標本と新規分は分けて積める形にする。

  261      T-20の進入者あり261局面の列を1つの正本へ寄せる
           → t20-261-entries-canonical-2026-12-11.json
  subs     交代明細に選手IDを足す（検出は t20-cross-conditions-f13-subs の
           _detect_subs と同一手順で .fmlens から再抽出し、既存の交代機会
           （時刻・人数・ピリオド・合計）と不一致0件を照合）
           → substitutions-canonical-2026-12-11.json
  f14      F-14のセットプレー除外後・時間帯併記の表を既存明細から作る
           （土台は f14-rows-forwardness の明細。2026-12-15の仙台分反映で
           相手1,051局面・自軍鏡像1,041局面。新規抽出なし）
           → f14-score-state-table-2026-12-11.json/.md
  manifest MANIFEST-fmlens.csv と実ファイルの照合（--fix で不足行を足す。
           既存行の bytes/sha256 が実ファイルと合わない場合は止まる）

使い方: python3 data-stock-maintenance-2026-12-11.py [261|subs|f14|manifest ...] [--fix]
"""
import collections
import csv
import hashlib
import json
import pathlib
import statistics as st
import sys

BASE = pathlib.Path(__file__).resolve().parent

# --- Q-132（2026-12-12、承認A-6(1)）: 凍結assertの部分集合化 ---
# 既存9試合（発見標本）の日付。門（件数・照合・値のassert）は全行でなく
# この部分集合に対して旧件数を再現する形へ書き換えた。新規試合の行は
# 門の対象から外れるだけで、抽出・集計の流れからは落とさない。
# 定義・母数・境界は不変（postmatch-fixed-observation-2026-12-11.md §7-1）。
BASELINE_DATES = frozenset((
    "2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
    "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"))


def _base(rows):
    """既存9試合分の部分集合（発見標本）だけを返す。"""
    return [r for r in rows if r.get("date") in BASELINE_DATES]



def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


def save(name, obj):
    (BASE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1),
                             encoding="utf-8")


# ------------------------------------------------------------------ 261局面
SOURCES_261 = [
    ("base", "t20-opponent-contrast-2026-12-11.json",
     "進入585局面の土台（5W1H・配置・供給）。261局面分だけ引く"),
    ("pooled", "t20-hypothesis-e-pooled-2026-12-11.json",
     "両チーム合算の分離測定（edge3/transition3/supply4/reception等）"),
    ("reasons", "t20-hypothesis-e-reasons-2026-12-11.json",
     "守備者の向き・スペース・リード長"),
    ("goal_angle", "t20-hypothesis-e-goal-angle-2026-12-11.json",
     "進入・受領時点のゴール角度（FORMAT第9節14）"),
    ("post_entry", "t20-post-entry-dynamics-2026-12-11.json",
     "進入後の時間発展（観測窓は局面終了まで、第9節10）"),
]


def do_261():
    per_source, order = {}, None
    for key, fn, _ in SOURCES_261:
        d = load(fn)
        if key == "base":
            rows = [r for t in ("ノジマ", "相手") for r in d["teams"][t]["records"]]
        else:
            rows = d["records"]
            if order is None:
                order = [r["seq_id"] for r in rows]
        rows = _base(rows)   # Q-132: 261正本は発見標本専用。新規分は sample 列で別に積む側へ回し、ここへ混ぜない
        per_source[key] = {r["seq_id"]: r for r in rows}
        assert len(per_source[key]) == len(rows), f"{key}: seq_id重複"
    ids = set(order)
    assert len(order) == 261
    for key, _, _ in SOURCES_261[1:]:
        assert set(per_source[key]) == ids, f"{key}: 261局面の集合が違う"
    assert ids <= set(per_source["base"]), "base 585局面に261局面が入っていない"

    # group は言い回しだけが測定ごとに違う（pooled は境界の注記なし）。
    # 1対1に対応することを確かめ、正本は境界つき（reasons側）の言い方にする。
    mapping = {}
    for sid in order:
        a = per_source["pooled"][sid]["group"]
        b = per_source["reasons"][sid]["group"]
        assert mapping.setdefault(a, b) == b, f"groupの対応が1対1でない: {a}"
        for key in ("goal_angle", "post_entry"):
            assert per_source[key][sid]["group"] == b, f"{key} group不一致 {sid}"

    records, provenance, conflicts = [], collections.defaultdict(list), []
    for sid in order:
        row = {}
        for key, _, _ in SOURCES_261:
            for f, v in per_source[key][sid].items():
                if key not in provenance[f]:
                    provenance[f].append(key)
                if f == "group" and key == "pooled":
                    continue            # 言い回し違い。正本は reasons 側
                if f in row and row[f] != v:
                    conflicts.append((sid, f, row[f], key, v))
                row.setdefault(f, v)
        row["sample"] = "発見標本（9試合、2029-08-26〜2029-10-24）"
        records.append(row)
    assert not conflicts, f"列の衝突 {len(conflicts)}件: {conflicts[:5]}"
    # 測定によっては局面により列自体が無い（供給なし等）。正本では全行を
    # 同じ列にそろえ、無い分は null（0と区別する）。
    all_fields = list(provenance) + ["sample"]
    records = [{f: r.get(f) for f in all_fields} for r in records]
    out = dict(
        title="T-20 進入者あり261局面の明細正本（列統合、2026-12-11）",
        note=("結合キーは seq_id（日付-チーム-局面番号）。測定ごとの複製"
              "5ファイルの列を1行=1局面へ寄せたもので、新しい測定ではない。"
              "分母は両チーム合算の進入者あり261局面（到達585局面のうち）で、"
              "境界は速度4.5m/s超・向き45度以内（FORMAT第9節9）、観測窓は"
              "局面終了まで（第9節10）、位置はゴール角度＋|lx|＋ゴール中央"
              "までの距離（第9節14）。発見標本であり、新規分は sample 列で"
              "分けて足し、合算は参考併記に留める。group は pooled だけ"
              "言い回しが短かったため境界つきの言い方へ統一した"
              "（対応は group_label_mapping、1対1を確認済み）。"
              "元の5ファイルは履歴として残すが、列の正本は本ファイル。"),
        join_key="seq_id",
        sources={k: dict(file=fn, content=c) for k, fn, c in SOURCES_261},
        group_label_mapping=mapping,
        column_provenance={f: s for f, s in sorted(provenance.items())},
        checks=dict(records=len(records),
                    columns=len(records[0]),
                    conflicts=0,
                    teams=dict(collections.Counter(r["team"] for r in records)),
                    groups=dict(collections.Counter(r["group"] for r in records)),
                    xg_total=round(sum(r["xg"] for r in records), 4),
                    shots=sum(r["shots"] for r in records),
                    goals=sum(r["goals"] for r in records)),
        records=records)
    save("t20-261-entries-canonical-2026-12-11.json", out)
    print(f"261局面: {len(records)}行 × {len(records[0])}列、衝突0件、"
          f"{out['checks']['teams']}、group {out['checks']['groups']}、"
          f"xG合計{out['checks']['xg_total']}・シュート{out['checks']['shots']}本・"
          f"{out['checks']['goals']}得点 → t20-261-entries-canonical-2026-12-11.json")


# ------------------------------------------------------------------ 交代明細
def do_subs():
    sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
    import build_cross_ledger as B  # noqa: E402

    ledger = list(csv.DictReader(
        (BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
    id2name = {int(r["player_id"]): r["player"] for r in ledger if r["player"]}
    id2name.update({int(r["receiver_id"]): r["receiver"] for r in ledger
                    if r.get("receiver") and r.get("receiver_id") not in (None, "", "0")})
    old = load("t20-cross-conditions-f13-subs-2026-12-11.json")["F-13C"]["subs"]

    matches, bad = {}, []
    parsed = {}
    for m in B.collect_matches():
        frames, _ = B.parse(m["path"])
        parsed[m["date"]] = (m, [f for f in frames if f["period"] < 3])
    # ノジマ選手名: 浦和戦メタデータ名簿のスロット→名前を選手IDへ当てる
    lineup = load("matches/2029-10-24-urawa/fmlens-analysis.json")["lineup"]
    slot2name = {r["slot"]: r["name"] for r in lineup}
    for f in parsed["2029-10-24"][1][:50]:
        for p in f["players"]:
            if p[0] in slot2name:
                id2name.setdefault(p[1], slot2name[p[0]])

    for date, (m, raw) in sorted(parsed.items()):
        noj = m["nojima"]
        teams = {}
        for team in ("home", "away"):
            # t20-cross-conditions-f13-subs-2026-12-11.py _detect_subs と同一手順
            # （先発=最初に11人揃ったフレームのID、以後初めて現れたID=交代で
            #  入った選手、±0.6分の投入を1回の交代機会にまとめる）。
            # 足すのは入った選手のスロットと、入ったフレームでピッチから
            # 消えた同チーム選手ID（交代選手は控えスロットのまま入るため
            # 同スロットの前任者はいない。複数人交代では誰と誰が替わったか
            # までは一意に決まらないので、機会単位の候補として残す）。
            starters, seen, entries, last_seen, prev = None, set(), [], {}, None
            for f in raw:
                on = {p[1]: p for p in f["players"] if p[4] and p[2] == team}
                pids = set(on)
                if starters is None:
                    if len(pids) >= 11:
                        starters, seen = set(pids), set(pids)
                    prev = f
                    continue
                if pids - seen:
                    prev_on = {p[1] for p in (prev or {}).get("players", [])
                               if p[4] and p[2] == team}
                    left = [dict(pid=q, name=id2name.get(q))
                            for q in sorted(prev_on - pids)]
                for pid in pids - seen:
                    entries.append(dict(
                        pid=pid, name=id2name.get(pid),
                        minute=round(f["displayTick"] / 240, 1),
                        period=f["period"], tick=f["tick"], slot=on[pid][0],
                        left_pitch_at_entry=left,
                        previous_frame_period=(prev or {}).get("period")))
                    seen.add(pid)
                for pid in pids:
                    last_seen[pid] = round(f["displayTick"] / 240, 1)
                prev = f
            windows = []
            for e in sorted(entries, key=lambda x: x["minute"]):
                if windows and e["minute"] - windows[-1]["minute"] <= 0.6:
                    windows[-1]["pids"].append(e["pid"])
                else:
                    windows.append(dict(minute=e["minute"], period=e["period"],
                                        tick=e["tick"], pids=[e["pid"]]))
            for w in windows:
                w["n"] = len(w["pids"])
                w["names"] = [id2name.get(p) for p in w["pids"]]
            teams["ノジマ" if team == noj else "相手"] = dict(
                side=team,
                starters=[dict(pid=p, name=id2name.get(p))
                          for p in sorted(starters or [])],
                entries=sorted(entries, key=lambda x: (x["minute"], x["pid"])),
                windows=windows,
                last_seen_minute={str(k): v for k, v in sorted(last_seen.items())})
        # 既存の交代機会（選手IDなし）と照合し、スコア状態を引き継ぐ
        for lab, key in (("ノジマ", "nojima"), ("相手", "opp")):
            ow = old[date][f"{key}_windows"]
            nw = teams[lab]["windows"]
            if [(w["minute"], w["n"], w["period"]) for w in nw] != \
               [(w["minute"], w["n"], w["period"]) for w in ow]:
                bad.append(f"{date} {lab} 交代機会不一致: {nw} != {ow}")
            if len(teams[lab]["entries"]) != old[date][f"{key}_subs_total"]:
                bad.append(f"{date} {lab} 交代合計不一致")
            for w, o in zip(nw, ow):
                w["score_nojima"] = o["score_nojima"]
        matches[date] = dict(opponent=m["opponent"], nojima=noj,
                             goals=old[date]["goals"], teams=teams)
        print(date, m["opponent"],
              {k: [(w["minute"], w["names"]) for w in v["windows"]]
               for k, v in teams.items()}, flush=True)
    assert not bad, bad
    n_in = sum(len(v["entries"]) for m in matches.values() for v in m["teams"].values())
    named = sum(bool(e["name"]) for m in matches.values()
                for v in m["teams"].values() for e in v["entries"])
    out = dict(
        title="交代明細の正本（選手IDつき、9試合、2026-12-11）",
        note=("検出は t20-cross-conditions-f13-subs-2026-12-11.py の "
              "_detect_subs と同一手順（先発=最初に11人揃ったフレームのID、"
              "以後初めてピッチへ現れたID=交代で入った選手、ハーフタイム"
              "交代は後半開始時刻、±0.6分の投入を1回の交代機会にまとめる）。"
              "既存JSONの交代機会（時刻・人数・ピリオド）と交代合計は全試合・"
              "両軍で不一致0件で、score_nojima は既存から引き継いだ。"
              "left_pitch_at_entry は入ったフレームでピッチから消えた"
              "同チーム選手で、交代選手は控えスロットのまま入るため"
              "同スロットの前任者はいない。複数人交代では誰と誰が替わったか"
              "までは一意に決まらず、機会単位の候補である（ピリオドを"
              "またぐ場合は previous_frame_period で分かる）。名前はクロス台帳と浦和戦メタデータ名簿で当たった分"
              "だけで、当たらない選手は null のまま（推測で埋めない）。"
              "F-13・T-16・T-17 の『入った選手本人の関与』はこの明細の pid で"
              "イベントへ結合できる。"),
        checks=dict(matches=len(matches), entries=n_in, entries_named=named,
                    mismatch_vs_existing_windows=0),
        matches=matches)
    save("substitutions-canonical-2026-12-11.json", out)
    print(f"交代明細: {len(matches)}試合・投入{n_in}人（名前が当たった分{named}人）、"
          f"既存の交代機会と不一致0件 → substitutions-canonical-2026-12-11.json")


# ------------------------------------------------------------------ F-14の表
BANDS = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]
SCORES = ["ビハインド", "同点", "リード"]


def _cell(rows, shots_key):
    n = len(rows)
    shots = [s for r in rows for s in r[shots_key]]
    xg = round(sum(s["xg"] for s in shots), 4)
    return dict(n=n, shot_seqs=sum(bool(r[shots_key]) for r in rows),
                shots=len(shots),
                shot_seq_rate_pct=round(100 * sum(bool(r[shots_key]) for r in rows) / n, 1)
                if n else None,
                xg_total=xg, xg_per_seq=round(xg / n, 4) if n else None,
                xg_per_shot=round(xg / len(shots), 4) if shots else None,
                goals=sum(bool(s.get("goal")) for s in shots))


def do_f14():
    # 2026-12-15承認束（F-14公式表への仙台分反映）: 土台を f14-rows-forwardness
    # （Q-147で仙台分を追加済みの明細。既存9試合分は公式表を再現することを
    # Q-189で検算済み）へ切り替え、全10試合分で表を作る。
    _rows = load("f14-rows-forwardness-2026-12-11.json")
    opp = _rows["rows_opponent"]
    own = _rows["rows_own_mirror"]
    own_all = own
    assert len(opp) == 1051 and len(own) == 1041, (len(opp), len(own))
    before = load("nightly-2d-recheck-2026-12-10.json")["F-14_opp_by_score"]["all"]

    def tables(rows, shots_key):
        return dict(
            by_score={s: _cell([r for r in rows if r["score"] == s], shots_key)
                      for s in SCORES},
            by_score_no_beleza={
                s: _cell([r for r in rows if r["score"] == s and not r["beleza"]],
                         shots_key) for s in SCORES},
            by_score_beleza_only={
                s: _cell([r for r in rows if r["score"] == s and r["beleza"]],
                         shots_key) for s in SCORES},
            score_x_band={s: {b: _cell([r for r in rows
                                        if r["score"] == s and r["band"] == b],
                                       shots_key) for b in BANDS}
                          for s in SCORES},
            by_match={d: {s: _cell([r for r in rows
                                    if r["date"] == d and r["score"] == s],
                                   shots_key) for s in SCORES}
                      for d in sorted({r["date"] for r in rows})})

    out = dict(
        title="F-14 スコア状態別表（セットプレー除外後・時間帯併記、2026-12-11。2026-12-15仙台分反映）",
        note=("既存明細からの表の現行化で、新規抽出・新しい判定はない。"
              "2026-12-15の承認で仙台戦（2029-10-27）分を反映した。土台は "
              "f14-rows-forwardness-2026-12-11.json の明細（相手保持オープンプレー"
              "1,051局面・自軍鏡像1,041局面。同明細の既存9試合分が従来の公式表"
              "（相手942局面・自軍931局面）を再現することは Q-189 で検算済み）。"
              "xGはシュート単位帰属（FORMAT第9節1）、セットプレー除外は"
              "除外区間方式（第9節4）。スコア状態はノジマ基準で局面開始時点、"
              "時間帯は局面開始の15分帯。継続時間は保持表示基準で第9節12の"
              "併記が無いため本表には入れていない。ビハインド局面はベレーザ戦"
              "（2029-10-20）と仙台戦（2029-10-27）の2試合分になり、独立な観測は"
              "2試合になったが、交絡（相手の強さとの分離不可）は解けておらず、"
              "判定は他の相手でビハインドになった母数が溜まるまで保留のまま。"
              "卒業条件（ビハインド区間の相手局面200回超で再集計）までの進捗は "
              "99/200局面。除外前の値は既存9試合分のみで、"
              "nightly-2d-recheck-2026-12-10.json の F-14_opp_by_score"
              "（現行xGは xg_*_new）を before_exclusion_opponent に併記。"),
        denominators=dict(opponent_open=len(opp), opponent_before=960,
                           own_open=len(own), own_before=len(own_all),
                           behind_dates_opponent=sorted(
                               {r["date"] for r in opp if r["score"] == "ビハインド"}),
                           behind_dates_own=sorted(
                               {r["date"] for r in own if r["score"] == "ビハインド"})),
        before_exclusion_opponent=before,
        checks=dict(
            # F-13の除外診断（除かれたシュート14本・xG2.535）と除外前表への接続
            opponent_shots_before=sum(v["shots"] for v in before.values()),
            opponent_shots_open=sum(len(r["shots"]) for r in opp),
            opponent_xg_before=round(sum(v["xg_total_new"] for v in before.values()), 4),
            opponent_xg_open=round(sum(s["xg"] for r in opp for s in r["shots"]), 4)),
        opponent=tables(opp, "shots"),
        own_mirror=tables(own, "open_shots"))
    save("f14-score-state-table-2026-12-11.json", out)

    def md_table(title, t):
        lines = [f"### {title}", "",
                 "| スコア状態（ノジマ基準） | 局面 | シュート局面 | 率 | シュート | xG合計 | xG/局面 | xG/本 | 得点 |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for s in SCORES:
            v = t[s]
            f = lambda x: "—" if x is None else x  # noqa: E731
            lines.append(f"| {s} | {v['n']} | {v['shot_seqs']} | {f(v['shot_seq_rate_pct'])}% "
                         f"| {v['shots']} | {v['xg_total']} | {f(v['xg_per_seq'])} "
                         f"| {f(v['xg_per_shot'])} | {v['goals']} |")
        return lines + [""]

    md = ["# F-14 スコア状態別表（セットプレー除外後・時間帯併記、2026-12-11。2026-12-15仙台分反映）", "",
          out["note"], "",
          f"分母: 相手保持オープンプレー{len(opp)}局面、自軍鏡像{len(own)}局面"
          "（除外前の併記値は既存9試合分のみ: 相手960局面・自軍958局面）。"
          "単位は保持局面で、スコア状態はノジマ基準・局面開始時点。", ""]
    md += md_table("相手の攻撃（被シュート）", out["opponent"]["by_score"])
    md += md_table("相手の攻撃・ベレーザ戦を除く", out["opponent"]["by_score_no_beleza"])
    md += md_table("自軍鏡像（ノジマの攻撃）", out["own_mirror"]["by_score"])
    md += ["### 相手の攻撃 スコア状態×時間帯（局面数／xG合計）", "",
           "| スコア状態 | " + " | ".join(BANDS) + " |",
           "|---|" + "---:|" * len(BANDS)]
    for s in SCORES:
        cells = [f"{out['opponent']['score_x_band'][s][b]['n']}／"
                 f"{out['opponent']['score_x_band'][s][b]['xg_total']}" for b in BANDS]
        md.append(f"| {s} | " + " | ".join(cells) + " |")
    md += ["",
           "読み方の線引き: ビハインドの母数はベレーザ戦と仙台戦の2試合分に"
           "なったが、まだ「前に出る代償」と「相手が強いだけ」はこの表では"
           "分けられない。"
           "小さいセルの率で支持度を動かさず、判定は他の相手のビハインド"
           "母数が溜まってから。試合別・自軍側の時間帯別まで含む全表は"
           "`f14-score-state-table-2026-12-11.json`。生成は "
           "`data-stock-maintenance-2026-12-11.py f14`（既存明細から、新規抽出なし）。", ""]
    (BASE / "f14-score-state-table-2026-12-11.md").write_text(
        "\n".join(md), encoding="utf-8")
    print(f"F-14: 相手{len(opp)}局面 "
          f"{ {s: (v['n'], v['shots'], v['xg_total']) for s, v in out['opponent']['by_score'].items()} }、"
          f"自軍{len(own)}局面 "
          f"{ {s: (v['n'], v['shots'], v['xg_total']) for s, v in out['own_mirror']['by_score'].items()} }、"
          f"ビハインドは {out['denominators']['behind_dates_opponent']} のみ"
          " → f14-score-state-table-2026-12-11.json/.md")


# ------------------------------------------------------------------ MANIFEST
def do_manifest(fix=False):
    path = BASE / "data/2029-30/MANIFEST-fmlens.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    files = {p.name: p for p in sorted((BASE / "data/2029-30/fmlens").glob("*.fmlens"))}
    bad = []
    for r in rows:
        p = files.get(r["file"])
        if p is None:
            bad.append(f"台帳にあるが実ファイルなし: {r['file']}")
            continue
        data = p.read_bytes()
        if int(r["bytes"]) != len(data) or \
                r["sha256"] != hashlib.sha256(data).hexdigest():
            bad.append(f"bytes/sha256不一致: {r['file']}")
    missing = [n for n in files if n not in {r["file"] for r in rows}]
    print(f"MANIFEST-fmlens.csv: 台帳{len(rows)}行・実ファイル{len(files)}件、"
          f"既存行の不一致{len(bad)}件、不足{missing}")
    assert not bad, bad
    if missing and fix:
        for n in missing:
            data = files[n].read_bytes()
            rows.append(dict(file=n, bytes=len(data),
                             sha256=hashlib.sha256(data).hexdigest()))
        rows.sort(key=lambda r: r["file"])
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["file", "bytes", "sha256"])
            w.writeheader()
            w.writerows(rows)
        print(f"  不足{len(missing)}行を足して日付順に並べ直した（{len(rows)}行）")
    return missing


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--fix"] or ["261", "subs", "f14", "manifest"]
    for a in args:
        if a == "manifest":
            do_manifest(fix="--fix" in sys.argv)
        else:
            {"261": do_261, "subs": do_subs, "f14": do_f14}[a]()
