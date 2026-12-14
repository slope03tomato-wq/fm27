#!/usr/bin/env python3
import json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from pathlib import Path
plt.rcParams["font.family"]="Noto Sans CJK JP"; plt.rcParams["axes.unicode_minus"]=False
NAVY,STEEL,GOLD,RED="#0B2535","#8597B2","#C49363","#B03A2E"
OUT=Path(__file__).parent; BASE=OUT.parent
rows=json.loads((BASE/"press-and-corner-analysis.json").read_text())["detail"]["corners"]
own=[r for r in rows if r["team"]=="ノジマ"]
def save(fig,name):
    fig.tight_layout(); fig.savefig(OUT/name,dpi=160,bbox_inches="tight",facecolor="white"); plt.close(fig); print(name)
def foot(fig,t): fig.text(0.01,-0.01,t,fontsize=8,color="#555555",ha="left")
def style(ax,title):
    ax.set_title(title,fontsize=13,color=NAVY,weight="bold",loc="left")
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    ax.grid(axis="x",alpha=.25); ax.set_axisbelow(True)

fig,ax=plt.subplots(figsize=(10,5.2)); ax.axis("off")
ax.set_title("図0 現象→仮説地図（項目10）",fontsize=14,color=NAVY,weight="bold",loc="left")
ax.add_patch(FancyBboxPatch((0.02,0.36),0.32,0.32,boxstyle="round,pad=0.01",fc=NAVY,ec=NAVY))
ax.text(0.18,0.52,"現象\n自軍コーナー49本\n15秒以内シュート9本\nxG0.720・得点2",color="white",ha="center",va="center",fontsize=10,weight="bold")
hyps=[("A キック質・弾道","局所的に支持"),("B エリア内人数・配置","未分離"),("C こぼれ回収","未測定"),
      ("D 定義差・結果の偏り","主因に含まれる"),("E 相手との比較条件","主因に含まれる"),("F 委任の代償","不支持")]
for i,(h,v) in enumerate(hyps):
    y=0.86-i*0.145
    ax.add_patch(FancyBboxPatch((0.48,y-0.055),0.34,0.11,boxstyle="round,pad=0.008",fc="white",ec=STEEL))
    ax.text(0.50,y,h,fontsize=10,color=NAVY,va="center")
    ax.text(0.85,y,v,fontsize=10,color=GOLD,va="center",weight="bold")
    ax.annotate("",xy=(0.48,y),xytext=(0.34,0.52),arrowprops=dict(arrowstyle="->",color=STEEL,lw=1))
ax.set_xlim(0,1); ax.set_ylim(0,1)
foot(fig,"母数: 9試合、自軍コーナー49本（統一定義、FMスタッツと一致）。寄与率への分解はしていない。")
save(fig,"fig0-hypothesis-map.png")

fig,axes=plt.subplots(1,2,figsize=(10,4.6))
labs=["自軍 全9試合 49本","相手 全9試合 42本","自軍 ベレーザ除外 40本","相手 ベレーザ除外 29本"]
rate=[18.4,14.3,15.0,10.3]; xg=[0.015,0.028,0.016,0.012]
y=list(range(4))
axes[0].barh(y,rate,color=[NAVY,STEEL,GOLD,"#C9CFD6"])
for i,v in enumerate(rate): axes[0].text(v+0.5,i,f"{v}%",va="center")
axes[0].set_yticks(y); axes[0].set_yticklabels(labs); axes[0].invert_yaxis(); axes[0].set_xlabel("15秒以内にシュートがあったコーナーの割合%")
style(axes[0],"図1左 シュート到達率")
axes[1].barh(y,xg,color=[NAVY,STEEL,GOLD,"#C9CFD6"])
for i,v in enumerate(xg): axes[1].text(v+0.001,i,f"{v:.3f}",va="center")
axes[1].set_yticks(y); axes[1].set_yticklabels([]); axes[1].invert_yaxis(); axes[1].set_xlabel("15秒以内xG／コーナー1本")
axes[1].set_xlim(0,0.036); style(axes[1],"図1右 1本あたりxG")
foot(fig,"母数: 統一定義のコーナー。相手にはショート12本（うちベレーザ戦10本）を含む。15秒窓は集中場所の指標。")
save(fig,"fig1-funnel-compare.png")

fig,axes=plt.subplots(1,2,figsize=(10,4.6))
labs=["ハイボール 42本","ミドルボール 7本"]; rate=[21.4,0.0]
axes[0].barh([0,1],rate,color=[NAVY,RED])
for i,v in enumerate(rate): axes[0].text(v+0.6,i,f"{v}%",va="center")
axes[0].set_yticks([0,1]); axes[0].set_yticklabels(labs); axes[0].invert_yaxis(); axes[0].set_xlabel("15秒以内シュートあり%")
style(axes[0],"図2左 弾道別（自軍49本）")
kick=["Sasai 20本","Kitahara 20本","Kamogawa 7本","Viklund 2本"]; kr=[15.0,10.0,28.6,100.0]; kx=[0.011,0.007,0.005,0.170]
y=list(range(4)); axes[1].barh(y,kr,color=[NAVY,STEEL,GOLD,"#C9CFD6"])
for i,(v,x) in enumerate(zip(kr,kx)): axes[1].text(min(v+2,88),i,f"{v}% / xG{x:.3f}",va="center",fontsize=9)
axes[1].set_yticks(y); axes[1].set_yticklabels(kick); axes[1].invert_yaxis(); axes[1].set_xlim(0,118)
axes[1].set_xlabel("15秒以内シュートあり%（右に1本あたりxG）"); style(axes[1],"図2右 キッカー別")
foot(fig,"赤はミドルボール7本でシュート0の警告のみ。Viklundは2本のみで順位付けしない。")
save(fig,"fig2-height-kicker.png")

