#!/usr/bin/env python3
"""Q-086 完了クロスの条件とT-20結合 (2026-12-11夜)。

位置づけ (先に固定): T-20仮説Dはノジマ全174本で「事前に選べる条件は
ほぼ分けなかった」として2026-12-11に不利寄りで閉じており、Q-008
(クロス開始68局面) でも判定は動かなかった。本束はその再判定ではない。
新規分は Q-084 の行き先分母 (完了/GK/外/種別24処理/他処理・相手保持)
と仮説D明細を結合し、「完了するか」でなく「どの条件でどの終わり方に
寄るか」を記述することと、相手100本の幾何の鏡像 (仮説Dはノジマのみ)。

定義:
- 母数=Q-084オープンプレークロス274本 (ノジマ174・相手100)。ノジマ分は
  t20-cross-conditions-f13-subs-2026-12-11.json のT-20D明細174行と
  日付+tickで全件結合し、完了の一致をassert。条件の物差し・帯は仮説Dの
  既存のものだけを使い、新しい帯・条件は探索しない (深さ帯/弾道高さ/
  エリア内人数・人数差/入口から秒数/折り返し向き/距離/出し手の寄せ/
  蹴った場所)。着地点への近さ (land_margin) は結果に近い量として分離。
- 相手分はQ-084明細にある幾何のみ (蹴ったレーン・深さ・ゴール角度
  [ゴール幅7.32mでlx0と深さから算出]・時間帯・ベレーザ戦)。弾道・人数は
  相手分に無く、推測で埋めない。
- 小母数: 完了はノジマ31・相手12本。率には必ず分母、p値なし、帯の率は
  記述のみ。決定C維持、介入の見返り未測定。
出力: .json/.png。.mdは手書き。既存JSONのみで数秒。
"""
import collections, json, math, pathlib, statistics as st
BASE=pathlib.Path(__file__).resolve().parent
STEM="completed-cross-conditions-2026-12-11"
CATS=["完了","GK","外","種別24処理","他処理・相手保持","他・自軍継続","30秒内イベントなし"]

def med(xs):
    xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def dest_table(rows):
    return {c:sum(r["destination"]==c for r in rows) for c in CATS if sum(r["destination"]==c for r in rows)}
def stratum(rows, keyfn):
    g=collections.defaultdict(list)
    for r in rows:
        k=keyfn(r)
        if k is not None: g[k].append(r)
    return {k:dict(n=len(v),completed=sum(r["destination"]=="完了" for r in v),
        completed_pct=round(100*sum(r["destination"]=="完了" for r in v)/len(v),1),
        by_dest=dest_table(v)) for k,v in g.items()}
def depth_band(d):
    return "6m以内" if d<=6 else "6〜11m" if d<=11 else "11〜16.5m" if d<=16.5 else "16.5〜25m" if d<=25 else "25m超"
def angle(lx,depth):
    # ゴール両ポスト (±3.66, 深さ0) を見込む角度。深さ<=0は0
    if depth<=0: return 0.0
    a=math.atan2(3.66-lx,depth); b=math.atan2(-3.66-lx,depth)
    return round(abs(math.degrees(a-b)),2)

