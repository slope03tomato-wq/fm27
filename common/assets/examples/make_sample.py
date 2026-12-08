"""Confirmation samples for presentation.py (asset-stock figures).

Generates two 1920x1080 sample slides next to this script:
  sample-final-third.png  cropped breakdown view (x 60-105m)
  sample-full-pitch.png   full-pitch view (default)
Sample positions are schematic only, not measured data. Numbers are
position numbers (real shirt numbers unconfirmed), names are labels.
Run: python3 make_sample.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from presentation import render_pitch_figure  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

final_third = render_pitch_figure(
    kicker="要素ストック確認用サンプル（模式図）",
    title="ノジマ右ワイドは条件ゾーンへ入ってから上げる",
    view="final-third-entry",
    players=[
        {"name": "Tomoe", "number": 7, "team": "nojima", "pos": (96, 58), "label_offset": (46, 30)},
        {"name": "Shimabukuro", "number": 2, "team": "nojima", "pos": (86, 60)},
        {"name": "Sasai", "number": 10, "team": "nojima", "pos": (88, 40)},
        {"name": "Otake", "number": 9, "team": "nojima", "pos": (99, 34), "label_offset": (-70, -6)},
        {"name": "Viklund", "number": 11, "team": "nojima", "pos": (98, 16)},
        {"name": "Tochitani", "number": 3, "team": "opponent", "pos": (94, 55)},
        {"name": "Nagashima", "number": 6, "team": "opponent", "pos": (98, 44)},
        {"name": "Hammond", "number": 5, "team": "opponent", "pos": (100, 29), "label_offset": (-30, -14)},
        {"name": "Peña", "number": 1, "team": "gk", "pos": (103, 34)},
    ],
    ball=(97, 59),
    zones=[(100, 48, 105, 56)],
    arrows=[((96, 58), (102, 52), "cross"), ((88, 40), (96, 57), "pass")],
    notes=["条件ゾーン：金ハッチは深さ5m以内×中央から14–22mを実寸で描く",
           "切り取り端：金の破線は切り取り位置で、ピッチラインではない",
           "選手表示：静止画は名前ラベル＋番号。番号はポジション番号"],
    footer="模式図（実測ではない）",
)
final_third.save(os.path.join(HERE, "sample-final-third.png"))

full = render_pitch_figure(
    kicker="要素ストック確認用サンプル（模式図）",
    title="ノジマは全面表示で両チームの距離感を示す",
    view="full",
    players=[
        {"name": "Iwasaki", "number": 1, "team": "nojima", "pos": (6, 34)},
        {"name": "Kitahara", "number": 3, "team": "nojima", "pos": (30, 10)},
        {"name": "Shimabukuro", "number": 2, "team": "nojima", "pos": (30, 58)},
        {"name": "Barreiros", "number": 6, "team": "nojima", "pos": (44, 41), "label_offset": (0, 34)},
        {"name": "Sasai", "number": 10, "team": "nojima", "pos": (58, 36)},
        {"name": "Otake", "number": 9, "team": "nojima", "pos": (68, 34)},
        {"name": "Smothers", "number": 9, "team": "opponent", "pos": (40, 34)},
        {"name": "Ito", "number": 10, "team": "opponent", "pos": (62, 18)},
        {"name": "Sakakibara", "number": 11, "team": "opponent", "pos": (62, 50)},
        {"name": "Peña", "number": 1, "team": "gk", "pos": (100, 34)},
    ],
    ball=(58, 37),
    arrows=[((42, 34), (57, 36), "pass"), ((68, 34), (80, 34), "run")],
    footer="模式図（実測ではない）／全面ピッチが既定",
)
full.save(os.path.join(HERE, "sample-full-pitch.png"))
print("saved sample-final-third.png / sample-full-pitch.png")
