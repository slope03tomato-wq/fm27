#!/usr/bin/env python3
"""サッカー言語リスト（あいうえお順）の生成。

入力:
  templates/football-language-existing-terms-2026-12-11.json  既存辞書の用語65件
  football-technique-map/football-technique-map.json          技術マップ883ノード
  football-technique-map/readings-2026-12-11.json/.py         読みと並び替え規則
出力:
  templates/football-language.json        AI用正本（全項目・相互リンク）
  templates/football-language-terms.md    人間用リスト（あいうえお順）
  技術マップJSONの各ノードへ reading / language_term / language_relation を書き戻す

規則（2026-12-11ユーザー指示）:
  - リスト全てをあいうえお順に並べる。並びは読み（ひらがな）で決め、
    表記（漢字・カタカナ・英字・数字）では決めない。詳細は readings-2026-12-11.py 冒頭。
  - 技術マップの全ノードを漏れなく載せる。既存語と同一概念のノードは
    二重項目にせず既存項目へ統合し、ノード名は別名に残す。
  - 技術項目は概念の定義であり、集計用語として使うときは測定条件を別に固定する
    （辞書第0節の格付け。条件なしの「成立した」は書かない）。
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "templates"
MAPDIR = ROOT / "football-technique-map"

spec = importlib.util.spec_from_file_location("readings", MAPDIR / "readings-2026-12-11.py")
readings_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readings_mod)
sort_key, row_of = readings_mod.sort_key, readings_mod.row_of

# 既存語へ統合する追加の重複ノード（同一概念の先頭id以外）
EXTRA_MERGED = {"passing.combination.third_man": "3人目の動き"}


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    existing = load(TPL / "football-language-existing-terms-2026-12-11.json")["terms"]
    tmap = load(MAPDIR / "football-technique-map.json")
    readings = load(MAPDIR / "readings-2026-12-11.json")["readings"]
    nodes = {n["id"]: n for n in tmap["nodes"]}

    def path_of(nid):
        parts, cur = [], nodes[nid]
        while cur is not None and (cur["level"] > 0 or not parts):
            parts.append(cur["name_ja"])
            cur = nodes.get(cur["parent"])
        return list(reversed(parts))

    merged = {}  # node id -> term
    for t in existing:
        if t["technique_relation"] == "同一概念":
            merged[t["technique_node_ids"][0]] = t["term"]
    merged.update(EXTRA_MERGED)

    entries = []
    for t in existing:
        ids = list(t["technique_node_ids"])
        for nid, term in EXTRA_MERGED.items():
            if term == t["term"] and nid not in ids:
                ids.append(nid)
        aliases = list(t["aliases"])
        for nid, term in merged.items():
            if term == t["term"] and nodes[nid]["name_ja"] not in aliases \
                    and nodes[nid]["name_ja"] != t["term"]:
                aliases.append(nodes[nid]["name_ja"])
        entries.append({
            "term": t["term"], "reading": t["reading"], "aliases": aliases,
            "kind": "辞書語", "category": t["category"], "grade": t["grade"],
            "definition": t["definition"], "notes": t["notes"],
            "detail_ref": t["detail_ref"],
            "technique_node_ids": ids,
            "merged_node_ids": [i for i in ids if merged.get(i) == t["term"]],
            "technique_relation": t["technique_relation"],
            "relation_note": t["relation_note"],
            "rewritten_2026_12_11": t["rewritten"], "rewrite_note": t["rewrite_note"],
            "sort_key": sort_key(t["reading"], "term:" + t["term"]),
        })

    # 既存語からリンクされたノード（逆引き）
    linked_from = {}
    for e in entries:
        for nid in e["technique_node_ids"]:
            linked_from.setdefault(nid, []).append(e["term"])

    for nid, n in nodes.items():
        if nid in merged:
            continue
        r = readings[nid]
        p = path_of(nid)
        entries.append({
            "term": n["name_ja"], "reading": r["reading"],
            "aliases": n.get("aliases") or [],
            "kind": "技術", "category": p[0] if p else "全体",
            "grade": "技術の概念定義（集計には測定条件が別途必要）",
            "definition": n["definition_ja"], "notes": "",
            "detail_ref": "技術マップ",
            "technique_node_ids": [nid], "merged_node_ids": [nid],
            "technique_relation": "技術そのもの",
            "relation_note": "",
            "hierarchy": p, "level": n["level"],
            "name_en": n.get("name_en"), "name_es": n.get("name_es"),
            "fm_attributes": n.get("fm_attributes") or [],
            "relations": n.get("relations") or [],
            "sources": n.get("sources") or [],
            "linked_from_terms": linked_from.get(nid, []),
            "sort_key": r["sort_key"],
        })

    entries.sort(key=lambda e: e["sort_key"])

    # 検証
    covered = [i for e in entries for i in e["merged_node_ids"]]
    assert sorted(covered) == sorted(nodes), (
        f"ノード網羅が崩れている: {len(covered)} vs {len(nodes)}")
    assert entries == sorted(entries, key=lambda e: e["sort_key"])
    for e in entries:
        for nid in e["technique_node_ids"]:
            assert nid in nodes, nid
        assert all("ぁ" <= c <= "ん" or c == "ー" for c in e["reading"]), e

    out = {
        "title": "チーム共通サッカー言語リスト（あいうえお順）",
        "version": "2026-12-11",
        "note": ("2026-12-11ユーザー指示で、技術マインドマップ全883ノードを漏れなく載せ、"
                 "リスト全てをあいうえお順にした。既存語と同一概念のノード18件は既存項目へ統合。"
                 "規則・測定規約・詳細は football-language.md、技術の階層は football-technique-map.json。"
                 "技術項目は概念の定義であり、集計用語として使うときは測定条件を別に固定する。"
                 "新語追加はユーザーのみ（この一括収載はユーザーの明示指示）。"),
        "sort_rule": load(MAPDIR / "readings-2026-12-11.json")["rules_note"],
        "entry_count": len(entries),
        "dictionary_term_count": sum(1 for e in entries if e["kind"] == "辞書語"),
        "technique_node_count": len(nodes),
        "merged_node_count": len(merged),
        "entries": entries,
    }
    (TPL / "football-language.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # 技術マップ側へ逆リンクを書き戻す
    term_of = {}
    for e in entries:
        for nid in e["merged_node_ids"]:
            term_of[nid] = e
    for n in tmap["nodes"]:
        e = term_of[n["id"]]
        n["reading"] = readings[n["id"]]["reading"]
        n["language_term"] = e["term"]
        n["language_relation"] = ("同一概念として辞書項目へ統合"
                                  if e["kind"] == "辞書語" else "技術項目として収載")
        n["language_linked_from"] = linked_from.get(n["id"], [])
    tmap["note"] = ("技術分類の資料。2026-12-11ユーザー指示で全ノードをチーム共通サッカー言語"
                    "（templates/football-language.json / football-language-terms.md）へ収載し、"
                    "相互リンクした。各ノードの language_term が言語リスト側の項目名。"
                    "以後の新語追加はユーザーのみ。")
    (MAPDIR / "football-technique-map.json").write_text(
        json.dumps(tmap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # 人間用MD
    rows = ["あ行", "か行", "さ行", "た行", "な行", "は行", "ま行", "や行", "ら行", "わ行"]
    by_row = {r: [] for r in rows}
    for e in entries:
        by_row[row_of(e["reading"])].append(e)
    lines = [
        "# チーム共通サッカー言語リスト（あいうえお順）",
        "",
        f"全{len(entries)}項目（辞書語{out['dictionary_term_count']}＋技術"
        f"{len(entries)-out['dictionary_term_count']}。技術マップ883ノードのうち"
        f"{len(merged)}件は既存語と同一概念のためその項目へ統合し、漏れはない）。",
        "2026-12-11ユーザー指示：技術マインドマップとリンクさせ、技術で説明できる語は",
        "定義を書き換え、含まれていなかった技術を全て載せ、リスト全てをあいうえお順にする。",
        "",
        "- 規則・格付け・測定規約・詳細は [football-language.md](football-language.md) が正本。",
        "  定義が食い違う場合はこのリストの定義が正である。",
        "- AI用正本は [football-language.json](football-language.json)。"
        "技術の階層・出典は `../football-technique-map/football-technique-map.json`。",
        "- 並びは読み（ひらがな）で決める。カタカナはひらがな化、英字・数字は読みに展開"
        "（GK＝じーけー、1対1＝いちたいいち、3人目＝さんにんめ、xG＝えっくすじー）、",
        "  記号は除く。同音では清音→濁音→半濁音、大書き→小書き、長音は母音表記の後。"
        "詳細と機械検証は `../football-technique-map/readings-2026-12-11.py`。",
        "- 技術項目は概念の定義である。集計用語として使うときは、範囲・距離・時間などの",
        "  測定条件を別に固定する（条件なしで「成立した」と書かない）。",
        "- 同名で別概念の項目は、区分と階層で区別する"
        "（例：ブロック＝守備の段階／シュートを身体で止める個人技術）。",
        "- このファイルは `football-language-build.py` の生成物。直接編集せず、"
        "入力JSONを直して再生成する。",
        "",
        "件数：" + "／".join(f"{r}{len(by_row[r])}" for r in rows),
        "",
    ]
    for r in rows:
        lines += [f"## {r}（{len(by_row[r])}項目）", ""]
        for e in by_row[r]:
            head = f"- **{e['term']}**（{e['reading']}）"
            if e["aliases"]:
                head += f"［別名：{'、'.join(e['aliases'])}］"
            if e["kind"] == "辞書語":
                head += f"〔{e['category']}・{e['grade']}〕{e['definition']}"
                lines.append(head)
                if e["notes"]:
                    lines.append(f"  - 注：{e['notes']}")
                lines.append(
                    f"  - 技術との関係：{e['technique_relation']}。"
                    f"{e['relation_note']} リンク："
                    + "、".join(f"`{i}`" for i in e["technique_node_ids"])
                    + f"（詳細：football-language.md {e['detail_ref']}）")
            else:
                en_es = "／".join(x for x in [e.get("name_en"), e.get("name_es")] if x)
                head += f"〔技術・{e['category']}〕{e['definition']}"
                lines.append(head)
                sub = f"  - 階層：{' ＞ '.join(e['hierarchy'])}（`{e['technique_node_ids'][0]}`）"
                if en_es:
                    sub += f"　{en_es}"
                if e["linked_from_terms"]:
                    sub += f"　辞書語からのリンク：{'、'.join(e['linked_from_terms'])}"
                lines.append(sub)
        lines.append("")
    (TPL / "football-language-terms.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"entries={len(entries)} dict={out['dictionary_term_count']} "
          f"tech_entries={len(entries)-out['dictionary_term_count']} merged={len(merged)}")
    print("／".join(f"{r}{len(by_row[r])}" for r in rows))
    print("先頭:", [(e['term'], e['reading']) for e in entries[:3]])
    print("末尾:", [(e['term'], e['reading']) for e in entries[-3:]])


if __name__ == "__main__":
    sys.exit(main())
