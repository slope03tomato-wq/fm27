#!/usr/bin/env python3
"""Q-114 作業時間材料: 今夜(2026-12-11 22:00 JST以降)の件別時間表を機械集計する。

出所は3つだけ。新規の推測は入れない。
1. continuous-background/queue.json : done_at(秒精度)・status・priority・result・notes
   ※ claimed_at は complete/release で None に消えるため、完了件の claim 時刻はここに無い。
2. continuous-background/log.md     : claim/release/complete の行(分精度)。claim 時刻の正本。
3. 各件の成果物 md の記載            : 「開始…／終了…」「作業時間: …〜…」等(分精度・自己申告)

定義:
- 対象 = done_at >= 2026-12-11T22:00+09:00 の完了件。running/blocked/pending は別表。
- claim→完了記録 = その件の「完了直前の最後の claim」(log、分精度)から done_at まで。
  claim が複数ある件は回数と全 claim 時刻を併記する(継続件・stale 戻し・再 claim を隠さない)。
- 文書記載 = result 中の files/…md を順に読み、最初に取れた開始/終了の組。取れなければ空欄。
- 差 = (claim→完了記録の分) - (文書記載の分)。どちらか欠ければ空欄。

05:00 凍結後に再実行すれば最終値になる。work-time-estimates.md 自体は触らない。
"""
import json, re, statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
FILES = Path(__file__).resolve().parent
NIGHT = datetime(2026, 12, 11, 22, 0, tzinfo=JST)
NOW = datetime.now(JST)

queue = json.loads((FILES / "continuous-background/queue.json").read_text(encoding="utf-8"))
items = queue["items"]

# ---- log.md: - 2026-12-11 22:00 claim Q-012 P1 ... ----
LOG_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (claim|release|complete|add|block|unblock|reprioritize) (Q-\d+)\b")
events = {}
for line in (FILES / "continuous-background/log.md").read_text(encoding="utf-8").splitlines():
    m = LOG_RE.match(line)
    if not m:
        continue
    t = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    events.setdefault(m.group(3), []).append((t, m.group(2)))

# ---- 文書記載の開始/終了 ----
D = r"(\d{4}-\d{2}-\d{2})[ ]?(\d{2}:\d{2})"
PATTERNS = [
    # 開始2026-12-12 02:35 JST／終了2026-12-12 02:41 JST / 開始 2026-12-12 00:21 JST／終了 2026-12-12 00:25
    re.compile(r"開始[ :：]?" + D + r"\s*JST\s*[／/]\s*終了[ :：]?" + D),
    # 開始2026-12-11 22:16 JST、終了22:21 / 所要時間: 開始2026-12-11 09:01 JST、終了09:14
    re.compile(r"開始[ :：]?" + D + r"\s*JST[、,／/]\s*終了[ :：]?(\d{2}:\d{2})"),
    # 作業時間: 2026-12-11 22:16〜22:21 JST / 作業時間 2026-12-12 02:59〜03:03
    re.compile(r"(?:作業時間|所要時間)[ :：]*" + D + r"\s*[〜~\-–]\s*(?:(\d{4}-\d{2}-\d{2})[ ]?)?(\d{2}:\d{2})"),
    # 2026-12-11 22:16〜22:21 JST（約5分）型の裸の区間(作業時間の語の近くにあるものだけ後段で使う)
    re.compile(r"(?:開始|作業|実測)[^\n]{0,12}" + D + r"\s*[〜~]\s*(\d{2}:\d{2})"),
]

def _dt(date, hm):
    return datetime.strptime(f"{date} {hm}", "%Y-%m-%d %H:%M").replace(tzinfo=JST)

def _fix(start, end):
    if end < start:  # 日跨ぎで終了日が省略された形
        end += timedelta(days=1)
    return start, end

