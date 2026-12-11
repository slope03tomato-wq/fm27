#!/usr/bin/env python3
"""Q-092 クロス完了の相手構成分離（2026-12-11夜）

定義（事前固定、新規探索なし）:
- 母数=Q-084オープンプレークロス274本（ノジマ174/相手100）、完了=行き先「完了」。
  Q-086明細を正とし、Q-084明細と日付+tick+行き先の一致をassert。
- 深さ帯=既存4帯に25m超6本を16.5m以上へ合算（6m以内/6〜11/11〜16.5/16.5m以上）。
- 深さ揃え=直接標準化（基準=両軍合算の帯構成、全試合版とベレーザ除外版で別基準）
  ＋反対側の帯別率を当てた期待本数。帯の率は小母数なのでp値・判定は作らない。
- 試合別=9試合、ベレーザ2試合除外、1試合抜き（LOMO）の範囲。
- スコア・時間帯はノジマ分のみ（T-20D列。相手分に無い列は推測で埋めない）。
- 決定C維持、判定不変。既存JSONのみ、数秒。
"""
import json, collections, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

F = os.path.dirname(os.path.abspath(__file__))
for cand in ["Noto Sans CJK JP", "Noto Sans JP", "IPAGothic", "TakaoGothic"]:
    if any(cand in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand; break

rows = json.load(open(f"{F}/completed-cross-conditions-2026-12-11.json"))["rows"]
base = json.load(open(f"{F}/cross-destination-census-2026-12-11.json"))["rows"]
assert len(rows) == len(base) == 274
key = lambda r: (r["date"], r["tick"], r["side"])
bm = {key(r): r for r in base}
assert all(key(r) in bm and bm[key(r)]["destination"] == r["destination"] for r in rows)
assert collections.Counter(r["side"] for r in rows) == {"ノジマ": 174, "相手": 100}

BANDS = ["6m以内", "6〜11m", "11〜16.5m", "16.5m以上"]
def band(r): return "16.5m以上" if r["depth_band"] in ("16.5〜25m", "25m超") else r["depth_band"]
def cn(rs):
    return {"completed": sum(r["destination"] == "完了" for r in rs), "n": len(rs),
            "gk_out": sum(r["destination"] in ("GK", "外") for r in rs),
            "rate": round(sum(r["destination"] == "完了" for r in rs)/len(rs), 4) if rs else None}
def by_side(rs): return {s: cn([r for r in rs if r["side"] == s]) for s in ("ノジマ", "相手")}

dates = sorted(set(r["date"] for r in rows))
matches = []
for d in dates:
    rs = [r for r in rows if r["date"] == d]
    matches.append({"date": d, "opponent": rs[0]["opponent"], "beleza": rs[0]["beleza"],
                    **{s: {**cn([r for r in rs if r["side"] == s]),
                           "bands": {b: cn([r for r in rs if r["side"] == s and band(r) == b]) for b in BANDS},
                           "destinations": dict(collections.Counter(r["destination"] for r in rs if r["side"] == s))}
                       for s in ("ノジマ", "相手")}})

def standardize(rs):
    ref = {b: sum(band(r) == b for r in rs) for b in BANDS}
    out = {"reference_bands": ref, "bands": {}, "standardized_rate": {}, "expected_at_other_rates": {}}
    rates = {}
    for s in ("ノジマ", "相手"):
        out["bands"][s] = {b: cn([r for r in rs if r["side"] == s and band(r) == b]) for b in BANDS}
        rates[s] = {b: (out["bands"][s][b]["completed"]/out["bands"][s][b]["n"] if out["bands"][s][b]["n"] else None) for b in BANDS}
        out["standardized_rate"][s] = round(sum(rates[s][b]*ref[b] for b in BANDS)/sum(ref.values()), 4)
    for s, o in (("ノジマ", "相手"), ("相手", "ノジマ")):
        out["expected_at_other_rates"][s] = round(sum(rates[o][b]*out["bands"][s][b]["n"] for b in BANDS), 2)
    return out

nonb = [r for r in rows if not r["beleza"]]
lomo = {d: by_side([r for r in rows if r["date"] != d]) for d in dates}
noj = [r for r in rows if r["side"] == "ノジマ"]
def score_time(rs):
    t = lambda r: "0〜30分" if r["minute"] < 30 else "30〜60分" if r["minute"] < 60 else "60分以降"
    return {"score": {k: cn([r for r in rs if r.get("t20d", {}).get("score") == k]) for k in ("リード", "同点", "ビハインド")},
            "time": {k: cn([r for r in rs if t(r) == k]) for k in ("0〜30分", "30〜60分", "60分以降")}}

res = {"title": "Q-092 クロス完了の相手構成分離", "definitions": __doc__.strip(),
       "overall": by_side(rows), "beleza_only": by_side([r for r in rows if r["beleza"]]),
       "beleza_excluded": by_side(nonb), "matches": matches, "lomo": lomo,
       "depth_all": standardize(rows), "depth_beleza_excluded": standardize(nonb),
       "nojima_score_time_all": score_time(noj),
       "nojima_score_time_beleza_excluded": score_time([r for r in noj if not r["beleza"]]),
       "rows": [{**r, "band4": band(r)} for r in rows]}
res["deep_vs_rest"] = {lab: {s: {"6m以内": cn([r for r in rs if r["side"] == s and band(r) == "6m以内"]),
        "6m超": cn([r for r in rs if r["side"] == s and band(r) != "6m以内"])} for s in ("ノジマ", "相手")}
    for lab, rs in (("all", rows), ("beleza_excluded", nonb))}
res["nojima_score_x_time_beleza_excluded"] = {sc: {f"{lo}分〜": cn([r for r in noj if not r["beleza"]
    and r["t20d"]["score"] == sc and lo <= r["minute"] < hi]) for lo, hi in ((0,30),(30,60),(60,200))}
    for sc in ("リード", "同点")}
json.dump(res, open(f"{F}/cross-composition-2026-12-11.json", "w"), ensure_ascii=False, indent=1)

# 図: 試合別完了/分母、深さ帯別（全/ベレーザ除外）
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
labels = [m["date"][5:] + ("\nベレーザ" if m["beleza"] else "") for m in matches]
x = range(len(matches))
for i, s, c in [(0, "ノジマ", "#2456a6"), (1, "相手", "#c0392b")]:
    axes[0].bar([v + (i-.5)*.38 for v in x], [m[s]["n"] for m in matches], .38, color=c, alpha=.25)
    axes[0].bar([v + (i-.5)*.38 for v in x], [m[s]["completed"] for m in matches], .38, color=c, label=s)
    for v, m in zip(x, matches):
        axes[0].text(v+(i-.5)*.38, m[s]["n"]+.5, f'{m[s]["completed"]}/{m[s]["n"]}', ha="center", fontsize=7)
axes[0].set_xticks(list(x)); axes[0].set_xticklabels(labels, fontsize=8)
axes[0].set_title("試合別 完了（濃）/クロス（薄）"); axes[0].legend(fontsize=8); axes[0].set_ylim(0, 32)
for ax, (k, ttl) in zip(axes[1:], [("depth_all", "深さ帯別 全9試合"), ("depth_beleza_excluded", "深さ帯別 ベレーザ除外7試合")]):
    for i, (s, c) in enumerate([("ノジマ", "#2456a6"), ("相手", "#c0392b")]):
        bs = res[k]["bands"][s]
        ax.bar([v+(i-.5)*.38 for v in range(4)], [(bs[b]["rate"] or 0)*100 for b in BANDS], .38, color=c, label=s)
        for v, b in enumerate(BANDS):
            ax.text(v+(i-.5)*.38, (bs[b]["rate"] or 0)*100+1, f'{bs[b]["completed"]}/{bs[b]["n"]}', ha="center", fontsize=8)
    ax.set_xticks(range(4)); ax.set_xticklabels(BANDS, fontsize=9); ax.set_title(ttl)
    ax.set_ylabel("完了率 %"); ax.set_ylim(0, 42); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{F}/cross-composition-2026-12-11.png", dpi=150)
print(json.dumps({k: res[k] for k in res if k not in ("rows", "definitions", "matches")}, ensure_ascii=False, indent=1))
for m in matches: print(m["date"], m["opponent"][:12], m["beleza"], m["ノジマ"]["completed"], m["ノジマ"]["n"], m["相手"]["completed"], m["相手"]["n"], "GK外", m["ノジマ"]["gk_out"], m["相手"]["gk_out"])
