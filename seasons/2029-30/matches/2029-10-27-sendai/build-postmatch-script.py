#!/usr/bin/env python3
"""仙台戦 試合後台本の骨格生成（Q-053、2026-12-12夜ノエル）。

postmatch-verification.py の JSON/MD と、定点観測の現行値JSON
（../../fixed-observation-current-2026-12-11.json、Q-038）を読み、
postmatch-script-template.md の差し込み口を埋めて台本骨格を出す。
集計し直さない・判定しない・検証文言は match-sheet.md の blockquote を引用する。
入力が無い節（定点観測の新規分・場面再生）は未集計の空欄を残さず節ごと落とし、
理由を標準エラーへ出す。使い方と --fixed-new の形は雛形冒頭の TEMPLATE-NOTES。
"""
import argparse, collections, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = HERE.parents[1]
JUMP_ROWS = {7, 9, 11}  # Q-038: 小さい分母×xGで跳ねる行（2行目のxGも同型）


def die(msg):
    sys.exit(f"止める: {msg}")


def clock_s(c):
    m, s = c.split(":")
    return int(m) * 60 + int(s)


def quotes_from_sheet(sheet):
    text = sheet.read_text(encoding="utf-8")
    out = {}
    for n in (1, 2, 3, 4):
        m = re.search(rf"^#### 検証{n} .*?\n(.*?)(?=^#### |^### )", text, re.M | re.S)
        if not m:
            die(f"シートに検証{n}の節が無い")
        q = [ln for ln in m.group(1).splitlines() if ln.startswith(">")]
        if not q:
            die(f"シート検証{n}に引用blockquoteが無い")
        out[n] = "\n".join(q)
    return out


def marker_sections(md):
    text = md.read_text(encoding="utf-8")
    out = {}
    for i in ("facts", "v1", "v2", "v3", "v4"):
        ms = re.findall(rf"<!-- POSTMATCH-VERIFICATION:START {i} -->\n(.*?)\n<!-- POSTMATCH-VERIFICATION:END {i} -->", text, re.S)
        if len(ms) != 1:
            die(f"検証MDのマーカー {i} が {len(ms)} 件（一意でない）")
        out[i] = ms[0].strip()
    return out


def fmt(v, kind):
    return f"{v*100:.1f}%" if kind == "rate" else f"{v:.4f}"


