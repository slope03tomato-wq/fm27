"""Q-035 fig: key paired rates only, values transcribed from cited docs (post-rutil check). No new aggregation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"]="Noto Serif CJK JP"
# label, nojima%, other%, denom note, group
rows=[
 ("自陣起点・完了パス10秒内喪失",19.6,30.0,"229/1,171 対 509/1,699・7/9試合","擁護できる"),
 ("Tomoe右ワイド戻し試行（鏡像）",39.2,36.2,"124/316回 対 相手852回","擁護できる"),
 ("GK配球30m以上",57.0,36.9,"73/128 対 59/160本","擁護できない"),
 ("つなぎ先なし層でも30m以上",61.8,32.6,"63/102 対 46/141本","擁護できない"),
 ("GK配球フリー受領",55.5,71.2,"71/128 対 114/160本","擁護できない"),
 ("ファイナル同帯10秒内喪失",55.2,49.3,"275/498 対 172/349本・門未満","分からない"),
 ("コーナーこぼれ回収→シュート",20.0,18.4,"3/15本 対 基準線使用層55局面・区間±25級","分からない"),
]
fig,ax=plt.subplots(figsize=(10,4.8))
y=list(range(len(rows)))[::-1]
for yi,(lab,a,b,note,g) in zip(y,rows):
    ax.plot([a,b],[yi,yi],color="#999999",lw=2,zorder=1)
    ax.scatter([a],[yi],s=90,color="#0b3d66",zorder=3,label="ノジマ" if yi==y[0] else None)
    ax.scatter([b],[yi],s=90,color="#c8a028",edgecolor="#666666",zorder=3,label="相手／基準線" if yi==y[0] else None)
    ax.text(a,yi+0.22,f"{a:.1f}%",ha="center",fontsize=9,color="#0b3d66",weight="bold")
    ax.text(b,yi-0.32,f"{b:.1f}%",ha="center",fontsize=9,color="#7a5c00")
    ax.text(102,yi,f"[{g}] {note}",va="center",fontsize=8.5,color="#333333")
ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows],fontsize=10)
ax.set_xlim(0,100); ax.set_xlabel("%（分母は行ごとに違う。行同士の大小は比べない）")
ax.set_title("現行戦術の擁護材料：強い非対称は後方、擁護できない差はGK配球に集中",fontsize=12,weight="bold",loc="left")
ax.grid(axis="x",alpha=.25); ax.legend(frameon=False,loc="lower right")
for s in ["top","right"]: ax.spines[s].set_visible(False)
plt.tight_layout()
plt.savefig(__file__.replace(".py",".png"),dpi=180,bbox_inches="tight")
print("ok",len(rows))
