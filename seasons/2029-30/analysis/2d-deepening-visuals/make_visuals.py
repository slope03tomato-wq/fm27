import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
import os
plt.rcParams["font.family"]="Noto Sans CJK JP"
NAVY="#0B2535"; STEEL="#8597B2"; GOLD="#C49363"; BG="#F4F6F8"; LIGHT="#DCE4EC"
OUT=os.path.dirname(os.path.abspath(__file__))
def save(fig,name):
    fig.tight_layout(); fig.savefig(os.path.join(OUT,name),dpi=200,facecolor="white"); plt.close(fig)
def title(ax,t,s=""):
    ax.set_title(t,loc="left",fontsize=15,color=NAVY,weight="bold",pad=18)
    if s: ax.text(0,1.02,s,transform=ax.transAxes,fontsize=9,color="#445")

# 1 deepening 8 steps
fig,ax=plt.subplots(figsize=(12,5.2)); ax.axis("off"); ax.set_xlim(0,12); ax.set_ylim(0,5.2)
title(ax,"図1　深掘りの型：8段で原因の置き方を変える","現象の名指しから始めず、母数・層別・対照を経て反証条件付き候補へ")
steps=["1 仮説化","2 役割・局面","3 母数固定","4 層別","5 次行動","6 漏斗","7 対照・代替説明","8 反証条件・候補"]
subs=["言い換え可能に","本来の出力を固定","定義を混ぜない","どこだけか局在化","支援距離まで追う","幾何→安全→選択","主因/副因/不支持","モデル参照を明記"]
for i,(s,sub) in enumerate(zip(steps,subs)):
    x=.25+i*1.46; c=GOLD if i in (2,5,7) else NAVY
    ax.add_patch(FancyBboxPatch((x,2.0),1.32,1.45,boxstyle="round,pad=0.06",fc=c,ec="none"))
    ax.text(x+.66,3.05,s,ha="center",va="center",color="white",fontsize=9,weight="bold")
    ax.text(x+.66,2.45,sub,ha="center",va="center",color="white",fontsize=7.5)
    if i<7: ax.annotate("",xy=(x+1.43,2.72),xytext=(x+1.34,2.72),arrowprops=dict(arrowstyle="->",color=STEEL,lw=2))
ax.text(6,1.35,"共通条件：母数明記 ／ ベレーザ除外の感度 ／ 到達位置・受け手の層別 ／ 15秒窓の重複確認 ／ 反証条件の事前固定",ha="center",fontsize=10,color=NAVY,
        bbox=dict(boxstyle="round,pad=0.5",fc=LIGHT,ec=STEEL))
ax.text(6,.55,"満たさない項目は、戦術変更の承認事項には回さない",ha="center",fontsize=10,color="#7A4A21",weight="bold")
save(fig,"deepening-steps.png")

# 2 Kitahara before after
fig,axes=plt.subplots(1,2,figsize=(12,4.8),gridspec_kw={"width_ratios":[1.25,1]})
fig.suptitle("図2　代表例 Kitahara：深掘りで「少ない場所」が局在化した",x=.02,ha="left",fontsize=15,color=NAVY,weight="bold")
ax=axes[0]
labels=["全完了パス\nHazekawa宛","前進するパス\nHazekawa宛"]
vals=[90/399*100,6/81*100]; dens=["90/399本","6/81本"]
bars=ax.barh(labels,vals,color=[STEEL,GOLD],height=.5); ax.set_xlim(0,30); ax.set_xlabel("割合（%）")
for b,v,d in zip(bars,vals,dens): ax.text(v+.6,b.get_y()+b.get_height()/2,f"{v:.1f}%（{d}）",va="center",fontsize=10)
ax.invert_yaxis(); ax.grid(axis="x",alpha=.25); ax.set_axisbelow(True)
for s in ["top","right"]: ax.spines[s].set_visible(False)
ax=axes[1]; ax.axis("off")
ax.text(.02,.92,"最初の置き方",fontsize=11,color=STEEL,weight="bold",transform=ax.transAxes)
ax.text(.02,.78,"「Hazekawaを見ていない」\n「Viklundにペースがない」",fontsize=12,color=NAVY,transform=ax.transAxes)
ax.annotate("",xy=(.5,.58),xytext=(.5,.68),xycoords="axes fraction",arrowprops=dict(arrowstyle="->",color=GOLD,lw=2.5))
ax.text(.02,.50,"深掘り後",fontsize=11,color=STEEL,weight="bold",transform=ax.transAxes)
ax.text(.02,.08,"少ないのは前進パスだけ\nペース不足は主因として不支持\n主因：Hazekawaの高さ、\nViklundの支援距離・受領位置、\nIFとWBの役割分担の未実現",fontsize=12,color=NAVY,transform=ax.transAxes,
        bbox=dict(boxstyle="round,pad=0.6",fc=BG,ec=GOLD))
