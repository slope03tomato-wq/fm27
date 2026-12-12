#!/usr/bin/env python3
"""現象タイトル構成 項目5 の図版生成。入力は既存JSONと再検証JSONのみ。
再実行: python3 make_visuals.py（このフォルダにPNGを出力）"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch, Circle
import numpy as np
MODE = "05"
OUT = pathlib.Path(__file__).resolve().parent; FILES = OUT.parent
D = json.loads((FILES/"wide-to-central-and-regain-distribution-analysis.json").read_text())
R = json.loads((FILES/"phenomenon-05-06-recheck.json").read_text())
NAVY,STEEL,GOLD,RED,INK,MUTED,BG,GRID="#0B2535","#8597B2","#C49363","#D64541","#1c2b36","#5b6b78","#f7f5f1","#d9dee4"
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f: font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family":"Noto Sans CJK JP","text.color":INK,"axes.edgecolor":GRID,
 "axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":INK,"figure.facecolor":BG,
 "axes.facecolor":BG,"savefig.facecolor":BG})
def fig(title,sub,w=11,h=6.2):
    f=plt.figure(figsize=(w,h))
    f.patches.append(Rectangle((0,.885),1,.115,transform=f.transFigure,facecolor=NAVY,edgecolor="none",zorder=0))
    f.patches.append(Rectangle((0,.878),1,.007,transform=f.transFigure,facecolor=GOLD,edgecolor="none",zorder=0))
    f.text(.035,.982,title,fontsize=16,fontweight="bold",color="white",va="top")
    f.text(.035,.918,sub,fontsize=10.5,color="#c9d4e2",va="top"); return f
def foot(f,t): f.text(.035,.018,t,fontsize=8.5,color=MUTED,va="bottom",linespacing=1.5)
def save(f,n): f.savefig(OUT/n,dpi=200); plt.close(f); print("wrote",n)
def clean(ax):
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.grid(axis="y",color=GRID,lw=.7,zorder=0)
def bars(ax,labels,vals,labels2,colors,ymax=None,fs=9.5):
    x=np.arange(len(labels)); ax.bar(x,vals,color=colors,width=.62,zorder=3)
    top=ymax or max(vals)
    for xi,v,t in zip(x,vals,labels2): ax.text(xi,v+top*.02,t,ha="center",fontsize=fs,fontweight="bold",color=NAVY)
    ax.set_xticks(x); ax.set_xticklabels(labels,fontsize=fs); ax.set_ylim(0,top*1.25); clean(ax)
def grouped(ax,cats,series,ymax=None):
    # series: list of (name, vals, ns, color)
    x=np.arange(len(cats)); w=.8/len(series); top=ymax or max(max(s[1]) for s in series)
    for i,(name,vals,ns,col) in enumerate(series):
        ax.bar(x+(i-(len(series)-1)/2)*w,vals,width=w*.9,color=col,label=name,zorder=3)
        for xi,v,n in zip(x+(i-(len(series)-1)/2)*w,vals,ns):
            ax.text(xi,v+top*.015,f"{v:.1f}\n({n})",ha="center",fontsize=7.8,color=NAVY)
    ax.set_xticks(x); ax.set_xticklabels(cats,fontsize=9); ax.set_ylim(0,top*1.32); clean(ax)
    ax.legend(frameon=False,fontsize=9,loc="upper left")
def pitch(ax,ylim=(-52,52)):
    ax.set_xlim(-36,36); ax.set_ylim(*ylim); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((-34,ylim[0]+1),68,ylim[1]-ylim[0]-2,facecolor="#eef1f4",edgecolor=STEEL,lw=1.5))
    for lx in (-20.16,-9.16,9.16,20.16):
        ax.plot([lx,lx],[ylim[0]+1,ylim[1]-1],color=GRID,lw=1,ls="--")
    for ay in (-16.8,16.8):
        if ylim[0]<ay<ylim[1]: ax.plot([-34,34],[ay,ay],color=GRID,lw=1,ls="--")
    ax.add_patch(Rectangle((-20.16,35),40.32,16,facecolor="none",edgecolor=STEEL,lw=1.2))
    ax.text(0,49.5,"相手ゴール方向 ↑",ha="center",fontsize=9,color=MUTED)
    for lx,t in [(-27,"ワイド"),(-14.5,"HS"),(0,"中央"),(14.5,"HS"),(27,"ワイド")]:
        ax.text(lx,ylim[0]+2.5,t,ha="center",fontsize=8,color=MUTED)
def arrow(ax,p,q,col,label=None,rad=0,ls="-"):
    ax.add_patch(FancyArrowPatch(p,q,connectionstyle=f"arc3,rad={rad}",arrowstyle="-|>",
                 mutation_scale=16,color=col,lw=2.4,linestyle=ls,zorder=5))
    if label: ax.text((p[0]+q[0])/2+1.5,(p[1]+q[1])/2,label,fontsize=9,fontweight="bold",color=col,va="center")
def hypmap(fname,title,phen,hyps,foottext):
    f=fig(title,"現象は1つ、説明仮説は複数。判定は予測と観察の照合による（寄与率には分解しない）")
    ax=f.add_axes([0,0.08,1,0.78]); ax.set_xlim(0,100); ax.set_ylim(0,100); ax.axis("off")
    ax.add_patch(FancyBboxPatch((3,38),26,24,boxstyle="round,pad=1",facecolor=NAVY,edgecolor="none"))
    ax.text(16,50,phen,ha="center",va="center",color="white",fontsize=11,fontweight="bold",linespacing=1.6)
    cols={"主因":NAVY,"主因候補":NAVY,"副因":GOLD,"不支持":STEEL,"未分離":STEEL,"代償支持":GOLD}
    for i,(code,text,verdict) in enumerate(hyps):
        y=88-i*15.5
        ax.add_patch(FancyBboxPatch((38,y-6),42,12,boxstyle="round,pad=.6",facecolor="white",edgecolor=GRID))
        ax.text(40,y,f"{code} {text}",fontsize=10,va="center")
        ax.add_patch(FancyBboxPatch((83,y-6),14,12,boxstyle="round,pad=.6",facecolor=cols[verdict.split("\n")[0]],edgecolor="none"))
        ax.text(90,y,verdict,ha="center",va="center",color="white",fontsize=8.5 if "\n" in verdict else 10,fontweight="bold",linespacing=1.35)
        ax.plot([29,38],[50,y],color=STEEL,lw=1.2)
    foot(f,foottext); save(f,fname)

if MODE=="05":
    reg=D["regain"]["全9試合"]; regb=D["regain"]["ベレーザ除外7試合"]; rc=R["phenomenon05"]
    hypmap("fig0-hypothesis-map.png","図0 現象→仮説マップ（項目5）",
      "現象\n奪取後1本目が後ろの局面は\n同一局面シュート率が高い",
      [("A","確保してから出直す二段階が効く","主因候補\n（仮説Bと未分離）"),("B","後ろに出せる奪取自体が良い局面（選択）","未分離"),
       ("C","奪取ゾーン（深さ・レーン）の交絡","副因"),("D","相手前方人数・戻りの交絡","副因"),
       ("E","スコア・相手による変換差","副因"),("F","代償＝奪取直後のシュート機会の喪失","代償支持")],
      "母数: 奪取854局面のうち1本目のパス/クロスがある713局面（9試合）。Aの「幅を開く」部分は不支持で、実態は確保→前へ出直す形。")
    # fig1 phenomenon
    f=fig("図1 現象の大きさと感度","同一保持局面シュート率。後ろ14.9% 対 前8.4%（Fisher exact p=0.019）")
    ax=f.add_axes([.07,.18,.4,.62]); d=reg["by_direction"]
    bars(ax,["後ろ\n縦差-2m未満","横\n-2〜2m","前\n縦差2m超"],[d[k]["rate_pct"] for k in ["後ろ","横","前"]],
         [f"{d[k]['rate_pct']:.1f}%\n{d[k]['hit']}/{d[k]['n']}" for k in ["後ろ","横","前"]],[NAVY,STEEL,GOLD],ymax=16)
    ax.set_title("全9試合（713局面）",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("同一局面シュート率 %")
    ax2=f.add_axes([.56,.18,.4,.62]); db=regb["by_direction"]; ds=reg["by_direction_sign"]
    bars(ax2,["後ろ\nベレーザ除外","前\nベレーザ除外","後ろ\n符号のみ","前\n符号のみ"],
         [db["後ろ"]["rate_pct"],db["前"]["rate_pct"],ds["後ろ"]["rate_pct"],ds["前"]["rate_pct"]],
         [f"{v:.1f}%\n{h}/{n}" for v,h,n in [(db["後ろ"]["rate_pct"],db["後ろ"]["hit"],db["後ろ"]["n"]),
          (db["前"]["rate_pct"],db["前"]["hit"],db["前"]["n"]),(ds["後ろ"]["rate_pct"],ds["後ろ"]["hit"],ds["後ろ"]["n"]),
          (ds["前"]["rate_pct"],ds["前"]["hit"],ds["前"]["n"])]],[NAVY,GOLD,STEEL,STEEL],ymax=16)
    ax2.set_title("感度: ベレーザ除外7試合／方向の定義変更",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"母数: 1本目のパス/クロスがある奪取713局面（ベレーザ除外560局面）。1本目がない141局面はシュート率1.4%（2/141）で母数外。\n留保: 方向は選手の意図ではなく到達点−開始点の縦差。9試合のクラスターであり、p値は独立標本前提。")
    save(f,"fig1-phenomenon.png")
    # fig2 strata ay + third
    f=fig("図2 奪取位置で層別しても残るか（仮説C）","縦位置（ay、中央線0・相手ゴール方向が正）帯別とサード別の同一局面シュート率 %（括弧内は局面数）")
    ax=f.add_axes([.06,.2,.55,.58]); bins=["ay<-42","-42〜-17","-17〜0","0〜17","17<ay"]
    ab=rc["全9試合"]["by_aybin_x_dir"]
    grouped(ax,["深い\nay<-42","-42〜-17","-17〜0","0〜17","17<ay"],
      [("後ろ",[ab[b]["後ろ"]["rate_pct"] for b in bins],[ab[b]["後ろ"]["n"] for b in bins],NAVY),
       ("前",[ab[b]["前"]["rate_pct"] for b in bins],[ab[b]["前"]["n"] for b in bins],GOLD)],ymax=22)
    ax.set_title("奪取の縦位置帯別（713局面）",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("シュート率 %")
    ax2=f.add_axes([.68,.2,.28,.58]); td=reg["by_third_x_direction"]; thirds=["自陣サード","ミドルサード","ファイナルサード"]
    grouped(ax2,["自陣","ミドル","ファイナル"],
      [("後ろ",[td[t]["後ろ"]["rate_pct"] for t in thirds],[td[t]["後ろ"]["n"] for t in thirds],NAVY),
       ("前",[td[t]["前"]["rate_pct"] for t in thirds],[td[t]["前"]["n"] for t in thirds],GOLD)],ymax=22)
    ax2.set_title("サード別",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: 自陣サード〜中央線手前（ay -42〜0）では後ろが前を上回るが、0より前では差が消える。深い奪取（ay<-42、187局面）は全体4.8%。\n留保: 帯の中でも後ろの方が高い位置で奪っている可能性は残る（中央値 後ろay=-12.9m 対 前-23.9m）。ファイナルサードは43局面と小さい。")
    save(f,"fig2-strata-zone.png")
    # fig3 mechanism & cost
    f=fig("図3 確保→出直しの形と代償（仮説A・F）","後ろは奪取直後のシュートではなく作り直しとして現れる。15秒窓は同一局面内のみの計上")
    ax=f.add_axes([.07,.2,.42,.58]); det=rc["全9試合"]["by_dir_detail"]
    grouped(ax,["ファイナルサード\n到達率","奪取後15秒以内\nシュート率","1本目が5m超\n外側（幅を開く）"],
      [("後ろ",[det["後ろ"]["reached_ft"]["rate_pct"],det["後ろ"]["shot15"]["rate_pct"],det["後ろ"]["first_widens"]["rate_pct"]],
        [det["後ろ"]["n"]]*3,NAVY),
       ("前",[det["前"]["reached_ft"]["rate_pct"],det["前"]["shot15"]["rate_pct"],det["前"]["first_widens"]["rate_pct"]],
        [det["前"]["n"]]*3,GOLD)],ymax=95)
    ax.set_title("後ろ181局面 対 前430局面（%）",fontsize=11,fontweight="bold",color=NAVY)
    ax2=f.add_axes([.58,.2,.38,.58]); sd=reg["second_dir_after_first"]["後ろ"]; tot=sum(sd.values())
    bars(ax2,["2本目: 前","2本目: 後ろ","2本目: 横"],[100*sd[k]/tot for k in ["前","後ろ","横"]],
         [f"{100*sd[k]/tot:.0f}%\n{sd[k]}/{tot}" for k in ["前","後ろ","横"]],[NAVY,STEEL,GOLD],ymax=75)
    ax2.set_title("1本目が後ろの局面の2本目の方向",fontsize=11,fontweight="bold",color=NAVY); ax2.set_ylabel("%")
    foot(f,"読み方: 後ろは到達率86.2%（前70.7%）で2本目は67%が前。ただし15秒以内シュートは1.1%対2.6%と逆転し、奪取直後のシュート機会の代償がある。\n留保: 到達・2本目は途中で決まる量であり経路の記述。15秒窓は重複計上はないが、局面終了による打ち切りがあり得る。")
    save(f,"fig3-mechanism-cost.png")
    # fig4 pitch schematic
    f=fig("図4 模式図: 奪取位置の中央値と出し方","模式図（実配置ではない）。縦位置は方向別の奪取ay中央値、横位置は模式として置いた")
    ax=f.add_axes([.28,.12,.44,.72]); pitch(ax)
    ax.scatter([0],[-12.9],s=220,color=NAVY,zorder=6); ax.text(4,-10,"後ろ181局面\n奪取ay中央値-12.9m",fontsize=10,fontweight="bold",color=NAVY,va="center")
    arrow(ax,(0,-14),(-6,-24),NAVY)
    ax.text(3,-20,"1本目 後ろ",fontsize=9,fontweight="bold",color=NAVY)
    arrow(ax,(-6,-24),(2,2),GOLD,rad=-.25)
    ax.text(-13,-6,"2本目 前 67%",fontsize=9,fontweight="bold",color="#8a6238")
    ax.scatter([-16],[-23.9],s=220,color=GOLD,zorder=6); ax.text(-33,-28,"前430局面\n奪取ay中央値-23.9m",fontsize=10,fontweight="bold",color="#8a6238",va="center")
    arrow(ax,(-16,-22),(-22,-4),GOLD,rad=.15)
    ax.text(-31,-8,"1本目 前",fontsize=9,fontweight="bold",color="#8a6238")
    ax.text(0,28,"ファイナルサード到達 後ろ86.2% / 前70.7%",ha="center",fontsize=10.5,fontweight="bold",color=NAVY,
            bbox=dict(facecolor="white",edgecolor=GRID,boxstyle="round,pad=.4"))
    foot(f,"母数: 1本目がある奪取713局面（9試合）。模式図であり、選手配置・受け手の向き・寄せは描いていない。\n留保: 中央値の差（11m）は仮説B・Cの交絡そのものであり、この図は方向の効果を証明しない。")
    save(f,"fig4-pitch-schematic.png")
    # fig5 context score/opp/method
    f=fig("図5 スコア・相手前方人数（仮説D・E）","同一局面シュート率 %（括弧内は局面数）。小さいセルは判定に使わない")
    ax=f.add_axes([.06,.2,.44,.58]); sc=rc["全9試合"]["by_score_x_dir"]
    grouped(ax,["リード","同点","ビハインド"],
      [("後ろ",[sc[s]["後ろ"]["rate_pct"] for s in ["リード","同点","ビハインド"]],
        [sc[s]["後ろ"]["n"] for s in ["リード","同点","ビハインド"]],NAVY),
       ("前",[sc[s]["前"]["rate_pct"] for s in ["リード","同点","ビハインド"]],
        [sc[s]["前"]["n"] for s in ["リード","同点","ビハインド"]],GOLD)],ymax=28)
    ax.set_title("スコア別（713局面）",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("シュート率 %")
    ax2=f.add_axes([.57,.2,.39,.58]); od=reg["by_opp_ahead_x_direction"]
    grouped(ax2,["相手前方\n4〜6人","相手前方\n7人以上"],
      [("後ろ",[od[k]["後ろ"]["rate_pct"] for k in ["4-6人","7人以上"]],[od[k]["後ろ"]["n"] for k in ["4-6人","7人以上"]],NAVY),
       ("前",[od[k]["前"]["rate_pct"] for k in ["4-6人","7人以上"]],[od[k]["前"]["n"] for k in ["4-6人","7人以上"]],GOLD)],ymax=30)
    ax2.set_title("相手前方人数別（0〜3人は小標本で省略）",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: スコアの3区分とも後ろが前を上回る。相手前方7人以上（621局面）でも後ろ14.4%対前7.6%。\n留保: ビハインド後ろは13局面、相手前方4〜6人の後ろは16局面と小さい。相手前方人数の中央値は後ろ9人・前10人で交絡は残る。")
    save(f,"fig5-context.png")

else:
    conv=D["conversion"]["全9試合"]; convb=D["conversion"]["ベレーザ除外7試合"]
    cent=D["centralize_means"]["全9試合"]; rc=R["phenomenon06"]
    hypmap("fig0-hypothesis-map.png","図0 現象→仮説マップ（項目6）",
      "現象\nファイナルサード入口はワイドに偏り\nシュートは中央に集まる",
      [("A","ハーフスペース経由の短いパスで中央へ","主因"),("B","保持者の運搬（ドリブル）で内側へ","不支持"),
       ("C","クロスの到達・こぼれで中央へ","主因"),("D","相手の弾き返し・こぼれ球で中央へ","不支持"),
       ("E","分母違いの見かけ（入口とシュートの別集計）","副因"),("F","入口の偏り自体が問題（行き止まり）","不支持")],
      "母数: ファイナルサード入口569局面（9試合）と、ワイド/ハーフスペース入口→中央シュート48局面。Cの「こぼれ」は主手段0局面で、クロス到達19局面が実態。")
    # fig1 denominator
    f=fig("図1 分母をそろえると何が残るか（仮説E）","入口の偏りとシュートの偏りは別母数。同一局面で接続すると変換率が見える")
    ax=f.add_axes([.07,.2,.4,.58]); m=conv["matrix"]
    bars(ax,["ワイド入口","ハーフスペース入口","中央入口"],[m[k]["share_pct"] for k in ["ワイド","ハーフスペース","中央"]],
         [f"{m[k]['share_pct']:.1f}%\n{m[k]['entries']}/569" for k in ["ワイド","ハーフスペース","中央"]],[NAVY,STEEL,GOLD],ymax=70)
    ax.set_title("入口レーンの構成（入口569局面）",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("%")
    ax2=f.add_axes([.56,.2,.4,.58]); sh=D["all_shots_lane"]["全9試合"]
    bars(ax2,["中央シュート","ハーフスペース\nシュート","ワイドシュート"],
         [100*sh["中央"]/sh["total"],100*sh["ハーフスペース"]/sh["total"],0],
         [f"74.4%\n{sh['中央']}/{sh['total']}",f"25.6%\n{sh['ハーフスペース']}/{sh['total']}","0%\n0/86"],[NAVY,STEEL,GOLD],ymax=82)
    ax2.set_title("全シュートのレーン構成（シュート86本）",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: 62.7%と74.4%は母数が違う（入口569局面 対 シュート86本）ため、差し引きで変換率は出ない。同一局面接続は図2。\n留保: 全シュート86本はすべて入口後のシュートで、入口後にシュートした79局面との差7本は同一局面内の2本目以降である。")
    save(f,"fig1-denominator.png")
    # fig2 entry outcomes
    f=fig("図2 入口レーン別の結末（同一局面接続、仮説F）","シュート率はワイド入口と中央入口が同水準。劣るのはハーフスペース入口とワイド入口のxG/入口")
    ax=f.add_axes([.07,.2,.42,.58]); lanes=["ワイド","ハーフスペース","中央"]
    grouped(ax,lanes,
      [("シュート率",[m[k]["shot_rate_pct"] for k in lanes],[m[k]["entries"] for k in lanes],NAVY),
       ("中央シュート率",[m[k]["central_shot_rate_pct"] for k in lanes],[m[k]["entries"] for k in lanes],GOLD)],ymax=20)
    ax.set_title("全9試合（入口569局面）%",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("%")
    ax2=f.add_axes([.58,.2,.38,.58]); mb=convb["matrix"]
    bars(ax2,["ワイド","ハーフスペース","中央"],[m[k]["xg_per_entry"]*100 for k in lanes],
         [f"xG/入口 {m[k]['xg_per_entry']:.3f}\nベレーザ除外 {mb[k]['xg_per_entry']:.3f}" for k in lanes],
         [NAVY,STEEL,GOLD],ymax=5)
    ax2.set_title("入口1局面あたりxG（×100表示）",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: シュート率はワイド15.1%・中央15.5%・ハーフスペース9.4%。ただしxG/入口は中央0.041でワイド0.021の約2倍。\n留保: 中央入口は84局面と小さく、xGは少数の大きなシュートに左右される。ベレーザ除外7試合でも形は同じ。")
    save(f,"fig2-entry-outcomes.png")
    # fig3 means
    f=fig("図3 中央レーンへ入った瞬間の手段（仮説A〜D）","ワイド/ハーフスペース入口→中央シュート48局面の分類")
    ax=f.add_axes([.07,.2,.42,.58]); means=cent["means"]
    labels=["パス到達\nショートパス","クロスの到達","パス到達\nミドルパス","運搬\n（ドリブル）"]
    keys=["パス到達で中央へ（ショートパス）","クロスの到達で中央へ","パス到達で中央へ（ミドルパス）","保持者の運搬（ドリブル）で中央へ"]
    bars(ax,labels,[means.get(k,0) for k in keys],[f"{means.get(k,0)}局面\n{100*means.get(k,0)/48:.0f}%" for k in keys],
         [NAVY,GOLD,STEEL,STEEL],ymax=24)
    ax.set_title("中央化48局面の手段",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("局面数")
    ax2=f.add_axes([.58,.2,.38,.58]); sl=cent["detail_start_lane"]
    bars(ax2,["ハーフスペースから","中央から","ワイドから"],[sl.get(k,0) for k in ["ハーフスペース","中央","ワイド"]],
         [f"{sl.get(k,0)}局面" for k in ["ハーフスペース","中央","ワイド"]],[NAVY,STEEL,GOLD],ymax=20)
    ax2.set_title("中央化パスの開始レーン（パス28局面）",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: 最後の中央化パスはハーフスペース/中央発が26/28局面で、ワイドから直接は2局面。パス限定の横移動量中央値9.5m・距離中央値11.9m（クロス到達の横移動量中央値は28.6m）。\n留保: 分類は中央レーンへ入った瞬間の前後2秒のイベントによる。こぼれ・弾き返しが主手段の局面は0。")
    save(f,"fig3-centralize-means.png")
    # fig4 pitch schematic
    f=fig("図4 模式図: ワイド→ハーフスペース→中央の2段階","模式図（実配置ではない）。入口位置は中央値（ay=17.5m、|lx|中央値29.5m）に置いた")
    ax=f.add_axes([.28,.12,.44,.72]); pitch(ax,ylim=(-6,52))
    ax.scatter([-29.5],[17.5],s=220,color=NAVY,zorder=6)
    ax.text(-24,11,"ワイド入口 357局面",ha="left",fontsize=10,fontweight="bold",color=NAVY)
    arrow(ax,(-27,19),(-15,26),STEEL,"内側へ")
    ax.scatter([-15],[27],s=160,color=STEEL,zorder=6)
    ax.text(-24,31,"ハーフスペース",ha="left",fontsize=10,fontweight="bold",color=NAVY)
    arrow(ax,(-13,26),(-3,34),NAVY)
    ax.text(-8,27,"短いパス",fontsize=9,fontweight="bold",color=NAVY)
    arrow(ax,(-28,24),(-4,38),GOLD,rad=.18)
    ax.text(-27,33,"クロス到達",fontsize=9,fontweight="bold",color="#8a6238")
    ax.scatter([0],[36],s=260,marker="*",color=GOLD,edgecolor=NAVY,zorder=6)
    ax.text(3,36,"中央シュート\nワイド入口から37局面",fontsize=10,fontweight="bold",color=NAVY,va="center")
    ax.text(0,45,"中央値12.8秒・パス3本（ワイド入口→中央シュート）",ha="center",fontsize=10.5,fontweight="bold",color=NAVY,
            bbox=dict(facecolor="white",edgecolor=GRID,boxstyle="round,pad=.4"))
    foot(f,"母数: 入口569局面、ワイド入口→中央シュート37局面（9試合）。模式図であり選手配置・相手のスライドは描いていない。\n留保: 矢印の太さは本数を表さない。手段の内訳は図3（パス到達28局面・クロス到達19局面・運搬1局面、48局面中）。")
    save(f,"fig4-pitch-schematic.png")
    # fig5 lateral passes
    f=fig("図5 一本の大きな横パスはどれだけあるか","ファイナルサード発パス1,267本の横移動。既存「大きな横パス3%」との接続")
    ax=f.add_axes([.07,.2,.42,.58]); ft=D["ft_lateral_passes"]["全9試合"]
    bars(ax,["横移動10m以上","横移動15m以上","ワイド→中央\n一本で到達","ワイド→HS/中央\n一本で到達"],
         [ft["lateral_ge10_pct"],ft["lateral_ge15_pct"],100*ft["wide_to_central"]/ft["passes"],
          100*ft["wide_to_half_or_central"]/ft["passes"]],
         [f"{ft['lateral_ge10_pct']:.1f}%\n{ft['lateral_ge10']}本",f"{ft['lateral_ge15_pct']:.1f}%\n{ft['lateral_ge15']}本",
          f"1.3%\n{ft['wide_to_central']}本",f"20.1%\n{ft['wide_to_half_or_central']}本"],
         [STEEL,STEEL,NAVY,GOLD],ymax=38)
    ax.set_title("ファイナルサード発パス1,267本",fontsize=11,fontweight="bold",color=NAVY); ax.set_ylabel("%")
    ax2=f.add_axes([.58,.2,.38,.58]); fp=rc["FT発パス開始レーン別"]
    grouped(ax2,["ワイド発","HS発","中央発"],
      [("到達: 中央",[100*fp[k]["end_lane"].get("中央",0)/fp[k]["n"] for k in ["ワイド","ハーフスペース","中央"]],
        [fp[k]["n"] for k in ["ワイド","ハーフスペース","中央"]],NAVY),
       ("到達: HS",[100*fp[k]["end_lane"].get("ハーフスペース",0)/fp[k]["n"] for k in ["ワイド","ハーフスペース","中央"]],
        [fp[k]["n"] for k in ["ワイド","ハーフスペース","中央"]],GOLD)],ymax=45)
    ax2.set_title("開始レーン別の到達レーン %",fontsize=11,fontweight="bold",color=NAVY)
    foot(f,"読み方: 横移動10m以上のパス自体は32.3%あるが、ワイドから一本で中央へ届くのは1.3%。ワイド発は39.4%がハーフスペース到達。\n留保: パス本数の母数であり局面の母数ではない。クロスは含まない（パス種別のみ、スローイン除外）。")
    save(f,"fig5-lateral-passes.png")
