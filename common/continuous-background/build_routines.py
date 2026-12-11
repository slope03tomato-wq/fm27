#!/usr/bin/env python3
"""昼・夜ルーティンのcron本文を共通テンプレート1本から生成する。

2026-12-11ユーザー指示「夜ルーティンと昼ルーティンの文言は時間以外全て揃えてね」。
routine-template.md の {START} {FOCUS_END} {SUMMARY_START} {END} だけを差し替え、
routine-day.md / routine-night.md を書き出す。--check は、時間を伏せた両本文が
完全に一致することと、テンプレートに未置換の穴が残っていないことを機械照合する。
cron本文を変えるときはテンプレートを直してこれを実行し、両cronへ反映する。
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "routine-template.md"
TIMES = {
    "day":   {"START": "09:00", "FOCUS_END": "11:00", "SUMMARY_START": "16:00", "END": "17:00"},
    "night": {"START": "22:00", "FOCUS_END": "00:00", "SUMMARY_START": "05:00", "END": "06:00"},
}

def build(name, tpl):
    out = tpl
    for k, v in TIMES[name].items():
        out = out.replace("{" + k + "}", v)
    return out

def main():
    tpl = TEMPLATE.read_text(encoding="utf-8")
    bodies = {n: build(n, tpl) for n in TIMES}
    for n, b in bodies.items():
        left = re.findall(r"\{[A-Z_]+\}", b)
        assert not left, f"{n}: 未置換の穴 {left}"
        (HERE / f"routine-{n}.md").write_text(b, encoding="utf-8")
    # 時間以外一致の照合: 各本文の差し替え時刻を穴の名前へ戻すとテンプレートに戻るか。
    # 時刻は本文中の固定事実(18:40等)と重ならない値だけを使っていることを前提に、
    # 長い順・出現箇所を数えて戻す。
    for n, b in bodies.items():
        back = b
        for k, v in TIMES[n].items():
            assert back.count(v) == tpl.count("{" + k + "}"), (n, k, back.count(v), tpl.count("{" + k + "}"))
            back = back.replace(v, "{" + k + "}")
        assert back == tpl, f"{n}: 時間以外がテンプレートと違う"
    print("OK: 昼・夜の本文は時間以外完全に一致")
    for n in TIMES:
        t = TIMES[n]
        print(f"  {n}: {t['START']} 会議+重点 → {t['FOCUS_END']} バックグラウンド → {t['SUMMARY_START']} まとめ → {t['END']} 連絡  ({len(bodies[n])}字)")

if __name__ == "__main__":
    main()
