#!/usr/bin/env python3
"""試合後・固定観測の照合（2026-12-11 Q-033、手順書 postmatch-fixed-observation-2026-12-11.md の付属）。

読み取り専用。既存明細JSONを一切書き換えない。
  python3 postmatch-fixed-observation-check-2026-12-11.py status
      再判定の約束の現在値を明細から機械集計し、「次の1試合で届くか」を
      算術の上限（1試合の区間数・既存9試合の1試合最大）で判定する。推測しない。
  python3 postmatch-fixed-observation-check-2026-12-11.py dry-run 2029-10-24
      指定試合の行を各明細から外し、足し直して件数と行の集合が戻るか照合する
      （新規1試合分の追加が日付キーで分離できることの試し実行）。
  python3 postmatch-fixed-observation-check-2026-12-11.py new-match 2029-10-27
      試合後、抽出済み明細に新規試合の行が入ったか／既存9試合分の件数が
      動いていないかを照合する（追加後の検算用）。
約束の正本は analysis-data-index.md §2・§3 と fixed-observation-backlog-2026-12-11.md。
母数待ち項目の途中の小さいセルは出さない（F-22の方向別被xG等は本書でも出さない）。
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
BASELINE = ["2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26",
            "2029-10-07","2029-10-13","2029-10-20","2029-10-24"]
def J(p): return json.loads((BASE/p).read_text(encoding="utf-8"))
def dig(d, *ks):
    for k in ks: d = d[k]
    return d

# (項目, 明細ファイル, 行の所在) — 全行に date があることを2026-12-11に機械確認済み
SOURCES = [
 ("T-01 被クロス","metric-definition-audit-2026-12-11.json",("detail","crosses")),
 ("T-02/T-17/T-19 1分単位区間","minute-bins-canonical-2026-12-11.json",("rows",)),
 ("T-04 相手エリア進入局面","nightly-gates-t04-t09-2026-12-10.json",("detail","box_seqs")),
 ("F-05 奪取局面","f05-window-fixed-2026-12-11.json",("segments",)),
 ("T-09 相手GKロング","t09-gk-long-s16-2026-12-11.json",("rows",)),
 ("T-10 Tomoe右ワイド受領","daytime-t10-t11-2026-12-11.json",("t10_detail",)),
 ("T-10 上流条件(除外後)","t10-upstream-2026-12-11.json",("detail",)),
 ("T-11 コーナー","daytime-t10-t11-2026-12-11.json",("t11","detail")),
 ("T-11 基準線(自軍)","t11-baseline-2026-12-11.json",("own_baseline_detail",)),
 ("T-12 GK起点ノジマ","t12-recovery-contrast-2026-12-11.json",("rows","ノジマ")),
 ("T-12 GK起点相手","t12-recovery-contrast-2026-12-11.json",("rows","相手")),
 ("F-13 相手保持(除外後)","t20-cross-conditions-f13-subs-2026-12-11.json",("F-13C","rows")),
 ("T-20D クロス条件","t20-cross-conditions-f13-subs-2026-12-11.json",("T-20D","rows")),
 ("F-14 相手行","f14-rows-forwardness-2026-12-11.json",("rows_opponent",)),
 ("F-14 自軍鏡像","f14-rows-forwardness-2026-12-11.json",("rows_own_mirror",)),
 ("T-16 ノジマ保持","t16-rows-sub-ids-2026-12-11.json",("rows",)),
 ("共通 全保持局面の開始と継続","sequence-start-and-duration-2026-12-11.json",("rows",)),
 ("T-18 Otake受領","daytime-f15-t18-2026-12-11.json",("t18","reception_records")),
 ("T-18 Otakeシュート","daytime-f15-t18-2026-12-11.json",("t18","shots","detail")),
 ("T-18 判断点","t18-otake-not-chosen-2026-12-11.json",("rows",)),
 ("T-20 進入者あり261","t20-261-entries-canonical-2026-12-11.json",("records",)),
 ("T-20 起点側分母","t20-origin-denominator-2026-12-11.json",("records_main",)),
 ("T-21材料 喪失(今夜Q-012)","night-phenomena-scan-2026-12-11.json",("transitions",)),
 ("候補・右SB 受領(今夜Q-012)","night-phenomena-scan-2026-12-11.json",("receptions",)),
]
_cache={}
def rows_of(f, ks):
    if f not in _cache: _cache[f]=J(f)
    return dig(_cache[f], *ks)

def dry_run(date):
    ok=True; print(f"試し実行: {date} の行を外して足し直す（読み取り専用）")
    for name,f,ks in SOURCES:
        rows=rows_of(f,ks)
        assert all("date" in r for r in rows), (name,"dateなし行")
        held=[r for r in rows if r["date"]==date]; rest=[r for r in rows if r["date"]!=date]
        back=rest+held
        same = len(back)==len(rows) and collections.Counter(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in back)==collections.Counter(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rows)
        ok &= same
        print(f"  {name}: 全{len(rows)}行 − {date}分{len(held)}行 = {len(rest)}行 → 足し直し{len(back)}行 {'一致' if same else '不一致!'}")
    print("結果:", "全明細で件数・行の集合が戻った" if ok else "不一致あり（止めて原因を見る）")
    return ok

def new_match(date):
    print(f"追加後の検算: 新規 {date} の行と、既存9試合分の不変")
    for name,f,ks in SOURCES:
        rows=rows_of(f,ks); c=collections.Counter(r["date"] for r in rows)
        other={d:n for d,n in c.items() if d not in BASELINE and d!=date}
        print(f"  {name}: 新規{c.get(date,0)}行 / 既存9試合{sum(c.get(d,0) for d in BASELINE)}行"
              + (f" / 想定外の日付 {other}" if other else "")
              + ("  ← 新規0行。抽出漏れか、その試合に該当なし（理由を記録）" if not c.get(date) else ""))

def per_match_max(rows, pred=lambda r: True):
    c=collections.Counter(r["date"] for r in rows if pred(r))
    return max(c.values()) if c else 0, dict(sorted(c.items()))

def status():
    bins=rows_of("minute-bins-canonical-2026-12-11.json",("rows",))
    bins_per=collections.Counter(r["date"] for r in bins)
    one=max(bins_per.values())  # 1試合の区間数の実測最大（算術上限の目安）
    out=[]
    def add(item,promise,now,need,verdict,note=""):
        out.append((item,promise,now,need,verdict,note))
    sasai_abs=sum(1 for r in bins if not r["sasai_on"])
    t17=sum(1 for r in bins if r["sasai_on"] and not r["hazekawa_on"])
    kiryu=sum(1 for r in bins if r["kiryu_on"])
    add("T-02","Sasai不在150分",f"{sasai_abs}区間",150-sasai_abs,
        "届かない" if sasai_abs+one<150 else "算術的には可能",
        f"1試合の区間数は実測最大{one}。全欠場でも{sasai_abs+one}区間")
    add("T-17","Hazekawa不在(Sasai出場)300分超",f"{t17}区間",301-t17,
        "届かない" if t17+one<301 else "算術的には可能", f"全欠場でも{t17+one}区間")
    add("T-19","Kiryu出場300分超",f"{kiryu}区間",301-kiryu,
        "届かない" if kiryu+one<301 else "算術的には可能", f"フル出場でも{kiryu+one}区間")
    shots=rows_of("daytime-f15-t18-2026-12-11.json",("t18","shots","detail"))
    mx,pm=per_match_max(shots)
    add("T-18","Otakeシュート30本",f"{len(shots)}本",30-len(shots),
        "既存の1試合最大では届かない" if len(shots)+mx<30 else "可能",
        f"試合別{pm}・1試合最大{mx}本。あと{30-len(shots)}本を1試合は実測の{round((30-len(shots))/mx,1)}倍")
    add("F-05","3試合追加後の主表で卒業判定","追加0試合",3,"届かない","仙台で1/3。主表は回さず明細を足すだけ")
    add("T-12","次3試合の再集計と合わせる","追加0試合",3,"届かない","仙台で1/3。TI-07の判定もしない")
    tr=rows_of("night-phenomena-scan-2026-12-11.json",("transitions",))
    keys=list(tr[0].keys())
    side=[k for k in keys if k in ("team","side","losing_team","who")]
    mx,_=per_match_max(tr)
    add("T-21","新規喪失800回級(ノジマ)またはシーズン終わり","新規0回（発見840回/9試合）",800,
        "届かない",f"両軍合計でも1試合最大{mx}回（明細{len(tr)}行、側の列{side}）")
    scan=J("daytime-phenomena-scan-2026-12-11.json")
    add("F-22","新規スローイン150本級以降の最初の喪失系再集計に相乗り","新規0本（発見132本/9試合）",150,
        "届かない","1試合約15本の発生率。未達のうち方向別被xGは出さない（本数だけ数える）")
    ent=rows_of("t20-261-entries-canonical-2026-12-11.json",("records",))
    add("T-20小仮説2","新規分の20度以上・走って前向きでない（10局面級が目安）",
        f"新規0局面（発見{len(ent)}局面中、該当セルは9試合で6局面）",10,"届かない",
        "境界を下げて母数を作らない。12セルへ足すだけ")
    add("T-20小仮説1","リード3〜14mの新規分確認","新規0局面（発見: パス・クロス160局面）","—",
        "1試合では判定しない","帯別に足すだけ。確認は新規分が溜まってから")
    f14=rows_of("f14-rows-forwardness-2026-12-11.json",("rows_opponent",))
    behind=[r for r in f14 if str(r.get("score","")).find("ビハインド")>=0 or r.get("score_state")=="ビハインド"]
    dates=sorted({r["date"] for r in behind}) if behind else []
    add("F-14","他の相手でビハインドになった母数",f"ビハインド{len(behind)}局面・試合{dates}","—",
        "**仙台で先制されれば標本が初めて増える**（判定はまだ）",
        "スコア列の実値で数えた。1試合増えても交絡は解けないが、記録の価値は今夜いちばん高い")
    for i,p,n in [("T-01","シーズン終わりの一括再集計","相手クロス128本"),
                  ("F-13","シーズン終わり（84分の境を置き直す）","相手942局面"),
                  ("T-16","シーズン終わり","ノジマ958局面"),
                  ("T-04","母数待ち（判定中心37局面）","254局面→37局面"),
                  ("T-09","約束の数値なし（下流は母数待ち）","131本"),
                  ("T-10","約束の数値なし（今夜・上流条件測定済み）","331回→除外後316回"),
                  ("T-11","基準線は今夜作成済み、判定は母数待ち","回収15本/基準線59局面"),
                  ("候補・右SB","未承認。約束なし（発見標本181回）","181回")]:
        add(i,p,n,"—","足すだけ","")
    print(f"1試合の区間数（実測）: {dict(sorted(bins_per.items()))}\n")
    for r in out:
        print(f"{r[0]} | 約束: {r[1]} | 現在: {r[2]} | あと: {r[3]} | 次の1試合: {r[4]}" + (f" | {r[5]}" if r[5] else ""))

if __name__=="__main__":
    cmd=sys.argv[1] if len(sys.argv)>1 else "status"
    if cmd=="status": status()
    elif cmd=="dry-run": sys.exit(0 if dry_run(sys.argv[2] if len(sys.argv)>2 else "2029-10-24") else 1)
    elif cmd=="new-match": new_match(sys.argv[2])
    else: print(__doc__); sys.exit(2)
