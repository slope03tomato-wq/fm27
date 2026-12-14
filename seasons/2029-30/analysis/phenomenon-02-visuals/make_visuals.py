#!/usr/bin/env python3
"""現象2 図版（リリ）。入力は既存JSONと再検証JSONのみ。"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
plt.rcParams["font.family"]="Noto Sans CJK JP"
NAVY="#0B2535"; STEEL="#8597B2"; GOLD="#C49363"; BG="#FAF8F4"; RED="#B03A2E"
BASE=pathlib.Path(__file__).resolve().parent.parent
OUT=pathlib.Path(__file__).resolve().parent
R=json.load(open(BASE/"phenomenon-02-recheck.json"))
K=json.load(open(BASE/"kitahara-progressive-pass-analysis.json"))

def save(fig,name,foot):
    fig.text(0.01,0.01,foot,fontsize=7.5,color="#555555",wrap=True)
    fig.savefig(OUT/name,dpi=170,bbox_inches="tight",facecolor=BG); plt.close(fig); print(name)

def style(ax,title):
    ax.set_facecolor(BG); ax.set_title(title,fontsize=13,color=NAVY,loc="left",weight="bold")
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    ax.grid(axis="x",color=STEEL,alpha=.35)

# 図0 仮説地図
fig,ax=plt.subplots(figsize=(11,6)); fig.patch.set_facecolor(BG); ax.set_xlim(0,10); ax.set_ylim(0,6); ax.axis("off")
ax.add_patch(FancyBboxPatch((.2,2.3),3.1,1.5,boxstyle="round,pad=.08",fc=NAVY,ec=NAVY))
ax.text(1.75,3.55,"現象（1つ）",ha="center",color="white",weight="bold",fontsize=12)
ax.text(1.75,2.95,"Kitaharaが到達前に触れた\n保持局面ではシュート率が低いが\n前進するパスは多い",ha="center",color="white",fontsize=10)
hyps=[("A 受け手がViklund一択\n支援距離が遠い","主因に含まれる"),("B Hazekawaの高さが低く\n前進パスの受け手にならない","主因に含まれる"),
("C IF／WB役割分担が\n受領位置に表れていない","主因に含まれる"),("D Kitahara個人の\nパス選択・質","副因／主因として不支持"),
("E 定義差・局面選択の見かけ","主因に含まれる（大きさ）"),("F 代償と保持継続の利得","利得あり・代償は未分離")]
for i,(t,v) in enumerate(hyps):
    y=5.15-i*.82
    ax.annotate("",xy=(4.0,y+.25),xytext=(3.35,3.05),arrowprops=dict(arrowstyle="->",color=STEEL))
    ax.add_patch(FancyBboxPatch((4.05,y),3.6,.62,boxstyle="round,pad=.04",fc="white",ec=STEEL))
    ax.text(4.2,y+.31,t,va="center",fontsize=9,color=NAVY)
    ax.add_patch(FancyBboxPatch((7.8,y),2.0,.62,boxstyle="round,pad=.04",fc=GOLD if "主因" in v else "white",ec=GOLD))
    ax.text(8.8,y+.31,v,ha="center",va="center",fontsize=9,color=NAVY,weight="bold")
ax.set_title("図0 現象→仮説マップ（判定は予測と観察の照合）",fontsize=13,color=NAVY,loc="left",weight="bold")
save(fig,"hypothesis-map.png","母数・定義は本文2節。仮説は排他ではなく合成しうる。寄与率への分解はできていないため割合では示さない。")

# 図1 現象と層別
fig,axes=plt.subplots(1,2,figsize=(11,5.2)); fig.patch.set_facecolor(BG)
labels=["9試合\n全体","浦和除く\n8試合","ベレーザ\n除外","開始時FT\n除外","FT到達\n局面のみ"]
keys=["9matches","8matches_excl_urawa","beleza_excl","start_not_ft","arrive_ft_only"]
for j,key in enumerate(keys):
    for off,grp,col in [(-.18,"touched",GOLD),(.18,"not_touched",STEEL)]:
        d=R["kitahara_before_ft"][key][grp]
        axes[0].bar(j+off,d["rate_pct"],width=.34,color=col)
        axes[0].text(j+off,d["rate_pct"]+.4,f'{d["rate_pct"]}%\n{d["shot_seqs"]}/{d["n"]}',ha="center",fontsize=7.5,color=NAVY)
axes[0].set_xticks(range(len(labels)),labels,fontsize=8); axes[0].set_ylabel("局面内シュート率（%）"); axes[0].set_ylim(0,19)
axes[0].legend(["到達前に触れた","触れていない"],fontsize=8,frameon=False)
style(axes[0],"図1左 感度を変えても向きは残る"); axes[0].grid(axis="y",color=STEEL,alpha=.35)
others=R["other_players_before_ft"]
names=["Kitahara","Shimabukuro","Tsutsui","Sokolowska","Barreiros","Hazekawa","Viklund","Sasai","Tomoe"]
for i,name in enumerate(names):
    d=R["kitahara_before_ft"]["9matches"]["touched"] if name=="Kitahara" else others["Sokołowska" if name=="Sokolowska" else name]["touched"]
    axes[1].barh(i,d["rate_pct"],color=GOLD if name=="Kitahara" else STEEL)
    axes[1].text(d["rate_pct"]+.3,i,f'{d["rate_pct"]}%（{d["shot_seqs"]}/{d["n"]}局面）',va="center",fontsize=8,color=NAVY)
axes[1].set_yticks(range(len(names)),names,fontsize=9); axes[1].invert_yaxis(); axes[1].set_xlim(0,19)
axes[1].set_xlabel("到達前に触れた局面のシュート率（%、9試合）")
style(axes[1],"図1右 他選手が触れた局面との対照")
save(fig,"phenomenon-strata.png","保持局面955（9試合）。触れた＝イベント主体または完了パス受け手、到達前＝初回ファイナルサード進入より前。FT到達は途中で決まる量のため記述のみ。開始時FT局面は到達前区間がなく全て『触れていない』側に入る。")

# 図2 前進パスの漏斗・変換
fig,axes=plt.subplots(1,2,figsize=(11,5.2)); fig.patch.set_facecolor(BG)
comp=K["comparisons"]
players=[("Kitahara","kitahara_prog"),("Shimabukuro","shimabukuro_prog"),("他の後方選手","other_back_prog"),("Kitahara以外","team_excl_kitahara_prog")]
for i,(label,key) in enumerate(players):
    d=comp[key]; axes[0].barh(i,d["shot15_pct"],color=GOLD if i==0 else STEEL)
    axes[0].text(d["shot15_pct"]+.3,i,f'{d["shot15_pct"]}%（{d["shot15_n"]}/{d["n"]}本） xG/本 {d["xg15_per_pass"]}',va="center",fontsize=8.5,color=NAVY)
axes[0].set_yticks(range(4),[p[0] for p in players]); axes[0].invert_yaxis(); axes[0].set_xlim(0,17)
axes[0].set_xlabel("受領後15秒以内のシュート率（%）")
style(axes[0],"図2左 前進するパスの変換（主定義）")
cats=["ワイド到達","次が後ろ向き／喪失","15秒以内に喪失","中央喪失（警告）"]
vals_k=[76.5,64.2,55.6,6.2]; vals_s=[80.0,41.9,64.8,1.0]
for i in range(4):
    axes[1].barh(i-.18,vals_k[i],height=.34,color=RED if i==3 else GOLD,label="Kitahara 81本" if i==0 else None)
    axes[1].barh(i+.18,vals_s[i],height=.34,color=STEEL,label="Shimabukuro 105本" if i==0 else None)
    axes[1].text(vals_k[i]+1,i-.18,f"{vals_k[i]}%",va="center",fontsize=8.5,color=NAVY)
    axes[1].text(vals_s[i]+1,i+.18,f"{vals_s[i]}%",va="center",fontsize=8.5,color=NAVY)
axes[1].set_yticks(range(4),cats,fontsize=9); axes[1].invert_yaxis(); axes[1].set_xlim(0,95); axes[1].set_xlabel("割合（%）")
axes[1].legend(fontsize=8,frameon=False); style(axes[1],"図2右 到達先と次行動")
save(fig,"progression-funnel.png","主定義＝完了パスで前進量30/15/10m以上（Wyscout式）、9試合。15秒窓は重複計上があり集中場所の指標。中央喪失は自陣／ミドルサード中央・ハーフスペースでの15秒以内喪失。赤は警告のみ。")

# 図3 受け手と高さ
fig,axes=plt.subplots(1,2,figsize=(11,5.2)); fig.patch.set_facecolor(BG)
axes[0].barh([0,1],[90,6],color=[STEEL,GOLD]); axes[0].set_yticks([0,1],["Kitahara→Hazekawa\n全完了パス399本中","うち前進するパス\n81本中"],fontsize=9)
for i,v in enumerate([90,6]): axes[0].text(v+2,i,f"{v}本",va="center",color=NAVY,weight="bold")
axes[0].barh([2,3],[113,63],color=[STEEL,GOLD])
axes[0].set_yticks([0,1,2,3],["→Hazekawa 全399本中","→Hazekawa 前進81本中","→Viklund 全399本中","→Viklund 前進81本中"],fontsize=9)
for i,v in enumerate([90,6,113,63]): axes[0].text(v+2,i,f"{v}本",va="center",color=NAVY,weight="bold")
axes[0].invert_yaxis(); axes[0].set_xlim(0,135); axes[0].set_xlabel("本数（9試合）"); style(axes[0],"図3左 前進の受け手はViklundに寄る")
labels2=["Hazekawaが\n10m以上前方","Sasaiが\n10m以上前方","Hazekawa前方\n5m以上","Sasai前方\n5m以上"]
vals=[20.3,60.8,146/406*100,374/451*100]; dens=["73/359回","250/411回相当*","146/406回","374/451回"]
# 60.8%は完了パス母数411回の割合として本文記載。件数は割合から逆算しない表示にする
dens=["359回中","411回中","146/406回","374/451回"]
for i,v in enumerate(vals):
    axes[1].bar(i,v,color=GOLD if i%2==0 else STEEL)
    axes[1].text(i,v+1.5,f"{v:.1f}%\n{dens[i]}",ha="center",fontsize=8.5,color=NAVY)
axes[1].set_xticks(range(4),labels2,fontsize=8.5); axes[1].set_ylim(0,100); axes[1].set_ylabel("割合（%）")
style(axes[1],"図3右 内側の受け手の高さ"); axes[1].grid(axis="y",color=STEEL,alpha=.35)
save(fig,"receiver-height.png","左：Kitahara完了パス399本／前進するパス81本（9試合）。右：出し手が完了パスを蹴った時点（Hazekawa出場時359回、Sasai出場時411回）とパス試行母数（406回／451回）を併記。10mは前進定義由来の目安。")

# 図4 ピッチ模式図
fig,axes=plt.subplots(1,2,figsize=(11,6)); fig.patch.set_facecolor(BG)
for ax,title in zip(axes,["図4左 実測の形（模式）","図4右 役割分担の形（仮説・模式）"]):
    ax.set_xlim(-34,34); ax.set_ylim(-52,52); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title,fontsize=12,color=NAVY,weight="bold",loc="left")
    ax.add_patch(Rectangle((-34,-52),68,104,fc="white",ec=STEEL))
    for x in [-20.16,-9.16,9.16,20.16]: ax.plot([x,x],[-52,52],color=STEEL,alpha=.5,lw=1)
    for y in [-17,17]: ax.plot([-34,34],[y,y],color=STEEL,alpha=.5,lw=1)
    ax.text(0,49,"攻撃方向 ↑",ha="center",color=NAVY,fontsize=9)
    ax.text(-27,44,"左ワイド",ha="center",fontsize=8,color=NAVY); ax.text(-14.5,44,"左HS",ha="center",fontsize=8,color=NAVY)
def dot(ax,x,y,label,col=GOLD):
    ax.add_patch(Circle((x,y),2.6,fc=col,ec=NAVY)); ax.text(x+3.4,y,label,ha="left",va="center",fontsize=8.5,color=NAVY,weight="bold")
ax=axes[0]
dot(ax,-26,-5,"Kitahara"); dot(ax,-27,22,"Viklund"); dot(ax,-15,-3,"Hazekawa",STEEL); dot(ax,-5,28,"Otake",STEEL)
ax.annotate("",xy=(-27,18),xytext=(-26,-1),arrowprops=dict(arrowstyle="->",color=GOLD,lw=2.5))
ax.annotate("",xy=(-26,0),xytext=(-26,17),arrowprops=dict(arrowstyle="->",color=STEEL,lw=2,ls="--"))
ax.text(0,-46,"前進81本中63本がViklund宛\n次が後ろ向き／喪失64.2%（52/81本）\nHazekawaは同じ高さに多い",ha="center",fontsize=9,color=NAVY)
ax=axes[1]
dot(ax,-27,18,"Kitahara\n(WB)"); dot(ax,-14,24,"Viklund\n(IF)"); dot(ax,-15,8,"Hazekawa",STEEL); dot(ax,-5,32,"Otake",STEEL)
ax.annotate("",xy=(-15,21),xytext=(-25,18),arrowprops=dict(arrowstyle="->",color=GOLD,lw=2.5))
ax.annotate("",xy=(-15,14),xytext=(-15,11),arrowprops=dict(arrowstyle="->",color=STEEL,lw=2))
ax.text(0,-46,"外側供給はWB、内側受領はIF\nという分担が受領位置に\n表れるかを観察する候補",ha="center",fontsize=9,color=NAVY)
save(fig,"pitch-schematic.png","模式図であり実座標ではない。左の数値は別々の母数（前進するパス81本、9試合）の注記で、同時に起きた1場面ではない。右は役割設定から読める仮説の形で、承認待ち。")

# 図5 定義感度と代償
fig,axes=plt.subplots(1,2,figsize=(11,5.2)); fig.patch.set_facecolor(BG)
defs=["主定義\n30/15/10","FM近似\n25/15/10","単純\n10/5","単純\n10m","単純\n5m"]
kvals=[2.5,3.0,2.3,1.7,1.8]; svals=[10.5,12.3,8.4,7.1,8.3]; kn=[81,66,130,118,163]
for i in range(5):
    axes[0].bar(i-.18,kvals[i],width=.34,color=GOLD,label="Kitahara" if i==0 else None)
    axes[0].bar(i+.18,svals[i],width=.34,color=STEEL,label="Shimabukuro" if i==0 else None)
    axes[0].text(i-.18,kvals[i]+.3,f"{kvals[i]}%\n{kn[i]}本",ha="center",fontsize=7.5,color=NAVY)
axes[0].set_xticks(range(5),defs,fontsize=8); axes[0].set_ylabel("受領後15秒シュート率（%）"); axes[0].set_ylim(0,16)
axes[0].legend(fontsize=8,frameon=False); style(axes[0],"図5左 定義を変えても変換差は残る"); axes[0].grid(axis="y",color=STEEL,alpha=.35)
cats2=["FT到達率\n（局面）","局面継続\n中央値（秒）","終了後15秒\n相手シュート率","xG／局面\n×100"]
t=R["kitahara_before_ft"]["9matches"]["touched"]; n=R["kitahara_before_ft"]["9matches"]["not_touched"]
tv=[t["ft_arrive_pct"],t["dur_median_s"],t["opp_shot15after_pct"],t["xg_per_seq"]*100]
nv=[n["ft_arrive_pct"],n["dur_median_s"],n["opp_shot15after_pct"],n["xg_per_seq"]*100]
for i in range(4):
    axes[1].bar(i-.18,tv[i],width=.34,color=GOLD,label="触れた196局面" if i==0 else None)
    axes[1].bar(i+.18,nv[i],width=.34,color=STEEL,label="触れていない759局面" if i==0 else None)
    axes[1].text(i-.18,tv[i]+1.5,f"{tv[i]:.1f}",ha="center",fontsize=8,color=NAVY)
    axes[1].text(i+.18,nv[i]+1.5,f"{nv[i]:.1f}",ha="center",fontsize=8,color=NAVY)
axes[1].set_xticks(range(4),cats2,fontsize=8.5); axes[1].set_ylim(0,92); axes[1].legend(fontsize=8,frameon=False)
style(axes[1],"図5右 保持継続の利得と代償"); axes[1].grid(axis="y",color=STEEL,alpha=.35)
save(fig,"sensitivity-cost.png","左：9試合、各定義の前進するパス本数をKitahara側に併記。15秒窓は重複計上あり。右：保持局面955。FT到達・継続時間は途中で決まる量で記述のみ。終了後15秒窓も重複計上がありうる。")
print("done")
