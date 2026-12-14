#!/usr/bin/env python3
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from pathlib import Path
plt.rcParams["font.family"]="Noto Sans CJK JP"; plt.rcParams["axes.unicode_minus"]=False
NAVY,STEEL,GOLD,RED="#0B2535","#8597B2","#C49363","#B03A2E"
OUT=Path(__file__).parent
def save(fig,name):
    fig.tight_layout(); fig.savefig(OUT/name,dpi=160,bbox_inches="tight",facecolor="white"); plt.close(fig); print(name)
def foot(fig,t): fig.text(0.01,-0.01,t,fontsize=8,color="#555555",ha="left",wrap=True)
def style(ax,title):
    ax.set_title(title,fontsize=13,color=NAVY,weight="bold",loc="left")
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    ax.grid(axis="x",alpha=.25); ax.set_axisbelow(True)

# 図0 仮説地図
fig,ax=plt.subplots(figsize=(10,5.2)); ax.axis("off")
ax.set_title("図0 現象→仮説地図（項目9）",fontsize=14,color=NAVY,weight="bold",loc="left")
ax.add_patch(FancyBboxPatch((0.02,0.38),0.30,0.30,boxstyle="round,pad=0.01",fc=NAVY,ec=NAVY))
ax.text(0.17,0.53,"現象\nTomoe右ワイド受領331回\n後ろ向き104回（31.4%）\n戻し完了122回（36.9%）",color="white",ha="center",va="center",fontsize=10,weight="bold")
hyps=[("A 受領条件","副因"),("B 内側受け手への寄せ","主因に含まれる"),("C 保持継続・作り直しとして機能","主因に含まれる"),
      ("D 相手SB対応・能力差","未分離"),("E 反対側分岐の細さ","主因"),("F 代償","一部支持")]
for i,(h,v) in enumerate(hyps):
    y=0.86-i*0.145
    ax.add_patch(FancyBboxPatch((0.48,y-0.055),0.34,0.11,boxstyle="round,pad=0.008",fc="white",ec=STEEL))
    ax.text(0.50,y,h,fontsize=10,color=NAVY,va="center")
    ax.text(0.85,y,v,fontsize=10,color=GOLD,va="center",weight="bold")
    ax.annotate("",xy=(0.48,y),xytext=(0.32,0.53),arrowprops=dict(arrowstyle="->",color=STEEL,lw=1))
ax.set_xlim(0,1); ax.set_ylim(0,1)
foot(fig,"母数: 9試合、Tomoe右ワイド受領331回。判定は予測と観察の照合。寄与率への分解はしていない。")
save(fig,"fig0-hypothesis-map.png")

# 図1 次行動と対照
fig,axes=plt.subplots(1,2,figsize=(10,4.6),gridspec_kw={"width_ratios":[1.2,1]})
labels=["後ろ向き","横向き","前向き","クロス","シュート","次行動なし"]; vals=[31.4,7.9,24.8,12.7,0.6,22.7]
cols=[NAVY,STEEL,GOLD,"#5B7A99","#B03A2E","#C9CFD6"]
axes[0].barh(labels[::-1],vals[::-1],color=cols[::-1])
for i,v in enumerate(vals[::-1]): axes[0].text(v+0.6,i,f"{v}%",va="center",fontsize=10)
axes[0].set_xlim(0,38); axes[0].set_xlabel("%（受領331回）"); style(axes[0],"図1左 Tomoe右ワイド受領の次行動")
who=["Tomoe右\n331回","Viklund左\n191回","Hamada右\n68回"]; back=[31.4,38.7,33.8]; cross=[12.7,8.4,25.0]
y=range(3); axes[1].barh([i+0.2 for i in y],back,height=.36,color=NAVY,label="後ろ向き")
axes[1].barh([i-0.2 for i in y],cross,height=.36,color=GOLD,label="クロス")
axes[1].set_yticks(list(y)); axes[1].set_yticklabels(who); axes[1].invert_yaxis()
axes[1].set_xlabel("%"); axes[1].legend(frameon=False,fontsize=9); style(axes[1],"図1右 対照（役割・起用場面が違う）")
foot(fig,"母数: 9試合のワイド受領。次行動なし=喪失+保持継続。対照は個人差の断定に使わない。")
save(fig,"fig1-next-action.png")

