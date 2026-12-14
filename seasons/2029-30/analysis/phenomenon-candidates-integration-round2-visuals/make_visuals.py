#!/usr/bin/env python3
"""候補マップと優先候補の実施順序図を生成する（数値は統合メモ本文の分類に基づく模式配置）。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import os

for p in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
OUT = os.path.dirname(os.path.abspath(__file__))

# id, x=介入の強さ(0記録〜10設定変更), y=判定しやすさ(母数・過程指標の有無), type
# 模式配置であり実測値ではない。本文§2の分類と§6の精査判定から置いた。
C = [
 ("01-1",1,7,"記録"),("01-2",2,6,"記録"),("01-3",1,5,"記録"),
 ("02-1",8,7,"設定"),("02-2",9,5,"設定"),("02-3",2,8,"2D確認"),
 ("03-1",8,5,"設定"),("03-2",2,7,"2D確認"),("03-3",4,4,"編成"),
 ("04-1",8,6,"設定"),("04-2",6,7,"設定"),("04-3",1,8,"記録"),
 ("05-1",4,8,"観察既定"),("05-2",1,6,"記録"),
 ("06-1",1,8,"記録"),("06-2",1,5,"記録"),
 ("07-1",7,3,"設定"),("07-2",6,4,"設定"),("07-3",4,3,"編成"),("07-4",1,4,"記録"),
 ("08-1",2,8,"記録"),("08-2",2,7,"2D確認"),("08-3",2,7,"2D確認"),("08-4",1,6,"記録"),
 ("09-1",6,6,"観察既定"),("09-2",2,7,"記録"),("09-3",2,6,"記録"),("09-4",3,5,"保留"),
 ("10-1",3,6,"委任確認"),("10-2",1,5,"記録"),("10-3",2,4,"記録"),("10-4",2,5,"記録"),
]
COLORS = {"記録":"#4a7ebb","2D確認":"#7aa95c","観察既定":"#e0a458","設定":"#c0504d",
          "編成":"#8064a2","委任確認":"#4bacc6","保留":"#808080"}
# 重なり回避の微調整
J = {"01-1":(-.35,.25),"04-3":(.35,.3),"06-1":(0,-.45),"08-1":(.4,-.2),"02-3":(-.45,-.3),
     "01-3":(-.4,-.3),"05-2":(.4,.25),"08-4":(.45,-.55),"06-2":(-.45,.3),"10-2":(.4,-.3),
     "07-4":(-.45,-.35),"10-3":(.45,.25),"09-4":(.45,.3),"03-3":(-.5,.3),"07-3":(.5,-.3),
     "10-4":(.5,.3),"09-3":(-.55,.35),"03-2":(-.5,.3),"08-2":(.55,-.3),"08-3":(-.55,-.35),
     "09-2":(.55,.3),"02-1":(-.5,.3),"03-1":(.55,-.3),"04-1":(-.55,-.35)}

fig, ax = plt.subplots(figsize=(12,7.2))
ax.axvspan(0,3.2,color="#eef3f8"); ax.axvspan(3.2,6.2,color="#fdf6ec"); ax.axvspan(6.2,10.4,color="#f9eeee")
ax.text(1.6,9.55,"記録・確認\n（戦術枠を使わない）",ha="center",fontsize=10,color="#33506e")
ax.text(4.7,9.55,"観察既定・編成条件\n（枠の扱い要確認）",ha="center",fontsize=10,color="#7a5a28")
ax.text(8.3,9.55,"戦術設定変更\n（1試合1候補の枠）",ha="center",fontsize=10,color="#7a3331")
for cid,x,y,t in C:
    dx,dy = J.get(cid,(0,0))
    star = cid in ("05-1","03-1","02-1")
    ax.scatter(x+dx,y+dy,s=340 if star else 210,marker="*" if star else "o",
               color=COLORS[t],edgecolors="#222" if star else "white",linewidths=1.2 if star else .8,zorder=3)
    if star:
        ax.annotate(cid,(x+dx,y+dy),xytext=(10,8),textcoords="offset points",fontsize=9,
                    color="#222",fontweight="bold",zorder=4,
                    bbox=dict(boxstyle="round,pad=0.15",fc="white",ec="#999",alpha=.9))
    else:
        ax.annotate(cid,(x+dx,y+dy),fontsize=7.5,ha="center",va="center",color="white",
                    fontweight="bold",zorder=4)
# 衝突・交絡の代表線
pos={c[0]:(c[1]+J.get(c[0],(0,0))[0],c[2]+J.get(c[0],(0,0))[1]) for c in C}
for a,b,lab in [("07-1","10-1","委任衝突"),("02-2","03-1","左側交絡"),("04-1","05-1","出口〜奪取交絡"),
                ("02-1","07-2","Hazekawa交絡"),("09-1","02-1","中央喪失共通")]:
    ax.plot([pos[a][0],pos[b][0]],[pos[a][1],pos[b][1]],color="#999",lw=1,ls="--",zorder=1)
    mx,my=(pos[a][0]+pos[b][0])/2,(pos[a][1]+pos[b][1])/2
    ax.annotate(lab,(mx,my),fontsize=8,color="#555",ha="center",
                bbox=dict(boxstyle="round,pad=0.2",fc="white",ec="#ccc",alpha=.9))
handles=[plt.Line2D([],[],marker="o",ls="",color=v,label=k,markersize=9) for k,v in COLORS.items()]
handles.append(plt.Line2D([],[],marker="*",ls="",color="#c0504d",label="優先3候補（★）",markersize=14))
ax.legend(handles=handles,loc="lower left",fontsize=9,framealpha=.95,ncol=2)
ax.set_xlim(0,10.4); ax.set_ylim(1.8,10.1)
ax.set_xlabel("介入の強さ（左：記録のみ → 右：戦術設定変更）※模式配置",fontsize=11)
ax.set_ylabel("判定しやすさ（母数・過程指標・反証条件の揃い）※模式配置",fontsize=11)
ax.set_title("図1 候補マップ：現象資料10項目・反証条件付き候補32件",fontsize=14,fontweight="bold")
ax.grid(alpha=.25)
fig.tight_layout(); fig.savefig(f"{OUT}/candidate-map.png",dpi=200); plt.close(fig)

# 図2 実施順序
fig, ax = plt.subplots(figsize=(12,4.6))
rows=[("前提整備（枠外）\n記録束＋2Dゲート",0,3,"#4a7ebb","01-1/04-3/06-1/08-1 記録、02-3/03-2/08-3 2D確認"),
      ("優先1  05-1\nA-1観察既定",0,3,"#e0a458","仙台(10/27)開始→3試合窓。設定変更なし"),
      ("優先2  03-1\n左ワイド側別対応",1,4,"#c0504d","仙台は現行で基準観測→JEF(10/31)開始、3〜5試合窓"),
      ("優先3  02-1\nHazekawaの高さ",4,7,"#c0504d","03-1判定後に開始、3試合窓（同時実施しない）")]
for i,(lab,s,e,col,note) in enumerate(rows):
    y=len(rows)-1-i
    ax.barh(y,e-s,left=s,height=.52,color=col,alpha=.88)
    ax.text(s+.08,y,note,va="center",fontsize=9.5,color="white",fontweight="bold")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in reversed(rows)],fontsize=10)
ax.set_xticks(range(8)); ax.set_xticklabels(["仙台戦\n10/27","JEF戦\n10/31","+1試合","+2試合","+3試合","+4試合","+5試合","+6試合"],fontsize=9.5)
ax.barh(1,2,left=4,height=.52,color="#c0504d",alpha=.35,hatch="///",edgecolor="#c0504d")
ax.text(5,1,"母数不足なら延長",va="center",ha="center",fontsize=9,color="#7a3331")
ax.axvline(1,color="#888",ls="--",lw=1)
ax.set_title("図2 優先3候補の実施順序（1試合1候補・判定窓を重ねない）",fontsize=13,fontweight="bold")
ax.grid(axis="x",alpha=.25); ax.set_axisbelow(True)
for sp in ["top","right"]: ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(f"{OUT}/priority-sequence.png",dpi=200); plt.close(fig)
print("done", len(C))