def doc_times(result):
    """result 中の md を順に読み、(開始, 終了, 出所ファイル) を返す。無ければ None。"""
    paths = re.findall(r"files/([A-Za-z0-9_./\-]+\.md)", result or "")
    for rel in paths:
        p = FILES / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for idx, pat in enumerate(PATTERNS):
            for m in pat.finditer(text):
                g = m.groups()
                try:
                    if idx == 0:
                        s, e = _dt(g[0], g[1]), _dt(g[2], g[3])
                    elif idx == 2:
                        s = _dt(g[0], g[1]); e = _dt(g[2] or g[0], g[3])
                    else:
                        s = _dt(g[0], g[1]); e = _dt(g[0], g[2])
                except ValueError:
                    continue
                s, e = _fix(s, e)
                # 今夜の区間として妥当なものだけ(過去作業の引用・試合時刻を拾わない)
                if NIGHT - timedelta(hours=2) <= s <= NOW and timedelta(0) <= e - s <= timedelta(hours=8):
                    return s, e, rel
    return None

def mins(td):
    return td.total_seconds() / 60

def fmt_t(t):
    return t.strftime("%m-%d %H:%M") if t else "—"

rows = []
for it in items:
    done = datetime.fromisoformat(it["done_at"]) if it.get("done_at") else None
    if not done or done < NIGHT:
        continue
    ev = events.get(it["id"], [])
    claims = [t for t, k in ev if k == "claim" and t >= NIGHT - timedelta(minutes=1) and t <= done]
    last_claim = claims[-1] if claims else None
    wall = mins(done - last_claim) if last_claim else None
    doc = doc_times(it.get("result"))
    doc_min = mins(doc[1] - doc[0]) if doc else None
    rows.append(dict(it=it, done=done, claims=claims, last_claim=last_claim, wall=wall,
                     doc=doc, doc_min=doc_min,
                     releases=[t for t, k in ev if k == "release" and t >= NIGHT]))
rows.sort(key=lambda r: r["done"])

def stats(vals):
    v = sorted(vals)
    if not v:
        return "—"
    return (f"n={len(v)} 中央値{statistics.median(v):.1f}分 平均{statistics.mean(v):.1f}分 "
            f"最短{v[0]:.1f}分 最長{v[-1]:.1f}分 合計{sum(v):.0f}分")

walls = [r["wall"] for r in rows if r["wall"] is not None]
docs = [r["doc_min"] for r in rows if r["doc_min"] is not None]
both = [r for r in rows if r["wall"] is not None and r["doc_min"] is not None]
diffs = [r["wall"] - r["doc_min"] for r in both]
no_claim = [r for r in rows if r["wall"] is None]
no_doc = [r for r in rows if r["doc_min"] is None]
multi = [r for r in rows if len(r["claims"]) > 1]
span = mins(rows[-1]["done"] - NIGHT) if rows else 0

L = []
L.append("# 作業時間材料 2026-12-11夜（Q-114）\n")
L.append(f"集計時点 {NOW.strftime('%Y-%m-%d %H:%M')} JST。対象は 2026-12-11 22:00 JST 以降に完了記録の付いた **{len(rows)}件**。"
         "`work-time-estimates.md` へ記録するための材料で、本書はそのファイルを変更していない。"
         "05:00凍結後に `work-time-materials-2026-12-11.py` を再実行すれば最終値になる。決定C維持。\n")