def main():
    census=json.loads((BASE/"cross-destination-census-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
    drows=json.loads((BASE/"t20-cross-conditions-f13-subs-2026-12-11.json").read_text(encoding="utf-8"))["T-20D"]["rows"]
    dm={(r["date"],r["tick"]):r for r in drows}
    noj,opp=[],[]
    for r in census:
        r=dict(r); r["goal_angle_deg"]=angle(r["lx0"],r["depth_m"]); r["depth_band"]=depth_band(r["depth_m"])
        if r["side"]=="ノジマ":
            d=dm[(r["date"],r["tick"])]
            assert (r["destination"]=="完了")==d["completed"]
            r["t20d"]={k:d[k] for k in ("height_m","height_class","own_box_n","opp_box_n","box_diff",
                "own_box_run_fwd","line_h_m","kicker_pressure_m","dist_m","forward_m","end_depth_m",
                "end_in_box","land_margin_m","ft_sec","seq_sec","kick_in_box","kick_pocket","score",
                "down_shots","down_xg","entry103","flight_sec","cand_dist_m","start_third")}
            noj.append(r)
        else: opp.append(r)
    assert len(noj)==174 and len(opp)==100 and len(dm)==174
    T=lambda r: r["t20d"]
    conds={
      "深さ帯":lambda r:r["depth_band"],
      "弾道":lambda r:T(r)["height_class"],
      "エリア内味方":lambda r:"1人以下" if T(r)["own_box_n"]<=1 else "2人" if T(r)["own_box_n"]==2 else "3人" if T(r)["own_box_n"]==3 else "4人以上",
      "人数差":lambda r:"-4以下" if T(r)["box_diff"]<=-4 else "-3〜-2" if T(r)["box_diff"]<=-2 else "-1" if T(r)["box_diff"]==-1 else "0以上",
      "入口から":lambda r:None if T(r)["ft_sec"] is None else "5秒以内" if T(r)["ft_sec"]<=5 else "5〜15秒" if T(r)["ft_sec"]<=15 else "15秒超",
      "向き":lambda r:"折り返し向き" if T(r)["forward_m"]<0 else "ほぼ横0〜5m" if T(r)["forward_m"]<=5 else "前へ5m超",
      "距離":lambda r:"15m以下" if T(r)["dist_m"]<=15 else "15〜25m" if T(r)["dist_m"]<=25 else "25m超",
      "出し手の寄せ":lambda r:"3m未満" if T(r)["kicker_pressure_m"]<3 else "3m以上",
      "蹴った場所":lambda r:"ポケット" if T(r)["kick_pocket"] else "エリア内(他)" if T(r)["kick_in_box"] else "エリア外",
      "着地点の近さ(結果に近い)":lambda r:"味方が近い" if T(r)["land_margin_m"]>0 else "相手が近い",
      "蹴ったレーン":lambda r:r["lane0"],
      "スコア":lambda r:T(r)["score"],
    }
    tables={"ノジマ条件別":{k:stratum(noj,f) for k,f in conds.items()}}
    # 行き先別中央値 (ノジマ)
    keys=["depth_m","goal_angle_deg"]
    tkeys=["height_m","own_box_n","opp_box_n","box_diff","ft_sec","seq_sec","dist_m","forward_m",
           "kicker_pressure_m","line_h_m","land_margin_m","flight_sec"]
    tables["ノジマ行き先別中央値"]={c:dict(n=len(v:=[r for r in noj if r["destination"]==c]),
        **{k:med([r[k] for r in v]) for k in keys},
        **{k:med([T(r)[k] for r in v]) for k in tkeys},
        down_xg_total=round(sum(T(r)["down_xg"] or 0 for r in v),3),
        down_shots=sum(T(r)["down_shots"] or 0 for r in v)) for c in CATS if [r for r in noj if r["destination"]==c]}
    # 相手鏡像 (幾何のみ) + ノジマ同物差し
    for name,rows in (("ノジマ",noj),("相手",opp)):
        tables[f"{name}幾何"]=dict(
          深さ帯=stratum(rows,lambda r:r["depth_band"]),
          レーン=stratum(rows,lambda r:r["lane0"]),
          角度=stratum(rows,lambda r:"5度未満" if r["goal_angle_deg"]<5 else "5〜10度" if r["goal_angle_deg"]<10 else "10度以上"),
          ベレーザ=stratum(rows,lambda r:"ベレーザ戦" if r["beleza"] else "他"),
          時間帯=stratum(rows,lambda r:"0-30分" if r["minute"]<30 else "30-60分" if r["minute"]<60 else "60分以降"),
          行き先別中央値={c:dict(n=len(v:=[r for r in rows if r["destination"]==c]),
              depth_m=med([r["depth_m"] for r in v]),goal_angle_deg=med([r["goal_angle_deg"] for r in v]),
              abs_lx=med([abs(r["lx0"]) for r in v])) for c in CATS if [r for r in rows if r["destination"]==c]})
    # 完了分の内訳 (両軍)
    tables["完了分"]= {name:dict(n=len(v:=[r for r in rows if r["destination"]=="完了"]),
        試合別=dict(collections.Counter(r["date"] for r in v)),
        蹴り手=dict(collections.Counter(r["kicker"] for r in v)),
        深さ帯=dict(collections.Counter(r["depth_band"] for r in v)),
        shots10あり=sum(r["shots10_own"]>0 for r in v)) for name,rows in (("ノジマ",noj),("相手",opp))}
    tables["完了分"]["ノジマ"].update(
        弾道=dict(collections.Counter(T(r)["height_class"] for r in noj if r["destination"]=="完了")),
        down_xg=round(sum(T(r)["down_xg"] or 0 for r in noj if r["destination"]=="完了"),3),
        entry103=sum(T(r)["entry103"] for r in noj if r["destination"]=="完了"))
    out=dict(title="Q-086 完了クロスの条件とT-20結合",definitions="スクリプト冒頭参照",
             join_check="ノジマ174/174結合・完了一致assert",tables=tables,rows=noj+opp)
    (BASE/f"{STEM}.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(tables,ensure_ascii=False,indent=1))
    figure(noj,opp,tables)

def figure(noj,opp,tables):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            fm.fontManager.addfont(p); plt.rcParams["font.family"]="Noto Sans CJK JP"; break
    colors={"完了":"#c0392b","GK":"#7f8c8d","外":"#bdc3c7","種別24処理":"#2e6da4",
            "他処理・相手保持":"#a9c4de","他・自軍継続":"#f1c40f","30秒内イベントなし":"#eeeeee"}
    fig,axes=plt.subplots(1,3,figsize=(15,5))
    def stacked(ax,tab,order,title):
        labels=[k for k in order if k in tab]; bottom=[0]*len(labels)
        for c in CATS:
            vals=[100*tab[k]["by_dest"].get(c,0)/tab[k]["n"] for k in labels]
            if any(vals): ax.bar(labels,vals,bottom=bottom,color=colors[c],label=c)
            bottom=[b+v for b,v in zip(bottom,vals)]
        for i,k in enumerate(labels): ax.text(i,102,f"n={tab[k]['n']}",ha="center",fontsize=9)
        ax.set_ylim(0,112); ax.set_title(title); ax.tick_params(axis="x",rotation=20)
    bands=["6m以内","6〜11m","11〜16.5m","16.5〜25m","25m超"]
    stacked(axes[0],tables["ノジマ条件別"]["深さ帯"],bands,"ノジマ: 蹴った深さ別 (174本)")
    stacked(axes[1],tables["ノジマ条件別"]["弾道"],["ローボール","ミドルボール","ハイボール"],"ノジマ: 弾道別")
    stacked(axes[2],tables["相手幾何"]["深さ帯"],bands,"相手: 蹴った深さ別 (100本)")
    axes[0].set_ylabel("行き先の割合 (%)")
    h,l=axes[0].get_legend_handles_labels(); fig.legend(h,l,loc="lower center",ncol=7,frameon=False)
    fig.suptitle("Q-086 クロスの条件と終わり方 (完了31/12本、小母数・記述のみ)")
    fig.tight_layout(rect=(0,0.07,1,0.94)); fig.savefig(BASE/f"{STEM}.png",dpi=150)

if __name__=="__main__": main()