save(fig,"kitahara-before-after.png")

# 3 priority roadmap
fig,ax=plt.subplots(figsize=(12,5.4))
items=["1 出口の沈み込み＋左ファーポスト","2 Sasai/Hazekawa負荷と代替","3 ウインガーブレーキ/SB加速器","4 煮込み型保持","5 ワイド→中央変換・奪取後の出し方","6 プレス評価・コーナー"]
notes=["失点源と出口をセット／選手同定が前提","補強判断に直結／交代後の母数が先","型が転用しやすい／後任基準","因果の向きが最も怪しい","仕組み解明が先／奪取後は安く確認","追跡と母数が揃うまで後回し"]
y=list(range(len(items)))[::-1]
ax.barh(y,[6,5,4,3,2,1],color=[NAVY,NAVY,STEEL,STEEL,LIGHT,LIGHT],height=.58)
for yi,it,nt in zip(y,items,notes):
    ax.text(.12,yi+.13,it,va="center",fontsize=11,color="white" if yi>=2 else NAVY,weight="bold")
    ax.text(.12,yi-.22,nt,va="center",fontsize=8.5,color="white" if yi>=2 else "#445")
ax.set_yticks([]); ax.set_xticks([]); ax.set_xlim(0,6.4)
for s in ax.spines.values(): s.set_visible(False)
title(ax,"図3　深掘りの優先順位1〜6","棒の長さは優先順位の表示であり、効果量ではない")
save(fig,"priority-roadmap.png")

# 4 evidence snapshot panels (separate denominators)
fig,axes=plt.subplots(2,2,figsize=(12,6.4))
fig.suptitle("図4　既存数値の入口（項目ごとに母数が違うため、横並び比較はしない）",x=.01,ha="left",fontsize=15,color=NAVY,weight="bold")
panels=[
 ("出口あり割合（定義・母数は要固定）",["ノジマ","相手"],[25.9,59.3],"%"),
 ("奪取直後1本目→シュート率",["後ろ 80局面","前 245局面","深い奪取 176局面"],[13.8,9.8,2.3],"%"),
 ("左/右起点の成功クロス→xG",["左 11本","右 10本"],[1.73,0.51],"xG合計"),
 ("コーナー15秒内シュート",["自軍 46本中","相手 40本中"],[4,5],"本"),
]
for ax,(t,lab,vals,unit) in zip(axes.flat,panels):
    bars=ax.bar(lab,vals,color=[GOLD,STEEL,NAVY][:len(vals)],width=.58)
    ax.set_title(t,loc="left",fontsize=11,color=NAVY,weight="bold")
    ax.set_ylabel(unit); ax.grid(axis="y",alpha=.25); ax.set_axisbelow(True)
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    for b,v in zip(bars,vals): ax.text(b.get_x()+b.get_width()/2,v*1.03,f"{v:g}",ha="center",fontsize=10,weight="bold")
    ax.set_ylim(0,max(vals)*1.22)
