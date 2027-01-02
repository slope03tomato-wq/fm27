#!/usr/bin/env python3
"""Q-1266 型B測定: C-36 Otakeドリブルのゾーン別・最寄り相手距離での層別（2026-12-20夜）。

問い（候補台帳 C-36）: Otake のドリブル成功率 0.673（49件、束F再集計）が
攻撃陣で最も低いのは、ファイナルサードで勝負して失う分＝局面の難しさの
側か、それとも条件を揃えても残る差か。

使う明細: play-xvd-2026-12-15.json の dribbles（閾値5m、fmlens 10試合、
ノジマ808件・相手667件）。新規のフレーム測定はしない（既存明細の範囲）。
選手名は replay-*.json の players から pid で引く（束Fと同じ経路）。

層の切り方（すべて既存定義。結果を見る前にここで固定）:
- 終点サード: end_zone の第1要素（自陣サード／ミドルサード／ファイナルサード）
- 終点レーン: end_zone の第2要素（左ワイド／左ハーフスペース／中央／
  右ハーフスペース／右ワイド）＝5レーン定義そのまま
- 終点プレッシャー帯: press_band（xVD定義の終点フレーム最寄り相手距離
  <3m／3〜6m／6m以上）
- 交差: サード×プレッシャー帯
- 補助: 距離帯 dist_band（5-10m／10-20m／20m超）、ファイナルサード内の
  エリア内／エリア外（end_zone 第3要素）
※ 明細に開始位置（受ける位置）は無いため、位置の層別は終点ゾーンで行う。
  これは留保として明記する。

成功率の分母: 成功判定可能な件数（xVD原定義）。Otake は49件全件が判定
可能だったため、全件分母の 0.673（束Fの置き方）と一致する。

対照: ノジマ全体／ノジマ（Otake除く）／主要3人合算（Sasai・Kitahara・
Hamada）／3人個別。各層で Otake の率と対照の率を並べ、あわせて各群の
層への分布（構成比）を出す。

標準化チェック: ノジマ（Otake除く）の「サード×プレッシャー帯」別成功率
（セル母数が10未満の場合はサード別の率へ畳む）を Otake の構成に当てた
期待成功率を出し、実測 0.673 と比べる。

判定の置き方（結果を見る前に固定）:
- 期待率と実測の差が 0.05 以内 → 「条件でほぼ消える」
- 差が 0.10 以上 → 「条件を揃えても残る」
- その間、または主要層の件数が不足 → 「部分的に残る／分けられない」
進級・項目化の最終判断はしない（候補の段階の範囲まで）。

出力: c36-otake-dribble-stratification-2026-12-20.json
再実行: python3 c36-otake-dribble-stratification-2026-12-20.py
"""
import collections, glob, json, pathlib

BASE = pathlib.Path(__file__).resolve().parent
XVD = json.loads((BASE / "play-xvd-2026-12-15.json").read_text(encoding="utf-8"))
DR = XVD["results"]["閾値5m"]["dribbles"]

name_of = {}
for p in sorted(glob.glob(str(BASE / "data/2029-30/fmlens/replay-*.json"))):
    dd = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    for pl in dd["players"]:
        name_of[pl["id"]] = pl["name"]

def short(nm):
    return nm.split()[-1] if nm else nm

def rate(rows):
    det = [r for r in rows if r["success"] is not None]
    if not det:
        return dict(n=len(rows), det=0, succ=0, rate=None)
    s = sum(1 for r in det if r["success"])
    return dict(n=len(rows), det=len(det), succ=s, rate=round(s / len(det), 3))

def third(r):
    return r["end_zone"].split("-")[0]

def lane(r):
    return r["end_zone"].split("-")[1]

def area(r):
    parts = r["end_zone"].split("-")
    return parts[2] if len(parts) > 2 else None

THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]
LANES = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]
PRESS = ["<3m", "3-6m", "6m以上"]
DBAND = ["5-10m", "10-20m", "20m超"]

nojima = [r for r in DR if r["side"] == "ノジマ"]
for r in nojima:
    r["player"] = short(name_of.get(r["pid"], str(r["pid"])))
otake = [r for r in nojima if r["player"] == "Otake"]
others = [r for r in nojima if r["player"] != "Otake"]
trio_names = ["Sasai", "Kitahara", "Hamada"]
trio = [r for r in nojima if r["player"] in trio_names]
GROUPS = {"Otake": otake, "ノジマ全体": nojima, "ノジマ(Otake除く)": others,
          "主要3人合算": trio,
          **{n: [r for r in nojima if r["player"] == n] for n in trio_names}}

