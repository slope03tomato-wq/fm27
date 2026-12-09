#!/usr/bin/env python3
"""項目3図版生成。入力は既存JSONと再検証JSONのみ。"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
OUT = pathlib.Path(__file__).resolve().parent; BASE = OUT.parent
D = json.loads((BASE/"block-exit-and-left-cross-far-post-analysis-2026-12-09.json").read_text(encoding="utf-8"))
R = json.loads((BASE/"phenomenon-03-recheck.json").read_text(encoding="utf-8"))
NAVY,STEEL,GOLD,RED="#0B2535","#8597B2","#C49363","#B3261E"
INK,MUTED,BG,GRID,PALE="#1c2b36","#5b6b78","#f7f5f1","#d9dee4","#c3cedd"
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f: font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family":"Noto Sans CJK JP","text.color":INK,"axes.edgecolor":GRID,
 "axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":INK,"figure.facecolor":BG,
 "axes.facecolor":BG,"savefig.facecolor":BG})
def header(fig,t,s):
    fig.patches.append(Rectangle((0,.885),1,.115,transform=fig.transFigure,facecolor=NAVY,edgecolor="none",zorder=0))
    fig.patches.append(Rectangle((0,.878),1,.007,transform=fig.transFigure,facecolor=GOLD,edgecolor="none",zorder=0))
    fig.text(.035,.982,t,fontsize=16.5,fontweight="bold",color="white",va="top")
    fig.text(.035,.918,s,fontsize=10.5,color="#c9d4e2",va="top")
def footer(fig,t): fig.text(.035,.015,t,fontsize=8.5,color=MUTED,va="bottom",linespacing=1.5)
def save(fig,n): fig.savefig(OUT/n,dpi=200); plt.close(fig); print("wrote",n)
def clean(ax):
    for s in ("top","right","left"): ax.spines[s].set_visible(False)
    ax.tick_params(length=0); ax.grid(axis="x",color=GRID,lw=.7); ax.set_axisbelow(True)
def bars(ax,labels,vals,colors,fmt="{:.3f}"):
    y=range(len(labels)); ax.barh(list(y),vals,color=colors,height=.58)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels,fontsize=9); ax.invert_yaxis(); clean(ax)
    for i,v in enumerate(vals): ax.text(v,i," "+fmt.format(v),va="center",fontsize=10,color=NAVY)
    ax.set_xlim(0,max(vals)*1.22 if max(vals)>0 else 1)

# 図0 仮説地図
fig,ax=plt.subplots(figsize=(12,6.2)); header(fig,"図0 現象→仮説マップ（項目3）","現象は1つ、説明仮説は6つ。判定は予測と観察の照合による")
ax.set_xlim(0,12); ax.set_ylim(0,6); ax.axis("off")
ax.add_patch(FancyBboxPatch((.3,2.2),3.4,1.7,boxstyle="round,pad=.08",facecolor=NAVY,edgecolor="none"))
ax.text(2,3.55,"現象",ha="center",color=GOLD,fontsize=12,fontweight="bold")
ax.text(2,2.95,"左起点67本：15秒内xG合計1.61・失点2\n右起点61本：0.53・失点0",ha="center",color="white",fontsize=10.5,linespacing=1.6)
hyps=[("A 上げさせる過程","不支持（主因として）"),("B 到達位置・弾道","主因に含まれる"),("C エリア内人数・マーク","主因候補・未分離"),
("D GK判断","左右差の説明として不支持"),("E 小標本・同定推定の見かけ","大きな留保"),("F 中央を閉じる設計の代償","未分離")]
for i,(t,v) in enumerate(hyps):
    y=5.15-i*.82
    ax.plot([3.8,4.6],[3.05,y],color=STEEL,lw=1.2)
    ax.add_patch(FancyBboxPatch((4.6,y-.34),6.9,.68,boxstyle="round,pad=.05",facecolor="white",edgecolor=STEEL))
    ax.text(4.85,y,t,va="center",fontsize=11,fontweight="bold",color=NAVY)
    ax.text(11.25,y,v,va="center",ha="right",fontsize=10,color=MUTED)
footer(fig,"母数：9試合・相手オープンプレークロス試行128本。左／右は自軍基準（自軍左起点＝相手右側からの供給）。寄与率への分解はできていないため割合では示さない。")
save(fig,"fig0-hypothesis-map.png")

# 図1 漏斗と層別
by=D["opp_crosses"]["by_origin_side"]; lane=D["opp_crosses"]["by_origin_lane_side"]; h=R["height"]
fig,axs=plt.subplots(1,3,figsize=(12,6.2),gridspec_kw={"width_ratios":[1.15,1,1]})
header(fig,"図1 現象の大きさと、起点レーン・弾道の層別","左起点の差は試行数でなく、完了後のxGと失点に集中する")
stages=[("試行","n"),("到達エリア内","end_in_box"),("中央到達","central_end"),("反対側到達","far_end"),("完了","completed")]
for j,(side,c) in enumerate((("左",GOLD),("右",STEEL))):
    vals=[by[side][k] for _,k in stages]
    axs[0].barh([i+(.22 if j else -.22) for i in range(len(stages))],vals,height=.4,color=c,label=f"{side}起点")
axs[0].set_yticks(range(len(stages))); axs[0].set_yticklabels([s for s,_ in stages],fontsize=10)
axs[0].invert_yaxis(); axs[0].legend(frameon=False,fontsize=9,loc="lower right"); axs[0].set_title("漏斗（本）",color=NAVY,fontweight="bold"); clean(axs[0])
for i in range(len(stages)):
    axs[0].text(by["左"][stages[i][1]],i-.22,f" {by['左'][stages[i][1]]}",va="center",fontsize=9.5)
    axs[0].text(by["右"][stages[i][1]],i+.22,f" {by['右'][stages[i][1]]}",va="center",fontsize=9.5)
axs[0].set_xlim(0,82)
bars(axs[1],[f"左ワイド {lane['左ワイド']['n']}本",f"左HS {lane['左ハーフスペース']['n']}本",
 f"右ワイド {lane['右ワイド']['n']}本",f"右HS {lane['右ハーフスペース']['n']}本"],
 [lane[k]["xg_15_per"] for k in ("左ワイド","左ハーフスペース","右ワイド","右ハーフスペース")],
 [GOLD,PALE,STEEL,PALE]); axs[1].set_title("起点レーン別 15秒内xG／1本",color=NAVY,fontweight="bold")
bars(axs[2],[f"左・ハイボール（{h['左']['ハイボール']['n']}本）",f"左・ミドルボール（{h['左']['ミドルボール']['n']}本）",
 f"左・ローボール（{h['左']['ローボール']['n']}本）",f"右・ハイボール（{h['右']['ハイボール']['n']}本）"],
 [h["左"]["ハイボール"]["xg15_per"],h["左"]["ミドルボール"]["xg15_per"],0,h["右"]["ハイボール"]["xg15_per"]],
 [GOLD,NAVY,PALE,STEEL]); axs[2].set_title("弾道別 15秒内xG／1本",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：左起点67本・右起点61本（9試合）。15秒内xGは重複計上があり得る集中場所の指標。左ミドルボール9本には失点1件を含む。")
save(fig,"fig1-funnel-strata.png")

# 図2 ピッチ模式図
fig,ax=plt.subplots(figsize=(12,6.4)); header(fig,"図2 到達位置の模式図（実座標ではない）","到達は反対側でなく中央レーンに集まる。選手配置は中央値の人数を模式化したもの")
ax.set_xlim(-36,36); ax.set_ylim(-54,6); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(Rectangle((-34,-52),68,56,facecolor="#eef1f4",edgecolor=STEEL,lw=1.5))
ax.add_patch(Rectangle((-20.16,-50.3),40.32,16.5,fill=False,edgecolor=NAVY,lw=1.6))
ax.add_patch(Rectangle((-9.16,-50.3),18.32,5.5,fill=False,edgecolor=STEEL,lw=1.2))
for x in (-20.16,-9.16,9.16,20.16): ax.plot([x,x],[-52,4],color=GRID,lw=1,ls="--")
ax.plot([-3.66,3.66],[-50.3,-50.3],color=NAVY,lw=4)
ax.text(0,-53.2,"自陣ゴール",ha="center",fontsize=10,color=NAVY)
ax.text(-25,-47,"自軍左ワイド起点\n（相手右側からの供給）55本",fontsize=11,color=NAVY,fontweight="bold",ha="center")
ax.annotate("",xy=(0,-43),xytext=(-23,-45),arrowprops=dict(arrowstyle="->",color=GOLD,lw=3))
ax.text(-13,-38.5,"中央レーン到達\n自軍左起点54/67本",fontsize=11,color=NAVY,ha="center",
        bbox=dict(boxstyle="round,pad=.35",facecolor="white",edgecolor=GOLD))
ax.text(25,-47,"反対側（自軍右）到達\n自軍左起点2/67本",fontsize=11,color=MUTED,ha="center")
# 模式選手: 守備5・攻撃4（完了クロス中央値）
for x,y in [(12,-41),(5,-44),(-3,-44),(-10,-41),(0,-38)]:
    ax.add_patch(Circle((x,y),1.7,facecolor=NAVY,edgecolor="white",zorder=5))
for x,y in [(8,-42),(0,-42.5),(-7,-42),(2,-37)]:
    ax.add_patch(Circle((x,y),1.7,facecolor=GOLD,edgecolor="white",zorder=5))
ax.text(-33,2,"● 守備（紺）",fontsize=10.5,color=NAVY)
ax.text(-22,2,"● 攻撃（金）",fontsize=10.5,color="#9a743f")
ax.text(33,2,"完了クロス中央値：守備5人・攻撃4人",fontsize=10.5,color=MUTED,ha="right")
footer(fig,"模式図であり実座標・実配置ではない。図の左が自軍左、右が自軍右。母数：自軍左起点67本、完了11本。人数は蹴った時点のエリア内人数の中央値。")
save(fig,"fig2-pitch-schematic.png")

# 図3 上げさせる過程・寄せ
se=D["side_entries"]["by_side"]; kp=R["kicker_pressure"]
fig,axs=plt.subplots(1,2,figsize=(12,6.2))
header(fig,"図3 仮説A：上げさせる過程と寄せ距離","進入からクロスになる割合に左右差はなく、寄せても左の危険は下がらない")
bars(axs[0],[f"自軍左へ進入（相手右、{se['左']['n']}局面）",f"自軍右へ進入（相手左、{se['右']['n']}局面）"],
 [se["左"]["cross_in_seq_pct"],se["右"]["cross_in_seq_pct"]],[GOLD,STEEL],"{:.1f}%")
axs[0].set_title("同側クロスがあった局面の割合",color=NAVY,fontweight="bold"); axs[0].set_xlim(0,30)
bars(axs[1],[f"左・最寄り3m以内（{kp['左']['最寄り守備者3m以内']['n']}本）",f"左・3m超（{kp['左']['最寄り守備者3m超']['n']}本）",
 f"右・3m以内（{kp['右']['最寄り守備者3m以内']['n']}本）",f"右・3m超（{kp['右']['最寄り守備者3m超']['n']}本）"],
 [kp["左"]["最寄り守備者3m以内"]["xg15_per"],kp["左"]["最寄り守備者3m超"]["xg15_per"],
  kp["右"]["最寄り守備者3m以内"]["xg15_per"],kp["右"]["最寄り守備者3m超"]["xg15_per"]],
 [GOLD,PALE,STEEL,PALE]); axs[1].set_title("蹴り手への寄せ距離別 15秒内xG／1本",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.55)
footer(fig,"母数：左進入282局面・右進入257局面、被クロス128本（9試合）。蹴り手への最寄り守備者は左起点中央値4.3m・右起点3.3m。")
save(fig,"fig3-entry-pressure.png")

# 図4 人数・マーク・空中戦
cs=R["completed_split"]; ba=D["box_aerials"]["by_player"]
fig,axs=plt.subplots(1,2,figsize=(12,6.2))
header(fig,"図4 仮説C：エリア内人数と到達点への近さ、空中戦","人数では負けていないのに、完了クロスの到達点に最も近い守備者が遠い")
bars(axs[0],["左起点・完了（11本）","右起点・完了（8本）","左起点・未完了（56本）","右起点・未完了（53本）"],
 [cs["左/完了"]["nearest_def_end_median_m"],cs["右/完了"]["nearest_def_end_median_m"],
  cs["左/未完了"]["nearest_def_end_median_m"],cs["右/未完了"]["nearest_def_end_median_m"]],
 [GOLD,STEEL,PALE,PALE],"{:.1f}m"); axs[0].set_title("到達点の最寄り守備者距離（中央値）",color=NAVY,fontweight="bold")
names=["Namie Shimabukuro","Riko Tsutsui","Daria Soko\u0142owska","Mayu Otake","Shuka Kitahara"]
labels=[f"{n.replace(chr(322),'l')}（{ba[n]['n']}件）" for n in names]
y=range(len(names))
axs[1].barh(list(y),[ba[n]["won"] for n in names],color=STEEL,height=.55,label="勝利")
axs[1].barh(list(y),[ba[n]["lost"] for n in names],left=[ba[n]["won"] for n in names],color=GOLD,height=.55,label="敗北")
axs[1].set_yticks(list(y)); axs[1].set_yticklabels(labels,fontsize=10); axs[1].invert_yaxis(); clean(axs[1])
axs[1].legend(frameon=False); axs[1].set_title("エリア内空中戦（48件中、抜粋）",color=NAVY,fontweight="bold")
for i,n in enumerate(names): axs[1].text(ba[n]["n"],i,f" {ba[n]['won']}勝{ba[n]['lost']}敗",va="center",fontsize=10)
axs[1].set_xlim(0,11.5)
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：被クロス128本、エリア内空中戦48件（37勝11敗、9試合）。選手同定は位置の一貫性による推定で、個人帰属は1段階下げる。")
save(fig,"fig4-box-numbers-aerial.png")

# 図5 GKと感度
gk=R["gk_distance_bins_high_ball"]; nb=D["opp_crosses"]["by_origin_side_no_belezza"]
fig,axs=plt.subplots(1,2,figsize=(12,6.2))
header(fig,"図5 仮説D・E：GKまでの距離とベレーザ除外感度","GK距離に左右差は小さく、左右差はベレーザ2試合を除くと大きく縮む")
bars(axs[0],[f"左ハイボール・6m未満（{gk['左']['6m未満']['n']}本）",f"左・6m以上8m未満（{gk['左']['6m以上8m未満']['n']}本）",
 f"左・8m以上（{gk['左']['8m以上']['n']}本）",f"右ハイボール・6m未満（{gk['右']['6m未満']['n']}本）",f"右・8m以上（{gk['右']['8m以上']['n']}本）"],
 [gk["左"]["6m未満"]["xg15_per"],gk["左"]["6m以上8m未満"]["xg15_per"],gk["左"]["8m以上"]["xg15_per"],
  gk["右"]["6m未満"]["xg15_per"],gk["右"]["8m以上"]["xg15_per"]],[GOLD,NAVY,PALE,STEEL,PALE])
axs[0].set_title("到達点からGKまでの距離別 15秒内xG／1本",color=NAVY,fontweight="bold")
bars(axs[1],["左起点・全9試合（67本）","右起点・全9試合（61本）","左起点・ベレーザ除外（47本）","右起点・ベレーザ除外（41本）"],
 [by["左"]["xg_15_per"],by["右"]["xg_15_per"],nb["左"]["xg_15_per"],nb["右"]["xg_15_per"]],
 [GOLD,STEEL,PALE,PALE]); axs[1].set_title("15秒内xG／1本の感度",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：ハイボール左42本・右28本、全128本／ベレーザ除外88本。GKの空中戦は128本中0件。除外は事後選択であり強さの証明ではない。")
save(fig,"fig5-gk-sensitivity.png")

# 図6 スコア・時間帯
sc,ti=R["score_state"],R["time_band"]
fig,axs=plt.subplots(1,2,figsize=(12,6.2))
header(fig,"図6 文脈の層別：スコアと時間帯","左起点の危険はビハインド時と30分以降に寄るが、母数は小さい")
bars(axs[0],[f"左・ビハインド（{sc['左']['ビハインド']['n']}本）",f"左・同点（{sc['左']['同点']['n']}本）",f"左・リード（{sc['左']['リード']['n']}本）",
 f"右・ビハインド（{sc['右']['ビハインド']['n']}本）",f"右・同点（{sc['右']['同点']['n']}本）",f"右・リード（{sc['右']['リード']['n']}本）"],
 [sc[s][k]["xg15_per"] for s in ("左","右") for k in ("ビハインド","同点","リード")],
 [RED,GOLD,PALE,STEEL,PALE,PALE]); axs[0].set_title("スコア別 15秒内xG／1本",color=NAVY,fontweight="bold")
bars(axs[1],[f"左・0-30分（{ti['左']['0-30分']['n']}本）",f"左・30-60分（{ti['左']['30-60分']['n']}本）",f"左・60分以降（{ti['左']['60分以降']['n']}本）",
 f"右・0-30分（{ti['右']['0-30分']['n']}本）",f"右・30-60分（{ti['右']['30-60分']['n']}本）",f"右・60分以降（{ti['右']['60分以降']['n']}本）"],
 [ti[s][k]["xg15_per"] for s in ("左","右") for k in ("0-30分","30-60分","60分以降")],
 [PALE,GOLD,GOLD,PALE,STEEL,STEEL]); axs[1].set_title("時間帯別 15秒内xG／1本",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：被クロス128本（9試合）。赤は警告表示のみ（左・ビハインド8本）。スコア・時間帯・相手の同時交絡は未分離。")
save(fig,"fig6-context.png")
