#!/usr/bin/env python3
"""項目4図版生成。入力は既存JSONと再検証JSONのみ。"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
OUT = pathlib.Path(__file__).resolve().parent; BASE = OUT.parent
D = json.loads((BASE/"block-exit-and-left-cross-far-post-analysis-2026-12-09.json").read_text(encoding="utf-8"))
R = json.loads((BASE/"phenomenon-04-recheck.json").read_text(encoding="utf-8"))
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
def bars(ax,labels,vals,colors,fmt="{:.1f}"):
    y=range(len(labels)); ax.barh(list(y),vals,color=colors,height=.58)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels,fontsize=9); ax.invert_yaxis(); clean(ax)
    for i,v in enumerate(vals): ax.text(v,i," "+fmt.format(v),va="center",fontsize=10,color=NAVY)
    ax.set_xlim(0,max(vals)*1.22 if max(vals)>0 else 1)

# 図0
fig,ax=plt.subplots(figsize=(12,6.2)); header(fig,"図0 現象→仮説マップ（項目4）","現象は1つ、説明仮説は6つ。判定は予測と観察の照合による")
ax.set_xlim(0,12); ax.set_ylim(0,6); ax.axis("off")
ax.add_patch(FancyBboxPatch((.3,2.1),3.5,1.9,boxstyle="round,pad=.08",facecolor=NAVY,edgecolor="none"))
ax.text(2.05,3.65,"現象",ha="center",color=GOLD,fontsize=12,fontweight="bold")
ax.text(2.05,2.85,"最前線は中央線から自陣側へ\n中央値22.7m、受け手候補19.3%\n（254局面）",ha="center",color="white",fontsize=10.5,linespacing=1.6)
hyps=[("A 出口の受け手不在","現象の主因候補／前進効果は未証明"),("B クリアの質・方向","着地点と弾道が主因候補、方向は不支持"),
("C 押し込まれる逆因果","支持・切り分け不能"),("D 中央を閉じる設計の代償として機能","主目的は実現、代償は未分離"),
("E スコア・時間帯","副因・未確定"),("F 代償（再攻撃・消耗）","再攻撃は部分支持、消耗は未測定")]
for i,(t,v) in enumerate(hyps):
    y=5.15-i*.82; ax.plot([3.9,4.6],[3.05,y],color=STEEL,lw=1.2)
    ax.add_patch(FancyBboxPatch((4.6,y-.34),7.0,.68,boxstyle="round,pad=.05",facecolor="white",edgecolor=STEEL))
    ax.text(4.85,y,t,va="center",fontsize=11,fontweight="bold",color=NAVY)
    ax.text(11.35,y,v,va="center",ha="right",fontsize=9.5,color=MUTED)
footer(fig,"母数：9試合・相手保持が自陣エリア内へ入った254局面。寄与率への分解はできていないため割合では示さない。")
save(fig,"fig0-hypothesis-map.png")

# 図1 現象と鏡像・感度
fig,axs=plt.subplots(1,3,figsize=(12,6.2))
header(fig,"図1 現象の大きさ：鏡像との対比とベレーザ除外感度","差はベレーザ2試合を除いても残る")
bars(axs[0],["ノジマ 254局面","鏡像 336局面","ノジマ除外 185局面","鏡像除外 261局面"],
 [22.7,15.4,22.6,15.9],[GOLD,STEEL,PALE,PALE],"{:.1f}m")
axs[0].set_title("最前線選手：中央線から自陣側へ（中央値）",color=NAVY,fontweight="bold",fontsize=11)
bars(axs[1],["ノジマ 254局面","鏡像 336局面","ノジマ除外 185局面","鏡像除外 261局面"],
 [19.3,58.9,17.3,55.2],[GOLD,STEEL,PALE,PALE],"{:.1f}%")
axs[1].set_title("ミドルサード以上に受け手候補がいた割合",color=NAVY,fontweight="bold",fontsize=11)
bars(axs[2],["ノジマ 254局面","鏡像 336局面","ノジマ除外 185局面","鏡像除外 261局面"],
 [.025,.038,.016,.044],[GOLD,STEEL,PALE,PALE],"{:.3f}")
axs[2].set_title("局面中xG／局面",color=NAVY,fontweight="bold",fontsize=11)
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：9試合254局面／鏡像336局面、ベレーザ除外は7試合。最前線と候補はボールが最も自陣ゴールへ近づいた時点で測定。")
save(fig,"fig1-phenomenon-mirror.png")

# 図2 ピッチ模式図
fig,ax=plt.subplots(figsize=(12,6.4)); header(fig,"図2 配置の模式図（実座標ではない）","全員が自陣サード内まで下がる形と、ミドルサード境界の受け手候補")
ax.set_xlim(-36,36); ax.set_ylim(-54,10); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(Rectangle((-34,-52),68,60,facecolor="#eef1f4",edgecolor=STEEL,lw=1.5))
ax.add_patch(Rectangle((-20.16,-50.3),40.32,16.5,fill=False,edgecolor=NAVY,lw=1.6))
ax.plot([-34,34],[-16.8,-16.8],color=GOLD,lw=2,ls="--")
ax.text(33,-15.2,"ミドルサード境界",ha="right",fontsize=10.5,color=NAVY,fontweight="bold")
ax.plot([-34,34],[0,0],color=STEEL,lw=1.2); ax.text(33,1.2,"中央線",ha="right",fontsize=10.5,color=MUTED)
ax.plot([-3.66,3.66],[-50.3,-50.3],color=NAVY,lw=4); ax.text(0,-53.2,"自陣ゴール",ha="center",fontsize=10,color=NAVY)
for x,y in [(-16,-40),(-8,-43),(0,-44),(8,-43),(16,-40),(-13,-33),(0,-35),(13,-33),(-7,-27),(7,-27)]:
    ax.add_patch(Circle((x,y),1.8,facecolor=NAVY,edgecolor="white",zorder=5))
ax.add_patch(Circle((0,-22.7),2.1,facecolor=GOLD,edgecolor=NAVY,zorder=6))
ax.text(4,-22.7,"最前線選手（中央値の位置を模式化）\n中央線から自陣側へ22.7m",fontsize=10.5,color=NAVY,va="center")
ax.add_patch(Circle((-14,-12),2.1,facecolor="white",edgecolor=GOLD,lw=2.5,zorder=6))
ax.text(-17,-12,"受け手候補がいる形\n（19.3%の局面）",fontsize=10.5,color=NAVY,ha="right",va="center")
ax.annotate("",xy=(-12,-14),xytext=(-4,-36),arrowprops=dict(arrowstyle="->",color=GOLD,lw=2.5,ls="--"))
footer(fig,"模式図であり実座標・実配置ではない。母数：254局面。金丸は最前線選手の中央値位置、白丸は受け手候補の置き方の模式。")
save(fig,"fig2-pitch-schematic.png")

# 図3 継続時間層別（逆因果）
dur=R["box_by_duration"]; labels=list(dur.keys())
fig,axs=plt.subplots(1,3,figsize=(12,6.2))
header(fig,"図3 仮説C：局面が長く続くほど受け手候補は消える","沈むから危険なのか、押し込まれるから沈むのかは分離できない")
bars(axs[0],[f"{k}（{dur[k]['n']}局面）" for k in labels],[dur[k]["exit_candidate_pct"] for k in labels],
 [STEEL,PALE,GOLD,RED],"{:.1f}%"); axs[0].set_title("受け手候補がいた割合",color=NAVY,fontweight="bold")
bars(axs[1],[f"{k}（{dur[k]['n']}局面）" for k in labels],[dur[k]["front_median_m_from_center_own_side"] for k in labels],
 [STEEL,PALE,GOLD,NAVY],"{:.1f}m"); axs[1].set_title("最前線：中央線から自陣側へ",color=NAVY,fontweight="bold")
bars(axs[2],[f"{k}（{dur[k]['n']}局面）" for k in labels],[dur[k]["seq_xg_per"] for k in labels],
 [STEEL,PALE,GOLD,RED],"{:.3f}"); axs[2].set_title("局面中xG／局面",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：継続時間帯は253局面（9試合、期間境界で継続時間が負値の1局面を除外）。赤は警告表示のみ（60秒超80局面）。継続時間は途中で決まる量であり因果の層別ではない。")
save(fig,"fig3-duration-strata.png")

# 図4 クリア
cl=D["clears"]; byend=cl["by_end_third"]; byh=cl["by_height"]
fig,axs=plt.subplots(1,3,figsize=(12,6.2))
header(fig,"図4 仮説B：クリアの着地点・弾道と保持の継続","方向は外側寄り。問題は着地点の高さとハイボール")
bars(axs[0],[f"自陣サード着地（{byend['自陣サード']['n']}本）",f"ミドルサード着地（{byend['ミドルサード']['n']}本）",f"ファイナルサード着地（{byend['ファイナルサード']['n']}本）"],
 [byend[k]["kept_pct"] for k in ("自陣サード","ミドルサード","ファイナルサード")],[RED,STEEL,GOLD],"{:.1f}%")
axs[0].set_title("着地後の保持がノジマだった割合",color=NAVY,fontweight="bold",fontsize=11)
bars(axs[1],[f"ハイボール（{byh['ハイボール']['n']}本）",f"ミドルボール（{byh['ミドルボール']['n']}本）",f"ローボール（{byh['ローボール']['n']}本）","相手のクリア（239本）"],
 [byh["ハイボール"]["kept_pct"],byh["ミドルボール"]["kept_pct"],byh["ローボール"]["kept_pct"],cl["opp_all"]["kept_pct"]],
 [GOLD,PALE,STEEL,PALE],"{:.1f}%"); axs[1].set_title("弾道別・保持継続",color=NAVY,fontweight="bold")
lane=cl["nojima_all"]["end_lane"]
bars(axs[2],[f"ワイド（{lane['ワイド']}本）",f"ハーフスペース（{lane['ハーフスペース']}本）",f"中央（{lane['中央']}本）"],
 [lane["ワイド"],lane["ハーフスペース"],lane["中央"]],[STEEL,PALE,NAVY],"{:.0f}本")
axs[2].set_title("着地レーン（方向）",color=NAVY,fontweight="bold")
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：クリアと推定した154本（9試合）、対照は相手239本。赤は警告表示のみ。種別の同定は推定でありFMのクリア数と未照合。")
save(fig,"fig4-clear-landing.png")

# 図5 出口候補と結末
be=D["box_defence"]["by_exit_candidate"]; cx=R["clear_start_in_box_x_exit"]
fig,axs=plt.subplots(1,2,figsize=(12,6.2))
header(fig,"図5 仮説A・B：受け手候補の有無と、その後の結末","候補の有無と奪回後の前進到達率はほぼ結び付いていない")
bars(axs[0],["候補あり・ミドル到達（奪回49局面）","候補なし・ミドル到達（奪回203局面）","候補あり・ファイナル到達（奪回49局面）","候補なし・ファイナル到達（奪回203局面）"],
 [be["出口候補あり"]["reach_middle_15_pct"],be["出口候補なし"]["reach_middle_15_pct"],
  be["出口候補あり"]["reach_final_15_pct"],be["出口候補なし"]["reach_final_15_pct"]],
 [GOLD,STEEL,GOLD,STEEL],"{:.1f}%"); axs[0].set_title("奪回後15秒以内の到達率",color=NAVY,fontweight="bold")
keys=["エリア内発/候補あり","エリア内発/候補なし","エリア外発/候補あり","エリア外発/候補なし"]
bars(axs[1],[f"{k}（{cx[k]['n']}本）" for k in keys],[cx[k]["kept_pct"] for k in keys],
 [GOLD,RED,STEEL,PALE],"{:.1f}%"); axs[1].set_title("クリア着地後の保持継続（蹴る位置で層別）",color=NAVY,fontweight="bold",fontsize=11)
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：254局面（到達率は奪回252局面）、クリア154本（9試合）。赤は警告表示のみ。候補へ実際にボールが入ったかは未集計であり因果の主張ではない。")
save(fig,"fig5-exit-outcome.png")

# 図6 スコア・時間帯
sc,ti=R["box_by_score_state"],R["box_by_time_band"]; csc=R["clear_by_score_state"]
fig,axs=plt.subplots(1,3,figsize=(12,6.2))
header(fig,"図6 仮説E：スコア・時間帯の層別","現象は文脈で消えず、危険はビハインド時に寄る")
bars(axs[0],[f"ビハインド（{sc['ビハインド']['n']}局面）",f"同点（{sc['同点']['n']}局面）",f"リード（{sc['リード']['n']}局面）"],
 [sc[k]["exit_candidate_pct"] for k in ("ビハインド","同点","リード")],[RED,STEEL,GOLD],"{:.1f}%")
axs[0].set_title("受け手候補がいた割合（スコア別）",color=NAVY,fontweight="bold",fontsize=11)
bars(axs[1],[f"ビハインド（{sc['ビハインド']['n']}局面）",f"同点（{sc['同点']['n']}局面）",f"リード（{sc['リード']['n']}局面）"],
 [sc[k]["seq_xg_per"] for k in ("ビハインド","同点","リード")],[RED,STEEL,GOLD],"{:.3f}")
axs[1].set_title("局面中xG／局面（スコア別）",color=NAVY,fontweight="bold",fontsize=11)
bars(axs[2],[f"0-30分（{ti['0-30分']['n']}局面）",f"30-60分（{ti['30-60分']['n']}局面）",f"60分以降（{ti['60分以降']['n']}局面）"],
 [ti[k]["exit_candidate_pct"] for k in ("0-30分","30-60分","60分以降")],[STEEL,PALE,GOLD],"{:.1f}%")
axs[2].set_title("受け手候補がいた割合（時間帯別）",color=NAVY,fontweight="bold",fontsize=11)
fig.subplots_adjust(left=.13,right=.97,top=.80,bottom=.14,wspace=.62)
footer(fig,"母数：254局面（9試合）。赤は警告表示のみ。クリア保持継続はビハインド時19本で5.3%（再検証）。同時交絡は未分離。")
save(fig,"fig6-context.png")
