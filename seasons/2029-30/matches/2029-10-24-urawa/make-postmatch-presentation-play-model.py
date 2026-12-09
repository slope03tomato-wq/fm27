#!/usr/bin/env python3
# ノエル構成 / ルチル精査反映：モデル→戦略→検証、集計済み数値のみ、目的4つ
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
import os

for p in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]:
    fm.fontManager.addfont(p)
plt.rcParams["font.family"] = "Noto Sans CJK JP"

NAVY="#0B2535"; STEEL="#8597B2"; GOLD="#C49363"; RED="#D64541"; BG="#F4F1EA"; INK="#16232C"; WHITE="#FFFFFF"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"postmatch-presentation-play-model.pdf")
W,H=13.333,7.5

def page(pdf, title, num):
    fig=plt.figure(figsize=(W,H)); fig.patch.set_facecolor(BG)
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,16); ax.set_ylim(0,9); ax.axis("off")
    ax.add_patch(Rectangle((0,8.25),16,0.75,color=NAVY))
    ax.add_patch(Rectangle((0,8.18),16,0.07,color=GOLD))
    ax.text(0.55,8.62,"浦和戦 試合後分析｜ゲームモデル→戦略→検証",color=STEEL,fontsize=11,va="center")
    ax.text(15.45,8.62,num,color=STEEL,fontsize=11,va="center",ha="right")
    ax.text(0.55,7.72,title,color=NAVY,fontsize=24,weight="bold",va="center")
    return fig,ax

def save(pdf,fig):
    pdf.savefig(fig); plt.close(fig)

def bullets(ax,x,y,items,size=15,gap=0.62):
    for it in items:
        if isinstance(it,tuple): t,c,b=it
        else: t,c,b=it,INK,False
        ax.text(x,y,"●",color=GOLD,fontsize=size-3,va="top")
        ax.text(x+0.32,y,t,color=c,fontsize=size,va="top",weight="bold" if b else "normal",linespacing=1.35)
        y-=gap*(1+t.count("\n"))
    return y

def card(ax,x,y,w,h,head,body,headcolor=NAVY,bsize=13.5):
    ax.add_patch(FancyBboxPatch((x,y-h),w,h,boxstyle="round,pad=0.06,rounding_size=0.12",fc=WHITE,ec=STEEL,lw=1.2))
    ax.text(x+0.25,y-0.32,head,color=headcolor,fontsize=16,weight="bold",va="top")
    ax.text(x+0.25,y-0.88,body,color=INK,fontsize=bsize,va="top",linespacing=1.45)

def ref(ax,text):
    ax.text(0.55,0.32,text,color="#5A6B78",fontsize=10.5,va="bottom",linespacing=1.35)

def bar(ax,x,y,w,label,val,maxv,color,unit=""):
    ax.text(x,y+0.14,label,fontsize=13,color=INK,va="center")
    ax.add_patch(Rectangle((x+3.1,y),w,0.28,color="#DCE3EA"))
    ax.add_patch(Rectangle((x+3.1,y),w*val/maxv,0.28,color=color))
    ax.text(x+3.25+w,y+0.14,f"{val}{unit}",fontsize=13,weight="bold",color=NAVY,va="center")

def mark(ax,x,y,m):
    c=NAVY if m=="○" else (GOLD if m=="△" else RED)
    ax.text(x,y,m,color=c,fontsize=22,weight="bold",va="center",ha="center")