fig,axes=plt.subplots(1,2,figsize=(10,4.6))
labs=["エリア内味方6人 41本","エリア内味方5人 7本","エリア内味方4人 1本"]; rate=[14.6,42.9,0.0]
axes[0].barh([0,1,2],rate,color=[NAVY,GOLD,STEEL])
for i,v in enumerate(rate): axes[0].text(v+1,i,f"{v}%",va="center")
axes[0].set_yticks([0,1,2]); axes[0].set_yticklabels(labs); axes[0].invert_yaxis(); axes[0].set_xlabel("15秒以内シュートあり%")
style(axes[0],"図3左 エリア内人数（中央値 味方6対相手10）")
labs2=["完了 6本","未完了 43本"]; rate2=[50.0,14.0]
axes[1].barh([0,1],rate2,color=[GOLD,NAVY])
for i,v in enumerate(rate2): axes[1].text(v+1,i,f"{v}%",va="center")
axes[1].set_yticks([0,1]); axes[1].set_yticklabels(labs2); axes[1].invert_yaxis(); axes[1].set_xlabel("15秒以内シュートあり%")
style(axes[1],"図3右 完了／未完了")
foot(fig,"母数: 自軍コーナー49本。人数は蹴った時点。完了6本は小さく、こぼれ回収そのものは未測定。")
save(fig,"fig3-box-completed.png")

fig,ax=plt.subplots(figsize=(10,5.4)); ax.set_xlim(34,-34); ax.set_ylim(22,0); ax.axis("off")  # ゴールを上・lx+(左)を画面左へ（2026-12-11訂正。旧はゴール下で左右ラベルが逆）
ax.add_patch(Rectangle((-34,0),68,22,fc="#EEF2F5",ec=NAVY,lw=2))
ax.add_patch(Rectangle((-20.16,0),40.32,16.5,fill=False,ec=NAVY,lw=1.5))
ax.add_patch(Rectangle((-9.16,0),18.32,5.5,fill=False,ec=STEEL,lw=1))
for x in [-20.16,-9.16,9.16,20.16]: ax.plot([x,x],[0,22],color=STEEL,lw=.8,ls=":")
ax.text(0,1.2,"ゴール",ha="center",fontsize=10,color=NAVY,weight="bold")
ax.text(0,20.6,"ファイナルサード中央（着地45本）",ha="center",fontsize=10,color=NAVY)
ax.text(25,20.6,"左ワイド",ha="center",fontsize=9,color=NAVY); ax.text(-25,20.6,"右ワイド",ha="center",fontsize=9,color=NAVY)
for idx,r in enumerate(own):
    depth=max(1.0,min(21.0,(52.5-r["land_ay"])*2.2))+((idx*37)%7-3)*0.35
    col=GOLD if r["shot15"]>0 else STEEL
    ax.scatter([r["land_lx"]+((idx*53)%7-3)*0.45], [depth], s=55, color=col, edgecolor=NAVY, alpha=.85, zorder=3)
ax.scatter([],[],color=GOLD,edgecolor=NAVY,label="15秒以内シュートあり 9本")
ax.scatter([],[],color=STEEL,edgecolor=NAVY,label="シュートなし 40本")
ax.legend(frameon=True,fontsize=9,loc="upper right")
ax.set_title("図4 自軍コーナー着地点（模式図・縦位置は模式変換）",fontsize=13,color=NAVY,weight="bold",loc="left")
foot(fig,"模式図: 横位置は着地座標、縦位置は模式変換し、重なり回避のため微小なずらしを加えた。全49本がエリア内着地、中央レーン45本。")
save(fig,"fig4-pitch-landing-schematic.png")

fig,ax=plt.subplots(figsize=(10,4.8))
labs=["自軍 全9試合","自軍 ベレーザ除外","自軍 ベレーザのみ","相手 全9試合","相手 ベレーザ除外","相手 ベレーザのみ"]
n=[49,40,9,42,29,13]; xg=[0.015,0.016,0.007,0.028,0.012,0.065]
y=list(range(len(labs)))
ax.barh(y,xg,color=[NAVY,GOLD,STEEL,STEEL,"#C9CFD6",RED])
for i,(v,nn) in enumerate(zip(xg,n)): ax.text(v+0.002,i,f"{v:.3f}（{nn}本）",va="center")
ax.set_yticks(y); ax.set_yticklabels(labs); ax.invert_yaxis(); ax.set_xlim(0,0.082)
ax.set_xlabel("15秒以内xG／コーナー1本"); style(ax,"図5 ベレーザ除外感度")
foot(fig,"赤はベレーザ戦の相手コーナー13本でxG0.849を許した警告のみ。除外は事後選択であり、主母数は全9試合。")
save(fig,"fig5-sensitivity.png")
