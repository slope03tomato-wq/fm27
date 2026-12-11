#!/usr/bin/env python3
"""Q-081 こぼれのオープンプレー版・記録母数 (2026-12-11夜)。

問い: Q-076で浅いクリアの主成分がクロス・シュートの処理と分かった。
その処理の後、こぼれを攻撃側が拾い直せるのはどれだけか、拾った局面は
どこへ行くか。両軍の分母つきで記録母数として固定する。

定義 (既存束の列だけを使い、新規抽出なし):
- 母数=Q-076主母数267本 (自陣サード発オープンプレー種別24、セットプレー
  除外区間の外) のうち、直前イベントが反対側のクロス/シュートで間隔6秒
  以内 (「反対側クロス/シュート直結」) の68本。全件フィールド選手。
  **これはクロス/シュート全件の分母ではない。** 完了したクロス、GKが
  収めた分、そのまま外へ出た分、種別24以外の処理 (パスでつないだ等) は
  入っていない。「クロスを上げればこぼれが何%」はこの束では言えない。
  言えるのは「種別24の処理が出た場合に、その後どうなるか」まで。
- 直前イベントは最後に記録された球で出所の証明ではない (Q-076の留保
  そのまま。ただしこの層の間隔は3.5秒以内)。
- 攻撃側=クロス/シュートを出した側、守備側=種別24で処理した側。
  Q-064の回収区分 (蹴った側基準の自軍/相手) を守備側/攻撃側へ読み替える。
  回収=処理後の最初のボールイベント (30秒以内)。再開フラグつきは
  外・ファウル経由として分け、攻撃側回収に数えない。
- 行方: (1) 着地から10秒の両軍シュート・再クリア等 (Q-064列)。
  (2) 攻撃側回収分だけQ-068の保持局面 (回収を含む/5秒以内に始まる局面、
  局面なしはそのまま) を (date,tick) で結合し、ファイナルサード到達・
  エリア内イベント・オープンプレーのシュート・終わり方・長さ。
  守備側が保持し直した分の局面はQ-068に無いので追っていない (非対称を明記)。
- T-11 (コーナーこぼれ、セットプレー除外区間の中) とは母数が重ならず、
  合算も率の直接比較もしない。状況 (エリア内人数等) も揃えていない。
  接続は「同じ機序の別記録」まで。
- 同じ9試合の発見標本の切り直し、小母数。判定は動かさず、区間も出さず、
  本数と分母で残す。決定C維持 (記録と検証のみ)。
出力: .json/.png。.mdは手書き。
"""
import collections, json, pathlib, statistics as st
BASE=pathlib.Path(__file__).resolve().parent
STEM="open-play-second-balls-2026-12-11"
Q76=json.loads((BASE/"clearance-origin-2026-12-11.json").read_text(encoding="utf-8"))
Q68=json.loads((BASE/"cb-recovery-possessions-2026-12-11.json").read_text(encoding="utf-8"))
REMAP={"自軍回収":"守備側が保持し直し","相手回収":"攻撃側回収",
       "再開経由・自軍":"再開経由・守備側","再開経由・相手":"再開経由・攻撃側",
       "30秒内イベントなし":"30秒内イベントなし"}
CATS=list(REMAP.values())