# 図2 層別
fig,ax=plt.subplots(figsize=(10,5))
rows=[("Sasai受けられる位置 70回",27.1,45.7,4.3),("Sasai受けられない位置 261回",32.6,19.2,14.9),
      ("ファイナルサード受領 149回",28.2,16.1,23.5),("ミドルサード受領 161回",33.5,31.1,4.3),
      ("自陣サード受領 21回",38.1,38.1,0.0)]
y=list(range(len(rows)))
for j,(lab,col) in enumerate([("後ろ向き",NAVY),("前向き",GOLD),("クロス","#5B7A99")]):
    vals=[r[j+1] for r in rows]
    ax.barh([i+(j-1)*0.24 for i in y],vals,height=.22,color=col,label=lab)
    for i,v in enumerate(vals): ax.text(v+0.7,i+(j-1)*0.24,f"{v}%",va="center",fontsize=8)
ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(0,55)
ax.set_xlabel("%（各層の受領回数）"); ax.legend(frameon=False,ncol=3,fontsize=9)
style(ax,"図2 層別：受領サードと内側受け手の位置")
foot(fig,"母数: Tomoe右ワイド受領331回（9試合）。Sasai層はサード構成と交絡する。自陣サード21回は小さい。")
save(fig,"fig2-strata.png")

# 図3 戻した後
fig,axes=plt.subplots(1,2,figsize=(10,4.6))
cats=["中央/HS到達","右ワイド再到達","左到達","シュートあり","保持喪失"]
allv=[36.9,51.6,18.0,9.0,51.6]; excl=[38.0,48.9,17.4,12.0,50.0]; bel=[33.3,60.0,20.0,0.0,56.7]
y=list(range(len(cats)))
for off,vals,lab,col in [(0.25,allv,"全9試合 122回",NAVY),(0,excl,"ベレーザ除外7試合 92回",GOLD),(-0.25,bel,"ベレーザ2試合 30回",RED)]:
    axes[0].barh([i+off for i in y],vals,height=.23,color=col,label=lab)
axes[0].set_yticks(y); axes[0].set_yticklabels(cats); axes[0].invert_yaxis(); axes[0].set_xlabel("%（戻し完了後15秒）")
axes[0].legend(frameon=False,fontsize=8); style(axes[0],"図3左 戻し完了後の展開")
acts=["クロス42回","前向き82回","横向き26回","後ろ向き104回","次行動なし75回"]
shot=[21.4,4.9,0.0,5.8,2.7]; loss=[83.3,64.6,53.8,37.5,65.3]
y=list(range(len(acts)))
axes[1].barh([i+0.2 for i in y],shot,height=.36,color=GOLD,label="受領後15秒シュートあり%")
axes[1].barh([i-0.2 for i in y],loss,height=.36,color=STEEL,label="受領後15秒保持喪失%")
axes[1].set_yticks(y); axes[1].set_yticklabels(acts); axes[1].invert_yaxis(); axes[1].set_xlabel("%")
axes[1].legend(frameon=False,fontsize=8); style(axes[1],"図3右 次行動別の結末")
foot(fig,"時間窓15秒は重複計上があり得る集中場所の指標で、因果ではない。右は次行動シュート2回を除く。赤はベレーザ戦シュート0の警告のみ。")
save(fig,"fig3-after-return.png")