def stratify(keyfn, order):
    out = {}
    for gname, grows in GROUPS.items():
        tab = {}
        for k in order:
            rows = [r for r in grows if keyfn(r) == k]
            if rows:
                e = rate(rows)
                e["share"] = round(len(rows) / len(grows), 3) if grows else None
                tab[k] = e
        out[gname] = tab
    return out

layers = {
    "終点サード": stratify(third, THIRDS),
    "終点レーン": stratify(lane, LANES),
    "終点プレッシャー帯": stratify(lambda r: r["press_band"], PRESS),
    "距離帯": stratify(lambda r: r["dist_band"], DBAND),
    "ファイナル内エリア": stratify(
        lambda r: area(r) if third(r) == "ファイナルサード" else "対象外",
        ["エリア内", "エリア外"]),
}
# サード×プレッシャー交差（Otake と Otake除く のみ）
cross = {}
for gname, grows in (("Otake", otake), ("ノジマ(Otake除く)", others), ("主要3人合算", trio)):
    tab = {}
    for t in THIRDS:
        for pb in PRESS:
            rows = [r for r in grows if third(r) == t and r["press_band"] == pb]
            if rows:
                tab[f"{t}|{pb}"] = rate(rows)
    cross[gname] = tab

# 標準化: Otake除くの サード×プレッシャー率（セル det<10 はサード率へ畳む）を Otake 構成へ
ref_cross = cross["ノジマ(Otake除く)"]
ref_third = {t: rate([r for r in others if third(r) == t]) for t in THIRDS}
exp_succ = 0.0
for r in otake:
    key = f"{third(r)}|{r['press_band']}"
    cell = ref_cross.get(key)
    if cell and cell["det"] >= 10 and cell["rate"] is not None:
        p = cell["rate"]
    else:
        p = ref_third[third(r)]["rate"]
    exp_succ += p
expected = round(exp_succ / len(otake), 3) if otake else None
actual = rate(otake)["rate"]
gap = round(actual - expected, 3) if expected is not None else None
if gap is not None and abs(gap) <= 0.05:
    verdict = "条件でほぼ消える（標準化の差が0.05以内）"
elif gap is not None and gap <= -0.10:
    verdict = "条件を揃えても残る（標準化しても実測が0.10以上低い）"
else:
    verdict = "部分的に残る／分けられない（標準化の差が中間、または層の件数不足）"

overall = {g: rate(rows) for g, rows in GROUPS.items()}
out = dict(
    task="Q-1266 C-36型B測定: Otakeドリブルのゾーン別・最寄り相手距離での層別",
    source="play-xvd-2026-12-15.json dribbles（閾値5m、10試合）",
    definition=("層=終点サード／終点レーン（5レーン）／終点プレッシャー帯"
                "（終点フレームの最寄り相手距離 <3m／3-6m／6m以上、xVD既存定義）。"
                "成功率の分母は判定可能件数。明細に開始位置は無いため位置の"
                "層別は終点ゾーンで行った（留保）。"),
    overall=overall,
    layers=layers,
    cross_third_x_press=cross,
    standardization=dict(reference="ノジマ(Otake除く)のサード×プレッシャー帯別成功率（セル判定可能10件未満はサード率へ畳む）",
                         otake_actual=actual, expected_under_otake_mix=expected,
                         gap=gap, verdict_within_candidate_stage=verdict),
    otake_rows=[dict(date=r["date"], opponent=r["opponent"], dist=r["dist"],
                     dist_band=r["dist_band"], press_band=r["press_band"],
                     end_zone=r["end_zone"], success=r["success"], xvd=r["xvd"])
                for r in otake],
)
(BASE / "c36-otake-dribble-stratification-2026-12-20.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

print("== 全体 ==")
for g, e in overall.items():
    print(f"  {g}: n={e['n']} det={e['det']} succ={e['succ']} rate={e['rate']}")
for lname, tab in layers.items():
    print(f"== {lname} ==")
    for g, cells in tab.items():
        print(" ", g, {k: (v['det'], v['rate'], v['share']) for k, v in cells.items()})
print("== サード×プレッシャー ==")
for g, cells in cross.items():
    print(" ", g, {k: (v['det'], v['rate']) for k, v in cells.items()})
print("== 標準化 ==", out["standardization"])