def fixed_section(current, new_rows, test_note):
    lines = ["## 3.5 定点観測11行（記録のみ。目標化しない）【スライド: 付録寄り1枚、範囲外だけ口頭】",
             "",
             "動き幅はQ-038が試合前に置いた読み方の目安で、承認済みの閾値ではない。"
             "11行を一度に見れば2行前後が範囲外になるのが普通で、範囲外は発見でなく"
             "「分母と1局面の中身を確認する合図」まで。跳ねる行（7・9のセル・11、"
             "2のxG）は本数と分母だけを報告し、累計の増減を見出しにしない。" + test_note,
             "",
             "| # | 行（見出し指標） | 現在（9試合） | この試合 | 足した後の累計 | 事前の動き幅 | 読み |",
             "|---:|---|---|---|---|---|---|"]
    outside = []
    for r in current["rows"]:
        m = r["metrics"][r["headline"]]
        kind = m["kind"]
        nw = new_rows[str(r["row"])]
        num, den = nw["num"], nw["den"]
        after = (m["num"] + num) / (m["den"] + den) if (m["den"] + den) else None
        lo, hi = m["cumulative_after_one_match_range"]
        den_lo, den_hi = m["match_den_range"]
        notes = []
        if after is not None and not (lo - 1e-12 <= after <= hi + 1e-12):
            notes.append("累計が事前の幅の外")
            outside.append(r["row"])
        if not (den_lo <= den <= den_hi):
            notes.append(f"分母が既存範囲{den_lo}〜{den_hi}の外（記録欠け・抽出漏れ・相手の戦い方を先に確認）")
        if r["row"] in JUMP_ROWS:
            notes.append("跳ねる行: 本数と分母まで")
        this = f"{num:g}/{den:g}" + (f"（{fmt(num/den, kind)}）" if den else "（分母0、率は出さない）")
        lines.append(f"| {r['row']} | {r['title']}：{r['headline']} | {m['num']:g}/{m['den']:g}"
                     f"（{fmt(m['current'], kind)}） | {this} | "
                     f"{fmt(after, kind) if after is not None else '—'} | {fmt(lo, kind)}〜{fmt(hi, kind)} | "
                     f"{'。'.join(notes) if notes else '既存試合並み'} |")
    lines += ["", f"範囲外は{len(outside)}行{outside if outside else ''}。"
              "閉じた仮説を数字の動きで開き直さない。見出し以外の指標は現行値JSONと明細が正。", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verification-json", required=True)
    ap.add_argument("--verification-md", required=True)
    ap.add_argument("--sheet", default=str(HERE / "match-sheet.md"))
    ap.add_argument("--template", default=str(HERE / "postmatch-script-template.md"))
    ap.add_argument("--fixed-current", default=str(FILES / "fixed-observation-current-2026-12-11.json"))
    ap.add_argument("--fixed-new", help="定点観測11行の新規分JSON（雛形冒頭参照）")
    ap.add_argument("--fixed-from-current-date", help="試し実行専用: 現行JSONのper_matchからその日付分を取る")
    ap.add_argument("--scenes-html")
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    out = pathlib.Path(a.out)
    if out.exists() and not a.force:
        die(f"{out} が既にある（人の文章を消さないため --force が要る）")
    v = json.loads(pathlib.Path(a.verification_json).read_text(encoding="utf-8"))
    match, teams = v["match"], v["facts"]["teams"]
    nj, op = teams["ノジマ"], teams["相手"]
    quotes = quotes_from_sheet(pathlib.Path(a.sheet))
    sections = marker_sections(pathlib.Path(a.verification_md))

    g_nj = [clock_s(g["clock"]) for g in nj["goal_scenes"]]
    g_op = [clock_s(g["clock"]) for g in op["goal_scenes"]]
    if g_op and (not g_nj or min(g_op) < min(g_nj)):
        behind = nj["score_state_phases"].get("ビハインド", 0)
        f14 = (f"- **F-14分岐（先制された）**: 相手の先制は{op['goal_scenes'][0]['clock']}、"
               f"ノジマのビハインド局面は{behind}局面。既存のビハインド86局面は全部"
               "ベレーザ戦（2029-10-20）1試合なので、「他の相手のビハインド」が初めて入る。"
               "判定はまだできない（再判定0件の前提は不変）が、この試合のF-14行を"
               "落とさないことを固定観測の最優先にし、先制後の局面をスコア状態の層として"
               "分けて記録する。現行維持で90分通したかの監査は第4節。")
    elif g_op:
        f14 = ("- F-14: 失点はあったが先制はされていないため、ビハインドの新規標本は"
               f"{nj['score_state_phases'].get('ビハインド', 0)}局面（層として記録のみ）。")
    else:
        f14 = "- F-14: 先制されなかった（失点なし）ため、ビハインドの新規標本はこの試合では増えない。"

    facts = ["| 項目 | ノジマ | 相手 |", "|---|---:|---:|",
             f"| スコア | {nj['goals']} | {op['goals']} |",
             f"| xG（シュート単位帰属） | {nj['xg']} | {op['xg']} |",
             f"| シュート | {nj['shots']} | {op['shots']} |",
             f"| 保持率%（フレーム比、公式値ではない） | {nj['possession_pct']} | {op['possession_pct']} |",
             f"| ファイナルサード到達局面 | {nj['ft_phases']} | {op['ft_phases']} |",
             f"| クロス（コーナー・FK除く、完了） | {nj['crosses']}（{nj['crosses_completed']}） | {op['crosses']}（{op['crosses_completed']}） |",
             f"| コーナー | {nj['corners']} | {op['corners']} |", "",
             "時間帯別・従指標・出場と負荷・測れない分（枠内シュート等）は付録 facts が正。"
             "プレゼンの図は付録の数字から描き、別の集計を作らない。"]
    goals = [f"- ノジマ {g['clock']} {g['player']}（xG{g['xg']}、セットプレー{'由来' if g['setpiece'] else 'でない'}）"
             for g in nj["goal_scenes"]] + \
            [f"- 相手 {g['clock']} {g['player']}（xG{g['xg']}、セットプレー{'由来' if g['setpiece'] else 'でない'}）"
             for g in op["goal_scenes"]] or ["- 得失点なし。"]
    rec = v["recording"]
    recording = (f"フレーム{rec['frames']}件、0.5秒超の欠け{len(rec['frame_gaps'])}区間、"
                 f"22人未満{rec['frames_under_22_players']}フレーム、フレーム欠けイベント"
                 f"{rec['events_without_frame']}件、向きの番兵値361は{rec['angle_sentinel_361']}件除外。"
                 "欠けがあればシートの未記録区間欄へ人が転記し、分母から外した局面数を明記する。")

    pm = v["prediction_materials"]
    pred = [f"- 保持率{pm['possession_pct']}%、ファイナルサード到達 ノジマ{pm['ft_phases']['ノジマ']}局面／相手{pm['ft_phases']['相手']}局面、"
            f"うち大外起点あり {pm['origins_of_ft']}。",
            "- 起点時点の内側受け手: " + "、".join(f"{k}{n}局面" for k, n in pm["receiver_stratum"].items()) + "。",
            f"- 内側へ移行して5秒以内 {pm['inward_5s']}（5秒は集計の区切りで試合中の期限ではない）。",
            "- 相手のワイド受領の結末: " + "、".join(f"{k}{n}場面" for k, n in pm["opp_wide_outcomes"].items()) + "。",
            "- スコア状態別のノジマ局面: " + "、".join(f"{k}{n}" for k, n in pm["score_state_phases"].items()) + "。",
            f"- 留保: {pm['note']}"]

    v1, v2, v3, v4 = v["v1"], v["v2"], v["v3"], v["v4"]
    cats = collections.Counter(r["category"] for r in v1["origins"])
    mech = collections.Counter(r["mechanical_class"] for r in v1["entries"])
    s1 = (f"機械の記述（1試合分、群間差の判定には使わない）: 大外起点{len(v1['origins'])}局面"
          f"（ファイナルサード到達{v1['reconcile'].get('ファイナルサード到達局面')}局面の内数）、"
          f"起点1回あたりxG{v1['xg_per_origin']}、シュートあり{v1['shot_phases']}局面、"
          f"保持終了後15秒の被シュート{v1['conceded_shots_15s']}本。終わり方: " +
          "、".join(f"{k}{n}" for k, n in cats.most_common()) +
          f"。進入{len(v1['entries'])}局面（1局面の最初の進入のみ）の機械区分: " +
          "、".join(f"{k}{n}" for k, n in mech.most_common()) +
          f"。相手対照は起点{len(v1['opponent_origins'])}局面・進入{len(v1['opponent_entries'])}局面。"
          f"明細と該当シーンは付録 v1。留保: {v1['caveat']}")
    oc = collections.Counter(r["outcome"] for r in v2["all_wide_scenes"])
    csc = v2["central_shots_conceded"]
    s2 = (f"機械の記述: 相手のワイド受領は全{len(v2['all_wide_scenes'])}場面"
          f"（表の対象は{len(v2['scenes'])}場面、同定{'済み' if v2['targets_identified'] else '未了のため全選手・スロット別'}）、"
          "結末: " + "、".join(f"{k}{n}" for k, n in oc.most_common()) +
          f"。中央からの被シュート{csc['shots']}/{csc['all_shots']}本（xG{csc['xg']}）、"
          f"被クロス{len(v2['crosses'])}本（蹴ったレーン別は付録 v2）。"
          f"大外へ追いやれた場面は守備成功として数える。前提: {v2['premise']}")
    reg = v3["regains"]
    s3 = (f"機械の記述: 奪取{len(reg)}局面、1本目がセーフティの受け手へ繋がった"
          f"{sum(1 for r in reg if r.get('safety'))}局面、15秒以内にファイナルサード到達"
          f"{sum(1 for r in reg if r.get('reached_ft_15s'))}局面、同じ局面でエリア進入"
          f"{sum(1 for r in reg if r.get('box_entry_same_phase'))}局面"
          f"（うち走って前向き{sum(1 for r in reg if r.get('entry_run_fwd'))}局面）。"
          f"Sasai: {v3['sasai'].get('note', '同定済み。受領明細は付録 v3')} {v3['opp_midfield_note']}")
    losses = v4["losses"]
    s4 = (f"機械の記述: ファイナルサードで失った{len(losses)}局面"
          f"（うち内側へ戻そうとした層{sum(1 for r in losses if r.get('inward_attempt_last_pass') or r.get('origin_failed_inward'))}局面）、"
          f"15秒以内に中央で保持された{sum(1 for r in losses if r.get('central_control_15s'))}局面、"
          f"相手ファイナルサード到達{sum(1 for r in losses if r.get('opp_ft_15s'))}局面、"
          f"被シュート{sum(r.get('conceded_shots_15s') or 0 for r in losses)}本。"
          f"セットプレー明細{len(v4['setpieces'])}本（コーナー全部＋ファイナルサードのFK、"
          f"除外分{v4['setpieces_skipped']}）。こぼれ球の拾い手は付録 v4。"
          "窓が重なる場面では同じ被シュートが複数場面に付きうる。")

    if a.fixed_new or a.fixed_from_current_date:
        current = json.loads(pathlib.Path(a.fixed_current).read_text(encoding="utf-8"))
        if a.fixed_new:
            nw = json.loads(pathlib.Path(a.fixed_new).read_text(encoding="utf-8"))
            if nw.get("date") != match["date"]:
                die(f"定点観測新規分の日付 {nw.get('date')} が検証JSONの {match['date']} と違う")
            rows, note = nw["rows"], ""
        else:
            d = a.fixed_from_current_date
            rows = {str(r["row"]): r["metrics"][r["headline"]]["per_match"][d] for r in current["rows"]}
            note = (f"**試し実行**: この試合分は現行JSONの {d} 分で、基準値9試合に既に含まれる。"
                    "「足した後の累計」は二重計上の算術確認であって実績ではない。")
        if set(rows) != {str(i) for i in range(1, 12)}:
            die(f"定点観測の行が11行そろわない: {sorted(rows)}")
        if any(rows[k]["den"] < 0 or rows[k]["num"] < 0 for k in rows):
            die("定点観測に負の分子・分母がある")
        fixed = fixed_section(current, rows, note)
    else:
        fixed = ""
        print("定点観測節を落とした: --fixed-new 未指定（Q-033の抽出が済んでから再生成）", file=sys.stderr)

    if a.scenes_html:
        p = pathlib.Path(a.scenes_html)
        if not p.exists():
            die(f"場面再生HTMLが無い: {p}")
        scenes = (f"\n場面再生（リリ、検証の補足）: `{a.scenes_html}`。"
                  "選び方は映像を見る前に機械的に固定し（xG最大／中央値／反例等）、"
                  "各場面に検証番号・時刻（90分制）・集計判定と映像の一致／不一致を1行添える。"
                  "アニメの配置は生フレームが正で、提案アニメと混ぜない。\n")
    else:
        scenes = ""
        print("場面再生の差し込みを落とした: --scenes-html 未指定", file=sys.stderr)

    tpl = pathlib.Path(a.template).read_text(encoding="utf-8")
    tpl = re.sub(r"<!-- TEMPLATE-NOTES:START.*?TEMPLATE-NOTES:END -->\n", "", tpl, flags=re.S)
    appendix = "\n\n".join(f"### 付録 {i}\n\n{sections[i]}" for i in ("facts", "v1", "v2", "v3", "v4"))
    vals = {
        "TITLE": f"ノジマステラ {nj['goals']}-{op['goals']} {match['opponent']}（{match['date']}、ノジマ={match['nojima']}）",
        "VERIFICATION_JSON": a.verification_json, "F14_BRANCH": f14,
        "FACTS_SUMMARY": "\n".join(facts), "GOAL_SCENES": "\n".join(goals),
        "RECORDING": recording, "PREDICTION_MATERIALS": "\n".join(pred),
        "V1_QUOTE": quotes[1], "V2_QUOTE": quotes[2], "V3_QUOTE": quotes[3], "V4_QUOTE": quotes[4],
        "V1_SUMMARY": s1, "V2_SUMMARY": s2, "V3_SUMMARY": s3, "V4_SUMMARY": s4,
        "SCENES_SECTION": scenes, "FIXED_SECTION": fixed,
        "RECHECK": "\n".join(f"- {r}" for r in v["recheck_list"]) or "- なし。",
        "APPENDIX": appendix,
    }
    for k, val in vals.items():
        if "{{" + k + "}}" not in tpl:
            die(f"雛形に差し込み口 {k} が無い")
        tpl = tpl.replace("{{" + k + "}}", val)
    left = re.findall(r"\{\{(\w+)\}\}", tpl)
    if left:
        die(f"埋まっていない差し込み口: {left}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tpl, encoding="utf-8")
    print(f"{out} を生成（{len(tpl.splitlines())}行、差し込み{len(vals)}件、"
          f"定点観測{'あり' if fixed else 'なし'}、場面再生{'あり' if scenes else 'なし'}）")


if __name__ == "__main__":
    main()