L.append("## 読み方と限界（数字より先に）\n")
L.append("""- **claim→完了記録は作業時間そのものではない。** claim は統括がキューで確保した時刻で、担当の起動はその後（束ねて claim してから順に起動する分、数分ずれる）。完了記録は担当報告を受けて統括が `complete` を打った時刻で、報告待ち・他件の処理が入る。したがってこの列は**上限側**に出るのが普通で、件ごとの実作業より長い。
- **claimed_at は queue.json に残らない。** `complete`／`release` で None に消えるため、claim 時刻は `log.md`（**分精度**）から取った。done_at は秒精度だが、差の精度は分精度側に律速される。1〜2分の件では丸めが相対的に大きい。
- **文書記載は担当の自己申告・分精度**で、開始の定義（起動直後か、最初のツール実行か）は担当間で揃っていない。取れた件だけを載せ、無い件は空欄のまま推測で埋めていない。成果物が既存ファイルの更新（索引・talk-prep等）の件は、文書内に今夜の区間が無いことが多い。
- **並行作業なので合計は壁時計ではない。** 件別時間の合計を区間の長さで割った値は「平均して何件並んでいたか」の目安にしかならず、人の作業時間の合計でもない。ペース上限の待機（claim しない時間）はどの件の時間にも入っていない。
- **1件の大きさが均一でない。** 新規集計＋図＋明細の束と、既存文書の1行吸収材料が同じ1件として並ぶ。中央値は「今夜の切り方での1件」であって、依頼の種類別の目安にはそのまま使えない。work-time 表へ入れるなら種別を分けてから。
- **継続件と保持件は完了件数に入らない。** Q-009（索引の巡回）と Q-026（承認束・統括保持）は下の別表。Q-009 の巡回は完了記録でなく release の注記に残るため、件別表の合計からは漏れる。
- claim が複数ある件は最後の claim から測り、全 claim 時刻を併記した。stale 自動戻し（3時間 running）や再 claim を含む件は、その分だけ前段の時間が表の外にある。
""")
L.append("## 集計\n")
L.append(f"- claim→完了記録: {stats(walls)}")
L.append(f"- 文書記載の作業区間: {stats(docs)}（取れたのは {len(docs)}/{len(rows)}件）")
if diffs:
    L.append(f"- 両方ある {len(both)}件の差（claim→完了記録 − 文書記載）: 中央値{statistics.median(diffs):+.1f}分 "
             f"平均{statistics.mean(diffs):+.1f}分 範囲{min(diffs):+.1f}〜{max(diffs):+.1f}分。"
             f"claim 側が長い件 {sum(1 for d in diffs if d > 0.5)}件／ほぼ同じ {sum(1 for d in diffs if abs(d) <= 0.5)}件／"
             f"文書側が長い件 {sum(1 for d in diffs if d < -0.5)}件")
L.append(f"- 区間: 22:00 から最後の完了記録（{fmt_t(rows[-1]['done'])}）まで {span:.0f}分。"
         f"件別 claim→完了記録の合計 {sum(walls):.0f}分 ÷ 区間 = {sum(walls)/span:.2f}（並行度の目安。待機区間を含むため、稼働中の並行数より小さく出る）")
L.append(f"- claim が log に無い完了件 {len(no_claim)}件" + ("（" + "、".join(r['it']['id'] for r in no_claim) + "）" if no_claim else ""))
L.append(f"- 文書記載が取れなかった件 {len(no_doc)}件。claim 複数回の件 {len(multi)}件"
         + ("（" + "、".join(f"{r['it']['id']}×{len(r['claims'])}" for r in multi) + "）" if multi else ""))
L.append("\n### 優先順位別（claim→完了記録）\n")
L.append("| 優先順位 | 件数 | 中央値 | 平均 | 最短 | 最長 |")
L.append("|---|---:|---:|---:|---:|---:|")
for p in sorted({r["it"]["priority"] for r in rows}):
    v = [r["wall"] for r in rows if r["it"]["priority"] == p and r["wall"] is not None]
    n = sum(1 for r in rows if r["it"]["priority"] == p)
    L.append(f"| {p} | {n} | {statistics.median(v):.1f}分 | {statistics.mean(v):.1f}分 | {min(v):.1f}分 | {max(v):.1f}分 |" if v else f"| {p} | {n} | — | — | — | — |")
L.append("\n優先順位は作業の種類の代理にしかならない（③には新規集計の束と要約材料が混ざる）。種別別の目安は下の件別表から統括が切り直すのが正確。\n")
longest = sorted([r for r in rows if r["wall"] is not None], key=lambda r: -r["wall"])[:10]
L.append("### 長い方10件（claim→完了記録）\n")
for r in longest:
    L.append(f"- {r['it']['id']} {r['wall']:.1f}分（文書記載 {("%.0f分" % r['doc_min']) if r['doc_min'] is not None else 'なし'}） {r['it']['title']}")
