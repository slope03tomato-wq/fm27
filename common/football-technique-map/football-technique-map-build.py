#!/usr/bin/env python3
"""サッカー全技術マインドマップの人間可読版 md を正本 JSON から再生成する。

使い方:
  python3 football-technique-map-build.py
    同じフォルダの football-technique-map.json を読み、
    football-technique-map.md を書き出す（引数で入出力パスを変更可）。

並び順について（重要）:
  兄弟ノードの掲載順は正本 JSON には保持されていない（nodes 配列は id 順で、
  実際の掲載順は編集上の判断で決められたもの）。そのため本スクリプトは、
  既存の football-technique-map.md から現在の掲載順を読み取って引き継ぎ、
  内容（名前・定義・FM能力値・出典）は全て JSON から描く。
  JSON にあって既存 md に無い新規ノードは、親の子の末尾に
  nodes 配列の順序で付け足される。既存 md にあって JSON に無い id は無視する。

生成規則（2026-12-24、Q-1323 で既存 md の形式を逆算して固定）:
  - 木は parent で復元し、深さ優先で辿る。
  - level 0 は `##`、level 1 は `###` の見出しにし、定義は次行に置く
    （見出しの直後は空行→定義行→空行）。
  - level 2 以上は箇条書き。字下げは (level - 2) * 2 スペース。
  - 項目の形: 名前（英名 / スペイン語名） `id` — 定義 〔FM: 能力値〕 〔出典: ...〕
    - スペイン語名が null のときは英名のみを括弧に入れる。
    - FM 能力値が空のときは 〔FM: ...〕 を付けない。
    - 出典は sources の各要素をそのまま「 ／ 」でつなぐ。
      sources が空のノードには 〔出典なし〕 と明記する。
  - aliases と relations は md には載せない（JSON 側でのみ保持）。
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "football-technique-map.json"
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "football-technique-map.md"


def names_part(node):
    en = node.get("name_en") or ""
    es = node.get("name_es")
    return f"{en} / {es}" if es else en


def fm_part(node):
    attrs = node.get("fm_attributes") or []
    return f" 〔FM: {', '.join(attrs)}〕" if attrs else ""


def sources_part(node):
    sources = node.get("sources") or []
    if not sources:
        return " 〔出典なし〕"
    return " 〔出典: " + " ／ ".join(sources) + "〕"


def sibling_order(nodes, children, order_hint):
    """order_hint（既存 md の id 出現順）に従った兄弟順を返す。

    hint に無い子は nodes 配列順で末尾に回す。
    """
    pos = {nid: i for i, nid in enumerate(order_hint)}
    arr_pos = {n["id"]: i for i, n in enumerate(nodes)}
    ordered = {}
    for parent, kids in children.items():
        ordered[parent] = sorted(
            kids, key=lambda k: (pos.get(k, float("inf")), arr_pos[k])
        )
    return ordered


def render(data, order_hint):
    nodes = data["nodes"]
    by_id = {n["id"]: n for n in nodes}
    children = defaultdict(list)
    roots = []
    for n in nodes:
        if n.get("parent"):
            children[n["parent"]].append(n["id"])
        else:
            roots.append(n["id"])
    ordered = sibling_order(nodes, children, order_hint)
    root_order = [r for r in order_hint if r in set(roots)] + [
        r for r in roots if r not in set(order_hint)
    ]

    lines = [
        "# サッカー全技術マインドマップ（階層版）",
        "",
        f"全{data['node_count']}ノード。正本は `football-technique-map.json`。"
        "これは技術分類の資料であり、共通サッカー言語への新語追加ではない。",
        "",
    ]

    def visit(nid):
        node = by_id[nid]
        level = node["level"]
        label = f"{node['name_ja']}（{names_part(node)}） `{node['id']}`"
        body = f"{node['definition_ja']}{fm_part(node)}{sources_part(node)}"
        if level == 0:
            lines.extend([f"## {label}", "", body, ""])
        elif level == 1:
            lines.extend([f"### {label}", "", body, ""])
        else:
            indent = "  " * (level - 2)
            lines.append(f"{indent}- **{node['name_ja']}**（{names_part(node)}） `{node['id']}` — {body}")
        for kid in ordered.get(nid, []):
            visit(kid)

    for r in root_order:
        visit(r)
    return "\n".join(lines) + "\n"


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    order_hint = []
    if DST.exists():
        text = DST.read_text(encoding="utf-8")
        order_hint = [
            i for i in re.findall(r"`([a-z0-9_.]+)`", text)
            if i != "football-technique-map.json"
        ]
    DST.write_text(render(data, order_hint), encoding="utf-8")
    print(f"wrote {DST} from {SRC}: {data['node_count']} nodes")


if __name__ == "__main__":
    main()