with PdfPages(OUT) as pdf:
    # 1 cover
    fig=plt.figure(figsize=(W,H)); fig.patch.set_facecolor(NAVY)
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,16); ax.set_ylim(0,9); ax.axis("off")
    for (x,y,w,h) in [(9.5,1.2,5.8,6.6),(9.5,2.6,1.6,3.8),(13.7,2.6,1.6,3.8)]:
        ax.add_patch(Rectangle((x,y),w,h,fill=False,ec=STEEL,lw=2,alpha=.65))
    ax.add_patch(Circle((12.4,4.5),1.05,fill=False,ec=STEEL,lw=2,alpha=.65))
    ax.plot([12.4,12.4],[1.2,7.8],color=STEEL,lw=2,alpha=.65)
    ax.add_patch(Circle((13.9,4.5),0.16,color=GOLD))
    ax.text(0.8,7.7,"WE LEAGUE 2029-30",color=GOLD,fontsize=14,weight="bold")
    ax.text(0.8,6.55,"ノジマステラ 1–0 浦和",color=WHITE,fontsize=38,weight="bold")
    ax.text(0.8,5.75,"試合後分析レポート",color=WHITE,fontsize=24)
    ax.text(0.8,4.75,"2029-10-24｜得点 79:42 Viklund（アシスト Tomoe）",color=STEEL,fontsize=15)
    ax.add_patch(Rectangle((0.8,3.15),6.9,0.06,color=GOLD))
    ax.text(0.8,2.65,"賢い規律で、個人はさらに輝く",color=GOLD,fontsize=20,weight="bold")
    ax.text(0.8,1.85,"ゲームモデル → 戦略 → 戦略がモデルを実現できたかの検証",color=WHITE,fontsize=14)
    ax.text(0.8,0.7,"戦術担当ノエル｜精査ルチル｜台本 postmatch-script-play-model.md",color=STEEL,fontsize=10.5)
    save(pdf,fig)

    # 2 purpose + conclusion
    fig,ax=page(pdf,"目的4つと結論：守る側は実現、最後の分岐が課題","02")
    ax.add_patch(FancyBboxPatch((0.55,5.7),14.9,1.35,boxstyle="round,pad=0.08,rounding_size=0.14",fc=NAVY,ec=NAVY))
    ax.text(0.95,6.78,"中央を空けない守り（N-2）と後方人数（B-1）は実現できた。",color=WHITE,fontsize=19,weight="bold",va="top")
    ax.text(0.95,6.18,"条件の揃わないハイボール回避（H-3／崩し第5段）は実現できていない。次に試すのはこの1点。",color=STEEL,fontsize=14.5,va="top")
    purposes=[("① 現象まとめ","局面単位の集計で\n保持・到達・分岐・被到達を示す"),
              ("② 事前予想との整合","統合2-1／天使2-0／ルチル1-1か敗戦を\nスコアでなく現象で照合"),
              ("③ 検証成果","戦略項目ごとに\n○△×でモデル実現を示す"),
              ("④ 仮説","次に試す変更を1つに絞り\n反証条件を付ける")]
    x=0.55
    for h,b in purposes:
        card(ax,x,5.35,3.62,2.35,h,b,bsize=12.5); x+=3.76
    bullets(ax,0.7,2.55,[("原則は今シーズン変えない前提。問うのは戦略がモデルを実現できたかだけ。",INK,True)],size=15)
    ref(ax,"参照：台本§0（目的4つの検証）・§5（検証成果）。数値は集計済みのもののみ。")
    save(pdf,fig)

    # 3 model
    fig,ax=page(pdf,"ゲームモデル：主目的で局面を分ける","03")
    card(ax,0.55,7.05,4.8,3.3,"失点を防ぐ（第1章）",
         "H-1 ビルドアップ：運んで\n　守備リスクを下げる\nN-2 ブロック：内側を守り\n　外側は条件付きで譲る\nD-1 守備トランジション")
    card(ax,5.6,7.05,4.8,3.3,"ゴールを決める（第1章）",
         "H-2／H-3 崩し：到達を\n　シュートに変える\nN-1 プレス：高い位置で奪う\nA-1 攻撃トランジション")
    card(ax,10.65,7.05,4.8,3.3,"土台の約束",
         "第0章：現行の形は数試合\n　重ねるまで維持\nB-1：喪失後に後方人数が\n　相手前方人数を下回らない\nN-3：対応で中央を空けない")
    bullets(ax,0.7,3.35,[
        ("崩しの優先順位（H-2）：中央・背後 → サイドチェンジ → 集めた側 → ローボール → 条件を満たすハイボール（第5段） → 保持継続（第6段）",INK,True),
        "第5段の条件：エリア内人数で味方が上回る／到達先が中央・ハーフスペース／受け手が相手より前で競れる。",
    ],size=14,gap=0.6)
    ref(ax,"参照：ゲームモデル第0章・第1章（目的の階層、B-1）・第2章H-1〜H-3・第3章N-1〜N-3・第4章A-1・第5章D-1。")
    save(pdf,fig)

    # 4 strategy
    fig,ax=page(pdf,"試合前戦略：B案と5つの狙い","04")
    rows=[("B案：現行戦術を90分貫徹","第0章"),
          ("中央を空けない","N-2"),
          ("左で Ito を前向きにさせない","N-3"),
          ("サイドプレス＋低いライン","N-1"),
          ("右で条件を揃えてミドルボール","H-2／H-3"),
          ("ハイボールの繰り返しを避ける（Hammond／Peña の空中戦）","H-3／崩し第5段")]
    y=6.85
    for s,r in rows:
        ax.add_patch(FancyBboxPatch((0.55,y-0.78),11.2,0.82,boxstyle="round,pad=0.04,rounding_size=0.1",fc=WHITE,ec=STEEL,lw=1))
        ax.text(0.9,y-0.37,s,fontsize=15.5,color=INK,va="center",weight="bold")
        ax.add_patch(FancyBboxPatch((12.0,y-0.78),3.45,0.82,boxstyle="round,pad=0.04,rounding_size=0.1",fc=NAVY,ec=NAVY))
        ax.text(13.72,y-0.37,r,fontsize=14,color=WHITE,va="center",ha="center",weight="bold")
        y-=0.95
    ax.text(0.65,1.05,"戦略はモデル作成前に立てられた。右列は後付けの対応表。",fontsize=13,color="#5A6B78")
    ref(ax,"参照：台本§2。事前予想は統合2-1／天使2-0（xG 1.6-0.7）／ルチル1-1か敗戦。照合は現象で行う。")
    save(pdf,fig)

    # 5 phenomenon A
    fig,ax=page(pdf,"現象① 運べた。ただし到達の分岐は薄い（H-1／H-3）","05")
    bullets(ax,0.65,7.0,[
        ("保持114局面 → ファイナルサード到達84局面（73.7%）。保持率55.1%、FTパス187対83。",INK,True),
        "中央喪失22回。中央喪失後15秒の被シュート1本・被xG 0.007。",
        "Sasai のFT受領21回：右ハーフスペース14／中央4／右ワイド3。",
    ],size=15,gap=0.58)
    ax.text(0.65,4.55,"ファイナルサード外側到達82局面の分岐",fontsize=16,weight="bold",color=NAVY)
    bar(ax,0.65,3.85,4.6,"上げずに喪失",55,82,STEEL,"局面")
    bar(ax,0.65,3.25,4.6,"クロスを上げた",24,82,GOLD,"局面")
    bar(ax,0.65,2.65,4.6,"シュート（分岐）",2,82,NAVY,"局面")
    card(ax,10.2,4.85,5.25,2.9,"ハイボールの条件（第5段）",
         "OPハイボール19本・完了2本\nエリア内人数で上回った場面 0本\n（GK含む差 -4〜-1）\n得点クロス時点も 4対7",RED)
    ref(ax,"参照：H-1（第2章）運んで守備リスクを下げる／H-3（第2章）到達をシュートに変える条件／崩し第5段の人数条件。台本§3-2。")
    save(pdf,fig)

    # 6 phenomenon B
    fig,ax=page(pdf,"現象② 中央は空けなかった。供給は残った（N-2／N-3）","06")
    ax.text(0.65,7.0,"浦和の自陣サード初到達56局面のレーン",fontsize=16,weight="bold",color=NAVY)
    bar(ax,0.65,6.3,4.6,"ワイド",38,56,STEEL,"局面")
    bar(ax,0.65,5.7,4.6,"ハーフスペース",12,56,GOLD,"局面")
    bar(ax,0.65,5.1,4.6,"中央",6,56,NAVY,"局面")
    bullets(ax,0.65,4.35,[
        ("オープンプレーの中央被シュート0本。中央1本・被xG 0.094はコーナー由来のみ。",INK,True),
        "被シュート3本はすべて85分以降。被xG 0.158。",
    ],size=14.5,gap=0.58)
    card(ax,9.6,7.05,5.85,2.9,"Ito 受領63回（N-3）",
         "ワイド50／ハーフスペース7／中央6\n自陣サード内19回中、中央・HSは2回\n左ワイド被クロス OP5本・完了0本")
    card(ax,9.6,3.9,5.85,2.15,"2DM前向き受領の近似",
         "Takarada 23/41回\nTakatsuka 6/24回\n（前進量による近似）")
    ref(ax,"参照：N-2義務一覧（第3章）裁定順1位＝中央・HSの保護、3位＝供給を遅らせる／N-3（第3章）。台本§3-3。")
    save(pdf,fig)

    # 7 phenomenon C
    fig,ax=page(pdf,"現象③ 奪った後は到達まで。喪失後は守れた（N-1／A-1／B-1）","07")
    card(ax,0.55,7.05,4.8,3.2,"浦和の後方開始81局面",
         "短い配球 50\n長い配球 18\n配球イベントなし 13")
    card(ax,5.6,7.05,4.8,3.2,"奪回113回（A-1）",
         "奪回後15秒でFT到達 52件\n奪回後15秒シュート 1本\nxG 0.020")
    card(ax,10.65,7.05,4.8,3.2,"喪失111回（B-1／D-1）",
         "後方人数が下回ったのは\nGK含む1回／場外除く88回で0回\n喪失後15秒の被シュート1本")
    bullets(ax,0.7,3.45,[
        ("前半は両チームともシュート0本。後半はノジマ5本・xG 0.556／浦和3本・xG 0.158。",INK,True),
        "45分に戦術変更。既定化しないことが決定済み。",
    ],size=15,gap=0.58)
    ref(ax,"参照：N-1（第3章）主目的はゴールを決める／A-1（第4章）／D-1（第5章）／B-1・B-2（第1章）。台本§3-1・§3-4。")
    save(pdf,fig)

    # 8 prediction
    fig,ax=page(pdf,"事前予想との整合：分かれたのは最後の分岐の見積もり","08")
    card(ax,0.55,7.05,4.8,3.9,"統合 2-1",
         "保持55.1%、FTパス187対83、\nxG 0.556対0.158と優勢の方向は一致。\n被シュート3本は85分以降に集中。\n「優勢だが終盤に危うさ」は現象と合う。")
    card(ax,5.6,7.05,4.8,3.9,"天使 2-0・xG 1.6-0.7",
         "無失点は一致。\nただし xG 0.556、前半シュート0本、\n外側到達82局面で上げずに喪失55局面。\n圧倒の形にはならなかった。")
    card(ax,10.65,7.05,4.8,3.9,"ルチル 1-1か敗戦",
         "ハイボール19本で人数優位0本、\n終盤の被シュート3本と懸念は当たった。\nただし失点はなく、得点はその\nハイボール（4対7）から生まれた。",RED)
    bullets(ax,0.7,2.7,[("土台（運べて、中央は空けない）は3者共有。差は到達をシュートに変える分岐（H-3）の見積もり。",INK,True)],size=15)
    ref(ax,"参照：台本§4。スコアでは照合せず、現象で照合した。")
    save(pdf,fig)

    # 9 verification 1
    fig,ax=page(pdf,"検証成果① 守る側の戦略はモデルを実現できた","09")
    rows=[("○","中央を空けない（N-2）","初到達はワイド38／HS12／中央6。OP中央被シュート0本、中央1本はコーナー由来"),
          ("○","ビルドアップで運ぶ（H-1）","到達84/114局面（73.7%）。中央喪失後15秒の被シュート1本・被xG 0.007"),
          ("○","喪失後の後方人数（B-1／D-1）","後方人数が下回ったのはGK含む1回、場外除く88回で0回。喪失後15秒被シュート1本"),
          ("△","左で Ito を前向きにさせない（N-3）","受領ワイド50/63回、自陣サード内HS・中央2/19回。ただし左ワイド被クロスOP5本・完了0本")]
    y=6.75
    for m,h,b in rows:
        mark(ax,1.0,y-0.45,m)
        ax.text(1.6,y,h,fontsize=16.5,weight="bold",color=NAVY,va="top")
        ax.text(1.6,y-0.52,b,fontsize=13.5,color=INK,va="top")
        y-=1.42
    ref(ax,"参照：N-2・H-1・B-1／D-1・N-3（第1〜3・5章）。台本§5。")
    save(pdf,fig)

    # 10 verification 2
    fig,ax=page(pdf,"検証成果② 攻める側の最後の分岐は未達・部分的","10")
    rows=[("×","ハイボールを避ける（H-3／崩し第5段）","OPハイボール19本・完了2本、人数優位0本（差-4〜-1）。得点も4対7"),
          ("△","右で条件を揃える（H-2／H-3）","Sasai 右HS受領14/21回。外側到達82局面でクロス24・シュート分岐2・喪失55"),
          ("△","サイドプレス＋低いライン（N-1／B-2）","奪回後15秒FT到達52件、シュート1本・xG 0.020。到達で止まっている"),
          ("△","奪回後の速さ（A-1）","奪回113回、15秒FT到達52件、シュート1本"),
          ("×","現行戦術90分貫徹（第0章）","45分に変更したため実行されなかった。変更は既定化しない決定済み")]
    y=6.9
    for m,h,b in rows:
        mark(ax,1.0,y-0.4,m)
        ax.text(1.6,y,h,fontsize=16,weight="bold",color=NAVY,va="top")
        ax.text(1.6,y-0.5,b,fontsize=13,color=INK,va="top")
        y-=1.18
    ref(ax,"参照：H-3・崩し第5段（第2章）／N-1（第3章）主目的はゴールを決める／A-1（第4章）／第0章。台本§5。")
    save(pdf,fig)

    # 11 hypothesis
    fig,ax=page(pdf,"仮説：次に試すのは1つだけ（H-3／崩し第5・6段）","11")
    ax.add_patch(FancyBboxPatch((0.55,5.75),14.9,1.3,boxstyle="round,pad=0.08,rounding_size=0.14",fc=NAVY,ec=NAVY))
    ax.text(0.95,6.8,"エリア内人数で上回らない場面では上げず、保持継続（第6段）へ寄せる。",color=WHITE,fontsize=18,weight="bold",va="top")
    ax.text(0.95,6.22,"設定は1項目だけ変える。",color=STEEL,fontsize=14.5,va="top")
    card(ax,0.55,5.35,4.8,2.9,"根拠","ハイボール19本は人数優位0本、\n完了2本。外側到達82局面の\n最大分岐は上げずに喪失55局面。")
    card(ax,5.6,5.35,4.8,2.9,"代償の自覚","得点場面（4対7）も上がらなくなる。\nそれでも分岐全体の期待値を\n上げるために試す。",RED)
    card(ax,10.65,5.35,4.8,2.9,"反証条件","到達あたりシュート・xGと絶対数が\n増えず、保持継続中の喪失や\n喪失後15秒被xGが増えたら失敗。")
    bullets(ax,0.7,2.05,[("測り方：外側到達の分岐、ハイボール本数と人数差、喪失後15秒の被シュート・被xG。今回と同じ集計定義で。",INK,True)],size=14)
    ref(ax,"参照：H-3（第2章）、崩し優先順位第5段・第6段（第2章H-2）。台本§6。")
    save(pdf,fig)

    # 12 motivation
    fig=plt.figure(figsize=(W,H)); fig.patch.set_facecolor(NAVY)
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,16); ax.set_ylim(0,9); ax.axis("off")
    ax.add_patch(Circle((13.2,4.5),2.5,fill=False,ec=STEEL,lw=2,alpha=.6))
    ax.plot([13.2,13.2],[0.8,8.2],color=STEEL,lw=2,alpha=.6)
    ax.text(0.8,7.6,"意気込み",color=GOLD,fontsize=16,weight="bold")
    ax.text(0.8,6.35,"規律の中で、\n個人が輝く。",color=WHITE,fontsize=42,weight="bold",linespacing=1.25)
    ax.text(0.8,3.9,"中央を空けず、運び切る土台は確かめられた。\n次は到達をシュートに変える最後の分岐を、1つだけ変えて確かめる。",color=STEEL,fontsize=16,linespacing=1.6)
    ax.text(0.8,2.35,"賢い規律で、個人はさらに輝く。次も90分、戦い切る。",color=WHITE,fontsize=18,weight="bold")
    ax.text(0.8,0.8,"参照：台本§7",color=STEEL,fontsize=11)
    save(pdf,fig)

print(OUT)
