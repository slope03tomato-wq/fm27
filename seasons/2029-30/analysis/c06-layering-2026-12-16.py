#!/usr/bin/env python3
"""C-06 層別 (Q-240、型B): レストディフェンス下流の非対称を、既存2束の明細行の
再集計だけで分ける。新規の物差し・新規集計枠は作らない。

使う明細:
  - ノジマのロスト: rest-defense-measurement-2026-12-15.json の rows (880件)
  - 相手のロスト:   c06-rest-defense-mirror-2026-12-15.json の rows (891件)
層別:
  1. ロスト位置のレーン帯 (|ball_lx|: 中央<=9.16m / ハーフスペース<=20.16m / ワイド)
     ※入口レーンの定義 (FORMAT第9節) と同じ境界。左右は両束で基準が違うため帯だけ使う。
  2. サード × レーン帯
  3. ロスト前の保持セグメントの長さ seg_seconds (両軍合算の三分位で 短い/中/長い)
     ※これは「ロスト後の進む速さ」ではなく、ロストのされ方 (保持の長さ) の層別。
下流指標は既存行の reached_ft / opp_shots / conceded_xg をそのまま使う。
ロスト後の到達速度と人数回復は既存行に無いため、本測定では扱わない (留保に明記)。
"""
import json, pathlib, statistics as st

BASE = pathlib.Path(__file__).resolve().parent
nj = json.loads((BASE / "rest-defense-measurement-2026-12-15.json").read_text(encoding="utf-8"))["rows"]
op = json.loads((BASE / "c06-rest-defense-mirror-2026-12-15.json").read_text(encoding="utf-8"))["rows"]


def lane_band(lx):
    a = abs(lx)
    return "中央" if a <= 9.16 else "ハーフスペース" if a <= 20.16 else "ワイド"


def agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(n=n,
                reached_pct=round(100 * sum(r["reached_ft"] for r in rows) / n, 1),
                shot_pct=round(100 * sum(1 for r in rows if r["opp_shots"] > 0) / n, 1),
                xg_per_loss=round(sum(r["conceded_xg"] for r in rows) / n, 4))


def layer(rows, keyfn):
    out = {}
    for r in rows:
        out.setdefault(keyfn(r), []).append(r)
    return {k: agg(v) for k, v in sorted(out.items())}


allseg = sorted(r["seg_seconds"] for r in nj + op)
q1, q2 = allseg[len(allseg) // 3], allseg[2 * len(allseg) // 3]


def seg_band(s):
    return "短い" if s <= q1 else "中" if s <= q2 else "長い"


result = dict(
    title="C-06 層別: ロスト位置 (レーン帯・サード) とロスト前の保持の長さで下流を分ける",
    date="2026-12-16",
    population=dict(nojima_losses=len(nj), opponent_losses=len(op)),
    seg_tercile_cuts=dict(q1=q1, q2=q2),
    by_lane=dict(nojima=layer(nj, lambda r: lane_band(r["ball_lx"])),
                 opponent=layer(op, lambda r: lane_band(r["ball_lx"]))),
    by_third_lane=dict(
        nojima=layer(nj, lambda r: f"{r['ball_third']}×{lane_band(r['ball_lx'])}"),
        opponent=layer(op, lambda r: f"{r['ball_third']}×{lane_band(r['ball_lx'])}")),
    by_seg=dict(nojima=layer(nj, lambda r: seg_band(r["seg_seconds"])),
                opponent=layer(op, lambda r: seg_band(r["seg_seconds"]))),
    overall=dict(nojima=agg(nj), opponent=agg(op)),
)
(BASE / "c06-layering-2026-12-16.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=1))
