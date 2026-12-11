#!/usr/bin/env python3
"""Q-043 相手指示(OI)の効きの設計と基礎率（2026-12-11夜）。

判定はしない。OIは9試合を通じて設定を変えた対照が無く（決定C）、
指定/無指定は役割・場所・局面とほぼ一体だからである。本集計の主成果は
「ゾーンを揃えた層に母数が残るか」「揃えても何が残るか」「既存明細で
測れない量は何か」を分母つきで固定すること。

土台（再抽出なし）:
- night-phenomena-scan-2026-12-11.json receptions 8,780行（9試合、
  オープンプレー完了パス種別7＋クロス種別12、セットプレー除外区間方式
  FORMAT.md第9節4、接触=完了+1フレーム第9節19、座標18項 lx+=自チームの
  左・ay+=攻撃、レーン境界 |lx|<=9.16 中央 / <=20.16 ハーフスペース）。
- defender_m = 受領瞬間の最寄りフィールド守備者距離（GK除外）。
  nearest_def_m はGK込みなので主指標にしない。
- パス9,778行（night-zone-scan）は未完了を含むが最寄り距離は完了受領と
  同系統で、守備者の軌跡列を持たないため本集計では分母に足さない。

ポジション同定（限界が本丸）:
- デコーダ（fmlens_metadata.py）の登録ポジションを使う。ただしOIが
  当たるのは相手の布陣上の枠（DFCL/DMCL/MFCL等）で、保持時/非保持時の
  アサインメントは9試合とも全員空（fmlens-attribute-decoder-2026-12-11.md）。
  登録は本職の代理にすぎず、右本職の左起用・途中出場の枠ずれを含む。
- 監査（tactic-engine-audit-2026-12-11.md）のOI表への写像:
  DC=プレスもマークも無指定（DFC/DFCL/DFCR）/
  DL・DR・WBL・WBR・ML・MR=プレスのみ / AML・AMR・AMC・ST=両方。
  DM・MCは判別不能: 単独DMCはマーク厳しく・DMCL/DMCRは無指定、
  単独MFCは無指定・MFCL/MFCRはマーク厳しく、で登録だけでは
  布陣の枚数が分からない。無理に振り分けず別枠に置く。
- GK登録と平均位置群GK（receiver_group）は除外し、食い違い件数を残す。

測れない量（既存明細に列が無い）:
- 5秒以内の寄せ（守備者距離の時間変化）、プレス開始距離（寄せ始めの
  距離・速度）。regain_5s は「5秒以内の保持交代」であって寄せではない。
  名前を付け替えて使わない。フレーム再抽出が要る（設計は .md）。

出力: oi-effect-pilot-2026-12-11.json（行明細＋全表）と図1点 .png。
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metadata as fm

CAT = {"DC": "無指定(DC)", "DL": "プレスのみ(ワイド)", "DR": "プレスのみ(ワイド)",
       "WBL": "プレスのみ(ワイド)", "WBR": "プレスのみ(ワイド)",
       "ML": "プレスのみ(ワイド)", "MR": "プレスのみ(ワイド)",
       "AML": "プレス+マーク(AM/ST)", "AMR": "プレス+マーク(AM/ST)",
       "AMC": "プレス+マーク(AM/ST)", "ST": "プレス+マーク(AM/ST)",
       "DM": "判別不能(DM/MC)", "MC": "判別不能(DM/MC)"}
CATS = ["無指定(DC)", "プレスのみ(ワイド)", "プレス+マーク(AM/ST)", "判別不能(DM/MC)"]
THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]
LANES = ["中央", "ハーフスペース", "ワイド"]

R = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text())
matches = {m["date"]: m for m in R["matches"]}
reg = {}
for p in sorted((BASE / "data/2029-30/fmlens").glob("*.fmlens")):
    d = p.name[:10]
    for pl in fm.latest_metadata(p)["players"]:
        reg[(d, pl["playerId"])] = (pl["position"],
            (pl.get("profile") or {}).get("potentialAbility") or 0)

def lane3(lx):
    return "中央" if abs(lx) <= 9.16 else "ハーフスペース" if abs(lx) <= 20.16 else "ワイド"

diag = collections.Counter(); rows = []
for r in R["receptions"]:
    got = reg.get((r["date"], r["receiver_id"]))
    if got is None: diag["登録ポジション不明"] += 1; continue
    pos, pa = got
    if pa > 200:
        # 異常レコード(PA>200)は能力値だけでなく登録ポジションも壊れている:
        # Otake=GK、相手8人は全員AMCかGK（2026-12-11夜 本集計で確認）。分類に使わない
        diag[f"異常レコード除外_{r['side']}_登録{pos}"] += 1; continue
    if pos == "GK" or r["receiver_group"] == "GK":
        diag[f"GK除外_{r['side']}"] += 1
        if (pos == "GK") != (r["receiver_group"] == "GK"):
            diag[f"GK食い違い_{r['side']}_登録{pos}_群{r['receiver_group']}"] += 1
        continue
    if pos not in CAT: diag[f"写像外_{pos}"] += 1; continue
    rows.append(dict(date=r["date"], opponent=r["opponent"], beleza=r["beleza"],
        side=r["side"], minute=r["minute"], type=r["type"], receiver_id=r["receiver_id"],
        receiver=r["receiver"], registered=pos, category=CAT[pos],
        receiver_group=r["receiver_group"], lx=r["lx"], ay=r["ay"], third=r["third"],
        lane5=r["lane5"], lane3=lane3(r["lx"]), defender_m=r["defender_m"],
        defender_group=r["defender_group"], facing=r["facing"],
        regain_5s=r["regain_5s"], loss_10s=r["loss_10s"], loss_sec=r["loss_sec"],
        retreat_5s=r["retreat_5s"]))

def q(v, p):
    v = sorted(v); return round(v[min(len(v)-1, int(p*len(v)))], 2) if v else None

def summ(s):
    if not s: return dict(n=0)
    d = [r["defender_m"] for r in s]
    return dict(n=len(s), player_matches=len({(r["date"], r["receiver_id"]) for r in s}),
        matches=len({r["date"] for r in s}),
        defender_m=dict(median=round(st.median(d), 2), q1=q(d,.25), q3=q(d,.75),
                        mean=round(st.mean(d), 2)),
        le3=dict(k=sum(x <= 3 for x in d), pct=round(100*sum(x <= 3 for x in d)/len(s), 1)),
        le6=dict(k=sum(x <= 6 for x in d), pct=round(100*sum(x <= 6 for x in d)/len(s), 1)),
        regain_5s=dict(k=sum(r["regain_5s"] for r in s),
                       pct=round(100*sum(r["regain_5s"] for r in s)/len(s), 1)),
        loss_10s_pct=round(100*sum(r["loss_10s"] for r in s)/len(s), 1),
        ay_median=round(st.median(r["ay"] for r in s), 1),
        abs_lx_median=round(st.median(abs(r["lx"]) for r in s), 1),
        defender_group=dict(collections.Counter(r["defender_group"] for r in s)))

opp = [r for r in rows if r["side"] == "相手"]
noj = [r for r in rows if r["side"] == "ノジマ"]

tables = {}
for label, pool in (("相手", opp), ("ノジマ_役割幾何の対照", noj)):
    tables[label] = dict(
        overall={c: summ([r for r in pool if r["category"] == c]) for c in CATS},
        zones={f"{t}{l}": {c: summ([r for r in pool if r["category"] == c
                and r["third"] == t and r["lane3"] == l]) for c in CATS}
               for t in THIRDS for l in LANES})

# 揃えた層の母数: 9ゾーンと、縦10m帯×レーン3の細かい層
def support(pool, keyfn):
    cells = collections.defaultdict(lambda: collections.Counter())
    for r in pool: cells[keyfn(r)][r["category"]] += 1
    out = {}
    for a, b in (("無指定(DC)", "プレスのみ(ワイド)"),
                 ("無指定(DC)", "プレス+マーク(AM/ST)"),
                 ("無指定(DC)", "判別不能(DM/MC)")):
        both = {k: dict(v) for k, v in cells.items() if v[a] and v[b]}
        out[f"{a} 対 {b}"] = dict(
            cells_total=len(cells), cells_both_present=len(both),
            cells_both_ge30=sum(1 for v in both.values() if v[a] >= 30 and v[b] >= 30),
            cells_both_ge50=sum(1 for v in both.values() if v[a] >= 50 and v[b] >= 50),
            rows_a_in_shared=sum(v[a] for v in both.values()),
            rows_a_total=sum(v[a] for v in cells.values()),
            rows_b_in_shared=sum(v[b] for v in both.values()),
            rows_b_total=sum(v[b] for v in cells.values()),
            detail={str(k): v for k, v in sorted(both.items(), key=lambda x: str(x[0]))})
    return out

overlap = dict(
    zones9=support(opp, lambda r: r["third"] + r["lane3"]),
    ay10m_x_lane3=support(opp, lambda r: (math.floor(r["ay"]/10)*10, r["lane3"])))

# ゾーン標準化（幾何だけ揃えたら何が残るかの記述。因果ではない）:
# DCの9ゾーン分布を重みに、DCが1件以上いるゾーンだけで <=6m 率を比べる
def standardized(pool):
    dc = [r for r in pool if r["category"] == "無指定(DC)"]
    w = collections.Counter(r["third"]+r["lane3"] for r in dc)
    out = {}
    for c in CATS:
        num = den = 0.0; used = []
        for z, wz in w.items():
            s = [r for r in pool if r["category"] == c and r["third"]+r["lane3"] == z]
            if len(s) < 10: continue
            num += wz * sum(r["defender_m"] <= 6 for r in s)/len(s); den += wz; used.append(z)
        out[c] = dict(le6_pct_zone_standardized=round(100*num/den, 1) if den else None,
                      zones_used=used, dc_weight_covered=f"{int(den)}/{len(dc)}")
    return out

# 登録と実位置の代理の食い違い（選手×試合の平均受領位置）
pm = collections.defaultdict(list)
for r in opp: pm[(r["date"], r["receiver_id"])].append(r)
proxy = []
for (d, pid), s in pm.items():
    proxy.append(dict(date=d, receiver_id=pid, receiver=s[0]["receiver"],
        registered=s[0]["registered"], category=s[0]["category"], n=len(s),
        mean_lx=round(st.mean(r["lx"] for r in s), 1),
        mean_ay=round(st.mean(r["ay"] for r in s), 1), group=s[0]["receiver_group"]))
mismatch = dict(
    player_matches=len(proxy),
    dc_mean_abs_lx_gt20=sum(1 for x in proxy if x["registered"] == "DC" and abs(x["mean_lx"]) > 20.16),
    dc_total=sum(1 for x in proxy if x["registered"] == "DC"),
    wide_mean_abs_lx_le9=sum(1 for x in proxy if x["category"] == "プレスのみ(ワイド)" and abs(x["mean_lx"]) <= 9.16),
    wide_total=sum(1 for x in proxy if x["category"] == "プレスのみ(ワイド)"),
    few_receptions_lt10=sum(1 for x in proxy if x["n"] < 10))

out = dict(definition=__doc__, diag=dict(diag),
    denominators=dict(receptions_all=len(R["receptions"]), kept=len(rows),
        opponent=len(opp), nojima=len(noj),
        opponent_by_registered=dict(collections.Counter(r["registered"] for r in opp)),
        opponent_type12_cross=sum(1 for r in opp if r["type"] == 12),
        opponent_dc_by_date=dict(collections.Counter(r["date"] for r in opp if r["registered"] == "DC")),
        opponent_by_date=dict(collections.Counter(r["date"] for r in opp))),
    tables=tables, overlap=overlap,
    zone_standardized=dict(相手=standardized(opp), ノジマ=standardized(noj)),
    opponent_by_registered_summary={k: summ([r for r in opp if r["registered"] == k])
        for k in sorted({r["registered"] for r in opp})},
    proxy_check=mismatch, player_match_proxy=proxy, rows=rows)
(BASE / "oi-effect-pilot-2026-12-11.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

# 図1点: 左=9ゾーンの母数（揃う層はどこか）、右=同ゾーンの最寄り守備者中央値
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"
zones = [f"{t}{l}" for t in THIRDS for l in LANES]
short = [z.replace("サード", "").replace("ハーフスペース", "HS").replace("ファイナル", "ファイナル") for z in zones]
colors = ["#888888", "#2a7fbe", "#d94f30", "#e0a800"]
fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True)
for j, c in enumerate(CATS):
    ns = [tables["相手"]["zones"][z][c]["n"] for z in zones]
    md = [tables["相手"]["zones"][z][c].get("defender_m", {}).get("median") for z in zones]
    y = [i + (j-1.5)*0.19 for i in range(len(zones))]
    axes[0].barh(y, ns, height=0.18, color=colors[j], label=c)
    for yi, n in zip(y, ns):
        if n: axes[0].text(n+6, yi, str(n), va="center", fontsize=7)
    pts = [(m, yi) for m, yi, n in zip(md, y, ns) if m is not None and n >= 10]
    axes[1].scatter([p[0] for p in pts], [p[1] for p in pts], color=colors[j], s=42, label=c)
axes[0].set_yticks(range(len(zones))); axes[0].set_yticklabels(short, fontsize=9)
axes[0].invert_yaxis(); axes[0].set_xlabel("相手の受領回数（分母）", fontsize=9)
axes[0].set_title("揃えた層に母数は残るか（受領ゾーン×登録カテゴリ）", fontsize=10)
axes[0].set_xlim(0, 540); axes[0].grid(axis="x", alpha=.3)
axes[1].set_xlabel("受領瞬間の最寄りフィールド守備者距離 中央値 m（n>=10の層のみ）", fontsize=9)
axes[1].set_title("同じゾーンでも役割差は消えない＝OIの効きとは読めない", fontsize=10)
axes[1].grid(axis="x", alpha=.3); axes[1].legend(fontsize=8, loc="lower right")
fig.suptitle("Q-043 OI基礎率（9試合・相手受領、登録ポジション代理、判定なし）", fontsize=12)
fig.tight_layout(); fig.savefig(BASE / "oi-effect-pilot-2026-12-11.png", dpi=160)

print(json.dumps(dict(diag=dict(diag), den=out["denominators"], proxy=mismatch,
    std=out["zone_standardized"]), ensure_ascii=False, indent=1))
for label in tables:
    print("\n==", label)
    for c, s in tables[label]["overall"].items(): print(c, s)
    for z in zones:
        print(z, {c: (tables[label]["zones"][z][c]["n"],
                      tables[label]["zones"][z][c].get("defender_m", {}).get("median"),
                      tables[label]["zones"][z][c].get("ay_median")) for c in CATS})
for k, v in overlap.items():
    print("\n", k)
    for a, b in v.items(): print(a, {x: y for x, y in b.items() if x != "detail"})
