#!/usr/bin/env python3
"""未解決項目レポート全18件を、テンプレート（make_unresolved_reports.py の
item_md() 構造: §1定義・分母／§2現在の観察／§3仮説／§4検証状況／§5卒業条件／
§6シーズン中の扱い）に厳密に従う一体の資料へ再構成する（ユーザー指示 2026-12-10）。

追記方式（§7・§8・§9…の継ぎ足し）をやめ、蓄積した内容
（2D確認の進捗、深掘り、多手段アプローチ、対照分析）を
テンプレートの各節へ統合する。再実行しても結果が変わらない作りにする。
"""
import pathlib
import re

BASE = pathlib.Path(__file__).resolve().parent
IDS = [f"U-{i:02d}" for i in range(1, 20) if i != 3]


def split_sections(text):
    """## N. 見出し で分割し、(header, {番号: (見出し, 本文)}) を返す。"""
    parts = re.split(r"^## (\d+)\.\s*(.*)$", text, flags=re.M)
    header = parts[0]
    secs = {}
    for i in range(1, len(parts), 3):
        secs[int(parts[i])] = (parts[i + 1].strip(), parts[i + 2].strip())
    return header, secs


def split_subsections(body):
    """### 見出し で分割し、(前文, {見出し: 本文}) を返す。"""
    parts = re.split(r"^###\s*(.*)$", body, flags=re.M)
    pre = parts[0].strip()
    subs = {}
    for i in range(1, len(parts), 2):
        subs[parts[i].strip()] = parts[i + 1].strip()
    return pre, subs


def strip_blockquote_intro(body):
    lines = [l for l in body.splitlines() if not l.startswith(">")]
    return "\n".join(lines).strip()


def rebuild(uid):
    path = BASE / f"{uid}.md"
    text = path.read_text(encoding="utf-8")
    header, secs = split_sections(text)

    base = {n: secs[n][1] for n in range(1, 7) if n in secs}
    extra = {n: secs[n][1] for n in secs if n >= 7}

    obs_extra = []      # §2 へ
    hyp_extra = []      # §3 へ
    ver_extra = []      # §4 へ

    for n in sorted(extra):
        body = strip_blockquote_intro(extra[n])
        title = secs[n][0]
        if "2D確認の進捗" in title:
            # 冒頭の実施経緯は1文に圧縮して残す
            ver_extra.append(("2D確認の進捗（2026-12-10）", body))
        elif "深掘り" in title:
            _, subs = split_subsections(body)
            for key, val in subs.items():
                if key.startswith("追加の内訳"):
                    obs_extra.append((key, val))
                elif key.startswith("仮説の分岐"):
                    ver_extra.append((key, val))
                elif key.startswith("議論の論点"):
                    ver_extra.append((key, val))
                else:
                    ver_extra.append((key, val))
        elif "多手段アプローチ" in title:
            _, subs = split_subsections(body)
            for key, val in subs.items():
                if key.startswith("追加した仮説") or key.startswith("追加した考え方"):
                    hyp_extra.append(val)
                elif key.startswith("手段ごとの当て方"):
                    ver_extra.append(("解決への手段（多手段アプローチ、2026-12-10）", val))
                else:
                    ver_extra.append((key, val))
            # 手段マップ図は§4の先頭材料として差し込む
            m = re.search(r"!\[手段マップ\]\(visuals/[^)]+\)", body)
            if m:
                ver_extra.insert(0, ("__FIG__", m.group(0)))
        else:
            ver_extra.append((title, body))

    out = [header.rstrip(), ""]
    out.append("## 1. 定義・分母\n")
    out.append(base.get(1, "") + "\n")

    out.append("## 2. 現在の観察\n")
    obs = base.get(2, "")
    for key, val in obs_extra:
        obs += f"\n\n### {key}\n\n{val}"
    out.append(obs + "\n")

    out.append("## 3. 仮説\n")
    hyp = base.get(3, "")
    for val in hyp_extra:
        hyp += "\n\n" + val
    out.append(hyp + "\n")

    out.append("## 4. 検証状況\n")
    ver = base.get(4, "")
    fig = ""
    blocks = []
    for key, val in ver_extra:
        if key == "__FIG__":
            fig = val
        else:
            blocks.append((key, val))
    if fig:
        ver += f"\n\n{fig}"
    for key, val in blocks:
        ver += f"\n\n### {key}\n\n{val}"
    out.append(ver + "\n")

    out.append("## 5. 卒業条件\n")
    out.append(base.get(5, "") + "\n")
    out.append("## 6. シーズン中の扱い\n")
    out.append(base.get(6, "") + "\n")

    new_text = "\n".join(out)
    path.write_text(new_text, encoding="utf-8")
    # 検証: 節が1〜6のみで順序どおりか
    found = [int(m.group(1)) for m in re.finditer(r"^## (\d+)\.", new_text, re.M)]
    assert found == [1, 2, 3, 4, 5, 6], (uid, found)
    return uid


def main():
    done = [rebuild(uid) for uid in IDS]
    print("rebuilt:", done)


if __name__ == "__main__":
    main()