def build():
    q68={(r["date"],r["tick"]):r for r in Q68["rows"]}
    rows=[]
    for r in Q76["rows"]:
        if r["origin_coarse"]!="反対側クロス/シュート直結": continue
        r=dict(r)
        r["defender"]=r["side"]
        r["attacker"]="ノジマ" if r["side"]=="相手" else "相手"
        r["source_group"]=r["prev"]["group"]          # クロス/シュート
        r["outcome"]=REMAP[r["recovery"]]
        r["shots10_attacker"]=r["shots10_opp"]        # Q-064列は蹴った側基準
        r["shots10_defender"]=r["shots10_own"]
        x=q68.get((r["date"],r["tick"]))
        r["poss"]=None if x is None else {k:x[k] for k in
            ("cohort","recoverer","recoverer_group","recovery_type","recovery_third",
             "recovery_lane","duration_sec","completed_passes","reached_final",
             "box_event","shots","shots_open","crosses","ending","ending_third",
             "seq_match","max_third")}
        rows.append(r)
    assert len(rows)==68, len(rows)
    assert not any(r["kicker_gk"] for r in rows)
    assert sum(r["defender"]=="相手" for r in rows)==44
    assert sum(r["defender"]=="ノジマ" for r in rows)==24
    # 攻撃側回収はQ-068母数 (ノジマ回収101+鏡像51) の部分集合のはず
    rec=[r for r in rows if r["outcome"]=="攻撃側回収"]
    assert all(r["poss"] is not None for r in rec), "Q-068に無い攻撃側回収"
    assert all(r["poss"] is None for r in rows if r["outcome"]!="攻撃側回収")
    return rows

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),1) if xs else None
def summ(rr):
    n=len(rr); rec=[r for r in rr if r["outcome"]=="攻撃側回収"]
    return dict(n=n,
      by_source=dict(collections.Counter(r["source_group"] for r in rr)),
      outcome={c:sum(r["outcome"]==c for r in rr) for c in CATS},
      shallow=sum(r["shallow"] for r in rr),
      in_pitch=sum(r["land_in_pitch"] for r in rr),
      shallow_in=sum(r["shallow"] and r["land_in_pitch"] for r in rr),
      land_third=dict(collections.Counter(r["land_third"] for r in rr)),
      forward_med=med([r["forward_m"] for r in rr]),
      gap_med=med([r["prev"]["gap_sec"] for r in rr]),
      next_is_clearance=sum(r["next_type"]==24 for r in rr),
      shots10_attacker=sum(r["shots10_attacker"] for r in rr),
      shots10_attacker_rows=sum(r["shots10_attacker"]>0 for r in rr),
      shots10_defender=sum(r["shots10_defender"] for r in rr),
      reclear10_rows=sum(r["reclear10"]>0 for r in rr),
      recovered=dict(n=len(rec),
        shallow=sum(r["shallow"] for r in rec),
        recovery_third=dict(collections.Counter(r["poss"]["recovery_third"] for r in rec)),
        recovery_type=dict(collections.Counter(r["poss"]["recovery_type"] for r in rec)),
        recoverers=collections.Counter(r["poss"]["recoverer"] for r in rec).most_common(),
        reached_final=sum(bool(r["poss"]["reached_final"]) for r in rec),
        box=sum(bool(r["poss"]["box_event"]) for r in rec),
        shots_open=sum(r["poss"]["shots_open"] or 0 for r in rec),
        shot_rows=sum((r["poss"]["shots_open"] or 0)>0 for r in rec),
        crosses=sum(r["poss"]["crosses"] or 0 for r in rec),
        ending=dict(collections.Counter(r["poss"]["ending"] for r in rec)),
        duration_med=med([r["poss"]["duration_sec"] for r in rec]),
        passes_med=med([r["poss"]["completed_passes"] for r in rec]),
        seq_match=dict(collections.Counter(r["poss"]["seq_match"] for r in rec))))