fig.text(.01,.01,"注：成功クロスだけの集計、コーナー定義の違いなど、各項目の留保は本文参照。数値は深掘りの入口であり結論ではない。",fontsize=9,color="#445")
save(fig,"evidence-snapshot.png")

# 5 pitch schematic: block exit + far post, wide to central
fig,axes=plt.subplots(1,2,figsize=(12,5.6))
fig.suptitle("図5　ピッチ模式図：優先1と変換機構（実座標ではなく、見る場所の模式）",x=.01,ha="left",fontsize=15,color=NAVY,weight="bold")
def pitch(ax,t):
    ax.set_xlim(0,105); ax.set_ylim(0,68); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(t,fontsize=11,color=NAVY,weight="bold")
    ax.add_patch(Rectangle((0,0),105,68,fc="#EAF0F4",ec=NAVY,lw=2))
    for x in [35,70]: ax.plot([x,x],[0,68],color=STEEL,ls="--",lw=1)
    for y in [13.84,24.84,43.16,54.16]: ax.plot([0,105],[y,y],color=STEEL,ls=":",lw=.8)
    ax.add_patch(Rectangle((0,13.84),16.5,40.32,fill=False,ec=NAVY))
    ax.add_patch(Rectangle((88.5,13.84),16.5,40.32,fill=False,ec=NAVY))
    ax.text(52,64,"攻撃方向 →",ha="center",fontsize=9,color=NAVY)
ax=axes[0]; pitch(ax,"優先1：出口の沈み込み＋左からファーポスト")
# own goal left, block deep, front player at x=52.5-23.4=29.1
for x,y in [(8,20),(8,34),(8,48),(16,24),(16,44),(24,34)]:
    ax.add_patch(Circle((x,y),2.2,fc=NAVY,ec="white"))
ax.add_patch(Circle((29.1,34),2.6,fc=GOLD,ec=NAVY,lw=1.5))
ax.text(29.1,27,"一番前の選手\n中央線から自陣側23.4m",ha="center",fontsize=8,color=NAVY,weight="bold")
ax.annotate("",xy=(48,34),xytext=(32,34),arrowprops=dict(arrowstyle="->",color=GOLD,lw=2,ls="--"))
ax.text(48,37,"出口？",fontsize=9,color="#7A4A21",weight="bold")
# opponent cross from left wide (screen top = left) to far post bottom
ax.add_patch(Circle((18,60),2.2,fc="white",ec=NAVY,lw=1.5))
ax.annotate("",xy=(6,24),xytext=(18,58),arrowprops=dict(arrowstyle="->",color=STEEL,lw=2,connectionstyle="arc3,rad=.25"))
ax.text(20,61,"左起点クロス",fontsize=8,color=NAVY)
ax.text(6,15,"ファーポスト",fontsize=8,color=NAVY,weight="bold")
ax=axes[1]; pitch(ax,"ワイド入口→中央出口：変換手段を同一局面で追う")
ax.add_patch(Circle((78,60),2.6,fc=GOLD,ec=NAVY)); ax.text(78,64,"ワイド入口58%",ha="center",fontsize=9,weight="bold",color=NAVY)
ax.add_patch(Circle((96,34),2.6,fc=NAVY,ec="white")); ax.text(92,27,"中央シュート75%",ha="center",fontsize=9,weight="bold",color=NAVY)
for rad,lab,y in [(.35,"ドリブル?",52),(.15,"短いパス?",44),(-.2,"こぼれ?",20)]:
    ax.annotate("",xy=(93,34),xytext=(80,58),arrowprops=dict(arrowstyle="->",color=STEEL,lw=1.6,ls="--",connectionstyle=f"arc3,rad={rad}"))
    ax.text(84,y,lab,fontsize=8,color="#445")
ax.text(52,6,"入口58%とシュート75%は分母が違う。同一局面で接続してから語る。",ha="center",fontsize=8.5,color="#7A4A21",weight="bold")
save(fig,"pitch-schematic.png")
print("done",os.listdir(OUT))