L.append("\n長い件は「作業が重い」と「claim してから起動・記録まで間が空いた」が混ざる。文書記載との差が大きい件は後者を疑う。\n")

L.append("## 件別表（完了記録の順）\n")
L.append("| ID | 順位 | claim | 完了記録 | claim→完了 | 文書記載の区間 | 文書分 | 差 | 件名 |")
L.append("|---|---:|---|---|---:|---|---:|---:|---|")
for r in rows:
    it = r["it"]
    claim_s = fmt_t(r["last_claim"])
    if len(r["claims"]) > 1:
        claim_s += "（全" + "・".join(fmt_t(c) for c in r["claims"]) + "）"
    doc_s = f"{fmt_t(r['doc'][0])}〜{r['doc'][1].strftime('%H:%M')}" if r["doc"] else "—"
    diff = f"{r['wall'] - r['doc_min']:+.1f}" if (r["wall"] is not None and r["doc_min"] is not None) else "—"
    title = it["title"].replace("|", "／")
    L.append(f"| {it['id']} | {it['priority']} | {claim_s} | {r['done'].strftime('%m-%d %H:%M:%S')} | "
             f"{('%.1f分' % r['wall']) if r['wall'] is not None else '—'} | {doc_s} | "
             f"{('%.0f分' % r['doc_min']) if r['doc_min'] is not None else '—'} | {diff} | {title} |")

L.append("\n## 完了していない件（別表）\n")
for it in items:
    if it["status"] == "done":
        continue
    ev = events.get(it["id"], [])
    claims = [t for t, k in ev if k == "claim" and t >= NIGHT - timedelta(minutes=1)]
    rels = [t for t, k in ev if k == "release" and t >= NIGHT]
    L.append(f"- **{it['id']}** {it['status']} P{it['priority']} {it['title']}")
    L.append(f"  - 今夜の claim {len(claims)}回" + ("（" + "・".join(fmt_t(c) for c in claims) + "）" if claims else "")
             + f"／release {len(rels)}回" + ("（" + "・".join(fmt_t(c) for c in rels) + "）" if rels else "")
             + (f"／現在の claimed_at {it['claimed_at']}" if it.get("claimed_at") else ""))
    for n in (it.get("notes") or [])[-4:]:
        L.append(f"  - 注記: {n}")
L.append("""
継続件の巡回時間は注記と release 時刻からしか追えず、巡回ごとの開始は claim 時刻で近似するしかない。
work-time 表へ入れるなら「索引1巡」のような種別として、巡回数と一緒に記録するのが正確。

## work-time 表へ入れるときの提案（統括判断）

- 件別表をそのまま実績行にせず、種別（新規集計の束／生フレーム再生／精査・検算／材料・文面／索引巡回／提出品）に分けて中央値を取り直す。
- 主の数字は文書記載（担当の区間）、claim→完了記録は「依頼から報告できるまで」の上限側として併記する。work-time 表の測り方（依頼受領→報告できる状態）に近いのは後者だが、統括の記録遅れを含む。
- 予測の初期値（1件0.3ポイント等）とは別物なので、時間の目安と使用量の予測を同じ表で混ぜない。
""")
L.append(f"\n生成: `files/work-time-materials-2026-12-11.py`（{NOW.strftime('%Y-%m-%d %H:%M')} JST 実行）。出所は queue.json・log.md・成果物 md の記載のみ。")
out = FILES / "work-time-materials-2026-12-11.md"
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"rows={len(rows)} wall_n={len(walls)} doc_n={len(docs)} both={len(both)}")
print("wall", stats(walls)); print("doc", stats(docs))
if diffs: print(f"diff median={statistics.median(diffs):+.1f} mean={statistics.mean(diffs):+.1f} range={min(diffs):+.1f}..{max(diffs):+.1f}")
print("no_claim", [r['it']['id'] for r in no_claim]); print("multi", [(r['it']['id'],len(r['claims'])) for r in multi])
print("longest", [(r['it']['id'], round(r['wall'],1), r['doc_min']) for r in longest])
