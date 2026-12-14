#!/usr/bin/env python3
"""Q-087 今夜成果の一枚図(2026-12-11夜)。

新規集計なし。数字は確定済み文書の分母つき値をそのまま転記:
 night-cross-check-2 (Q-078) / loss-endings (Q-058) / clearance-recovery (Q-064)
 cb-recovery-possessions (Q-068) / clearance-origin (Q-076)
 cross-destination-census (Q-084) / window-boundary-sensitivity (Q-060)
 tactic-bytes (Q-059) / oi-frame-reassignment (Q-063)
決定C維持: 記録のみ、戦術変更の提案・試行は含めない。
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, TEAL, ORANGE, GRAY, LIGHT = "#1b3a5c", "#2a7f7f", "#d97742", "#6b7280", "#e8eef4"
fig = plt.figure(figsize=(16, 9), dpi=150)
fig.patch.set_facecolor("white")

fig.text(.035, .955, "2026-12-11 夜ルーティン 一枚図", fontsize=23, weight="bold", color=NAVY)
fig.text(.035, .918, "芯: 手前で量と陣地を稼ぐ形は本物。ただし稼ぎの大半は通常の作り直しに溶け、変換は薄いが相手より薄くない。",
         fontsize=13.5, color="#111827")
fig.text(.035, .892, "9試合・オープンプレー中心／分母つき／決定C維持(記録と検証のみ、戦術変更の試行なし)／判定は新規試合待ち",
         fontsize=10.5, color=GRAY)

def panel(x,y,w,h,title):
    fig.patches.append(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.006,rounding_size=0.012",
        transform=fig.transFigure, fc="#fbfcfd", ec="#cbd5e1", lw=1.2, zorder=0))
    fig.text(x+.012,y+h-.035,title,fontsize=14,weight="bold",color=NAVY)

# 1 funnel
panel(.03,.47,.47,.39,"1  後方の量 → 回収 → 変換")
ax=fig.add_axes([.175,.55,.175,.24]); ax.set_zorder(10); ax.patch.set_alpha(0)
labels=["相手クリア等\n(自陣サード発)","ノジマ回収","ファイナル\n到達","エリア内","シュートあり"]
vals=[176,101,62,20,8]; cols=[GRAY,TEAL,TEAL,NAVY,ORANGE]
ax.barh(labels[::-1],vals[::-1],color=cols[::-1],height=.62)
for i,v in enumerate(vals[::-1]): ax.text(v+4,i,str(v),va="center",fontsize=11,weight="bold")
ax.set_xlim(0,205); ax.tick_params(labelsize=9.5,length=0); ax.set_xticks([])
for s in ax.spines.values(): s.set_visible(False)
fig.text(.365,.755,"後方10秒喪失\nノジマ 229/1,171本 19.6%\n相手   509/1,699本 30.0%\n差 +7.4〜+10.4pt(ベレーザ除外〜全試合)\n約7割は未完了+クリア",fontsize=10.5,va="top",linespacing=1.5)
fig.text(.365,.635,"回収率は両軍同率 16.5%対16.5%\n差は奪取でなく量(176対91本)\n鏡像51本: エリア内5・シュート1",fontsize=10.5,va="top",linespacing=1.5,color="#374151")
fig.text(.045,.505,"ミドル落下78本 → シュート0本 ／ 浅い16本 → 6本(小母数・主成分はクロス処理)",
         fontsize=10.5,weight="bold",color=ORANGE)
fig.text(.045,.478,"止まるのは届いた先の最後の1球(未完了パス56・未完了クロス23/101本)",fontsize=10,color=GRAY)

# 2 cross
panel(.52,.47,.45,.39,"2  クロスの分母(オープンプレー274本、幅=割合)")
ax=fig.add_axes([.60,.575,.335,.155]); ax.set_zorder(10); ax.patch.set_alpha(0)
cats=["完了","種別24処理","他処理・相手保持","GK","外・他"]
noj=[31,39,59,24,21]; opp=[12,22,37,18,11]
cols2=[ORANGE,TEAL,NAVY,"#94a3b8","#d1d5db"]
for row,(data,total) in enumerate([(opp,100),(noj,174)]):
    left=0
    for v,c in zip(data,cols2):
        w=v/total*100; ax.barh(row,w,left=left,color=c,height=.52,edgecolor="white")
        if w>9: ax.text(left+w/2,row,str(v),ha="center",va="center",fontsize=10,color="white",weight="bold")
        left+=w
ax.set_yticks([0,1],["相手\n100本","ノジマ\n174本"]); ax.set_xlim(0,100); ax.set_xticks([])
ax.tick_params(labelsize=10,length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.legend(cats,loc="upper center",bbox_to_anchor=(.5,1.42),ncol=3,frameon=False,fontsize=9.5,handlelength=1)
fig.text(.535,.545,"処理の率は同率 39/174本22.4% 対 22/100本22.0% ─ 量差は総量の裏返し",fontsize=11)
fig.text(.535,.508,"10秒内シュートあり ノジマ30/174本中25本が完了クロスから",fontsize=11,weight="bold",color=ORANGE)
fig.text(.535,.478,"こぼれは全体の約2割のさらに一部。本体は「完了するかどうか」(深さ・人数で揃えても差は残るが質と未分離)",fontsize=10,color=GRAY)

# 3 late
panel(.03,.07,.47,.36,"3  終盤は「ほぼ0の近辺」")
ax=fig.add_axes([.17,.185,.29,.15]); ax.set_zorder(10); ax.patch.set_alpha(0)
# diff and boundary-adversarial range (Q-060, +-0.5s)
ys=[1,0]; pts=[12.9,-0.4]; lo=[9.8,-2.9]; hi=[15.6,2.7]
ax.axvline(0,color="#111827",lw=1.2)
ax.errorbar(pts,ys,xerr=[[p-l for p,l in zip(pts,lo)],[h-p for p,h in zip(pts,hi)]],
            fmt="o",color=TEAL,ecolor=TEAL,capsize=5,ms=8,lw=2)
ax.set_yticks(ys,["75分より前\n173/949 対 428/1,374本","75〜84分\n34/121 対 44/159本"])
ax.set_xlabel("後方喪失率の差(ポイント、相手−ノジマ)  横棒=表示遅れ±0.5秒を全部不利に倒した範囲",fontsize=9)
ax.tick_params(labelsize=10); ax.set_xlim(-6,19); ax.grid(axis="x",alpha=.2)
for s in ["top","right","left"]: ax.spines[s].set_visible(False)
fig.text(.045,.115,"符号に意味なし。中身はスコア構成と自軍後方の未完了上昇で、疲労の絵は3方向とも出ず。",fontsize=10.5)
fig.text(.045,.082,"75〜84分 被xG0.971の64.8%は左ワイド入口の2本。同点の終盤だけ母数が無く未測定。",fontsize=10,color=GRAY)

# 4 formation
panel(.52,.07,.45,.36,"4  布陣は推定でなく設定記録")
rows=[
 ("639件","戦術スナップショット全件読解(9試合、保持時/非保持時の11枠・選手・時刻)"),
 ("9/9","自チーム画面どおり。浦和は2DMと確定(平均位置推定の外しを解消)"),
 ("917/917回","中央MF受領を時刻つき設定枠へ。保持/非保持で長野と浦和が入れ替わる"),
 ("律速1点","OIの当て先。指示・OI表とコンディション値は未読 ─ 読むかはユーザー判断"),
]
y=.345
for a,b in rows:
    fig.text(.54,y,a,fontsize=13,weight="bold",color=TEAL,va="top")
    fig.text(.645,y,b,fontsize=10.5,va="top",wrap=True)
    y-=.058
fig.text(.535,.082,"確認候補: ベレーザ戦 HazekawaのDM起用／浦和戦 KitaharaのWBL化が意図した操作か",fontsize=10,color=ORANGE)

fig.text(.035,.025,"出所: Q-058/059/060/063/064/068/076/078/084/092/096/099(各文書が正本)。介入の見返りを測った項目は無く、現行が最適という証明でもない。",
         fontsize=9.5,color=GRAY)
out=__file__.replace(".py",".png")
fig.savefig(out,facecolor="white")
print(out)