# 図4 ピッチ模式図
fig,ax=plt.subplots(figsize=(10,5.4)); ax.set_xlim(0,105); ax.set_ylim(0,68); ax.axis("off")
ax.add_patch(Rectangle((0,0),105,68,fc="#EEF2F5",ec=NAVY,lw=2))
for x in [35,70]: ax.plot([x,x],[0,68],color=STEEL,lw=1,ls="--")
for yy in [13.6,27.2,40.8,54.4]: ax.plot([0,105],[yy,yy],color=STEEL,lw=.7,ls=":")
ax.text(87,65,"ファイナルサード",ha="center",fontsize=9,color=NAVY)
ax.text(52,65,"ミドルサード",ha="center",fontsize=9,color=NAVY)
ax.text(98,34,"相手\nゴール",ha="center",va="center",fontsize=9,color=NAVY,weight="bold")
# 右ワイド=下側に置く模式
pts={"Tomoe\n右ワイド受領":(72,7),"Sasai\n内側（寄せ中央値2.92m）":(71,20),
     "Shimabukuro\n後方12.93m":(59,8),"左側への到達\n18.0%":(76,58)}
for lab,(x,yy) in pts.items():
    ax.scatter([x],[yy],s=260,color=GOLD,edgecolor=NAVY,zorder=3)
    ax.text(x,yy-4.5,lab,ha="center",va="top",fontsize=9,color=NAVY)
ax.annotate("",xy=(60,9),xytext=(70,8),arrowprops=dict(arrowstyle="->",color=NAVY,lw=2))
ax.text(65,12,"戻し完了122回",ha="center",fontsize=9,color=NAVY)
ax.annotate("",xy=(74,54),xytext=(66,24),arrowprops=dict(arrowstyle="->",color=STEEL,lw=1.5,ls="--"))
ax.annotate("",xy=(84,10),xytext=(74,7),arrowprops=dict(arrowstyle="->",color=GOLD,lw=2))
ax.text(84,14,"クロス42回\nハイボール寄り",fontsize=9,color=NAVY)
ax.set_title("図4 右サイドの形（模式図・実配置ではない）",fontsize=13,color=NAVY,weight="bold",loc="left")
foot(fig,"模式図: 別々の母数の中央値（受領331回、戻し完了122回）を注記した配置。同時に起きた1場面ではない。")
save(fig,"fig4-pitch-schematic.png")

# 図5 SBと感度
fig,axes=plt.subplots(1,2,figsize=(10,4.6))
who=["Shimabukuro\n424本","Kitahara\n399本"]; prog=[24.8,20.3]; backp=[20.0,35.6]; gain=[9.86,2.41]
y=[0,1]
axes[0].barh([i+0.2 for i in y],prog,height=.36,color=NAVY,label="プログレッシブ%")
axes[0].barh([i-0.2 for i in y],backp,height=.36,color=STEEL,label="後ろ向き%")
for i,g in enumerate(gain): axes[0].text(38,i,f"前進量中央値 +{g}m",va="center",fontsize=10,color=GOLD,weight="bold")
axes[0].set_yticks(y); axes[0].set_yticklabels(who); axes[0].invert_yaxis(); axes[0].set_xlim(0,58)
axes[0].legend(frameon=False,fontsize=8); style(axes[0],"図5左 SB完了パスの前進")
labs=["全9試合\n331回","ベレーザ除外\n263回","ベレーザのみ\n68回"]; back=[31.4,28.9,41.2]; cross=[12.7,14.1,7.4]
y=list(range(3))
axes[1].barh([i+0.2 for i in y],back,height=.36,color=NAVY,label="後ろ向き%")
axes[1].barh([i-0.2 for i in y],cross,height=.36,color=GOLD,label="クロス%")
axes[1].set_yticks(y); axes[1].set_yticklabels(labs); axes[1].invert_yaxis(); axes[1].set_xlabel("%")
axes[1].legend(frameon=False,fontsize=9); style(axes[1],"図5右 ベレーザ除外感度")
foot(fig,"母数: SB完了パスとTomoe右ワイド受領（9試合）。左右は役割が違うため個人の優劣比較にしない。")
save(fig,"fig5-sb-sensitivity.png")