def main():
    rows=build(); T={}
    for atk in ("ノジマ","相手"):
        rr=[r for r in rows if r["attacker"]==atk]
        T[atk]=dict(all=summ(rr),
          cross=summ([r for r in rr if r["source_group"]=="クロス"]),
          shot=summ([r for r in rr if r["source_group"]=="シュート"]),
          shallow_in=summ([r for r in rr if r["shallow"] and r["land_in_pitch"]]),
          not_shallow_in=summ([r for r in rr if not (r["shallow"] and r["land_in_pitch"])]),
          beleza=summ([r for r in rr if r["beleza"]]),
          non_beleza=summ([r for r in rr if not r["beleza"]]),
          by_match={d:dict(n=len(g),recovered=sum(r["outcome"]=="攻撃側回収" for r in g),
                           shots_open=sum((r["poss"] or {}).get("shots_open") or 0 for r in g))
                    for d,g in sorted(collections.defaultdict(list,
                        {d:[r for r in rr if r["date"]==d] for d in {x["date"] for x in rr}}).items())})
    out=dict(title="Q-081 こぼれのオープンプレー版・記録母数",definitions="スクリプト冒頭",
             checks=dict(rows=68,defender_opp=44,defender_nojima=24,all_fp=True,
                         q068_join="攻撃側回収全件結合・他は無し"),
             tables=T,rows=rows)
    (BASE/f"{STEM}.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(T,ensure_ascii=False,indent=1))
    figure(rows,T)

def figure(rows,T):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f:
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    fig,ax=plt.subplots(1,3,figsize=(13.5,4.4))
    colors={"守備側が保持し直し":"#5b7a99","攻撃側回収":"#c4553b","再開経由・守備側":"#b9c6d3",
            "再開経由・攻撃側":"#e3a68f","30秒内イベントなし":"#999999"}
    groups=[("ノジマ攻撃\n(相手処理44本)",T["ノジマ"]["all"]),("相手攻撃\n(ノジマ処理24本)",T["相手"]["all"]),
            ("ノジマ攻撃・クロス発",T["ノジマ"]["cross"]),("相手攻撃・クロス発",T["相手"]["cross"])]
    for y,(lab,d) in enumerate(groups):
        left=0
        for c in CATS:
            v=d["outcome"][c]
            if v: ax[0].barh(y,v,left=left,color=colors[c],label=c if c not in ax[0].get_legend_handles_labels()[1] else None)
            if v>=3: ax[0].text(left+v/2,y,str(v),ha="center",va="center",fontsize=8,color="white")
            left+=v
    ax[0].set_yticks(range(len(groups))); ax[0].set_yticklabels([g[0] for g in groups],fontsize=9)
    ax[0].invert_yaxis(); ax[0].set_title("クロス/シュート処理の後の回収 (本)",fontsize=11)
    ax[0].legend(fontsize=7,loc="lower right"); ax[0].grid(axis="x",alpha=.3)
    # 落下点 (攻撃側基準: ay反転、+が相手ゴール)
    for atk,c,m in (("ノジマ","#c4553b","o"),("相手","#5b7a99","s")):
        for rec,fc in ((True,c),(False,"none")):
            rr=[r for r in rows if r["attacker"]==atk and (r["outcome"]=="攻撃側回収")==rec]
            ax[1].scatter([r["land_lx"] for r in rr],[-r["land_ay"] for r in rr],s=42,marker=m,
                          facecolors=fc,edgecolors=c,label=f"{atk}攻撃"+("・回収" if rec else "・他"))
    ax[1].axhline(50.325/3,color="k",lw=.8); ax[1].axhline(50.325-16.5,color="k",lw=.6,ls="--")
    ax[1].set_xlim(-38,38); ax[1].set_ylim(5,56); ax[1].set_xlabel("横 (m)"); ax[1].set_ylabel("攻撃側基準の縦 (m、上がゴール)")
    ax[1].set_title("処理の落下点",fontsize=11); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
    labs=["処理","攻撃側回収","ファイナル到達","エリア内","シュートあり"]
    for i,atk in enumerate(("ノジマ","相手")):
        d=T[atk]["all"]; p=d["recovered"]
        vals=[d["n"],p["n"],p["reached_final"],p["box"],p["shot_rows"]]
        ax[2].bar([x+i*.38-.19 for x in range(5)],vals,width=.38,
                  color="#c4553b" if atk=="ノジマ" else "#5b7a99",label=f"{atk}攻撃")
        for x,v in enumerate(vals): ax[2].text(x+i*.38-.19,v+.7,str(v),ha="center",fontsize=9)
    ax[2].set_xticks(range(5)); ax[2].set_xticklabels(labs,fontsize=8.5,rotation=15,ha="right")
    ax[2].set_title("回収局面の行方 (本、Q-068局面)",fontsize=11); ax[2].legend(fontsize=8); ax[2].grid(axis="y",alpha=.3)
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160); print("png ok")

if __name__=="__main__": main()
