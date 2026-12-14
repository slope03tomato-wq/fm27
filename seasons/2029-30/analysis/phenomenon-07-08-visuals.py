#!/usr/bin/env python3
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
plt.rcParams['font.family']='Noto Sans CJK JP'
NAVY='#0B2535'; STEEL='#8597B2'; GOLD='#C49363'; RED='#B3261E'; BG='#F4F1EC'; GRID='#D8DEE6'
HERE=Path(__file__).parent
D=json.loads((HERE/'phenomenon-07-08-recheck.json').read_text())
def save(fig,dir_,name):
    p=HERE/dir_; p.mkdir(exist_ok=True); fig.savefig(p/name,dpi=170,bbox_inches='tight',facecolor=BG); plt.close(fig); print(p/name)
def base(title,foot,figsize=(10,5.6)):
    fig,ax=plt.subplots(figsize=figsize); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    ax.set_title(title,color=NAVY,fontsize=15,weight='bold',loc='left',pad=14)
    fig.text(.01,.005,foot,fontsize=8.5,color='#44586B',wrap=True)
    for s in ax.spines.values(): s.set_color(STEEL)
    ax.tick_params(colors=NAVY,labelsize=10); ax.grid(axis='x',color=GRID,lw=.8); ax.set_axisbelow(True)
    return fig,ax
def hyp_map(dir_,phenom,hyps,foot):
    fig,ax=plt.subplots(figsize=(11,6)); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); ax.axis('off')
    ax.set_xlim(0,10); ax.set_ylim(0,6)
    ax.add_patch(FancyBboxPatch((.2,2.3),3.1,1.5,boxstyle='round,pad=.08',fc=NAVY,ec=NAVY))
    ax.text(1.75,3.05,phenom,color='white',ha='center',va='center',fontsize=12,weight='bold',wrap=True)
    for i,(lab,txt,judge) in enumerate(hyps):
        y=5.45-i*.88
        ax.annotate('',xy=(4.0,y),xytext=(3.35,3.05),arrowprops=dict(arrowstyle='->',color=STEEL,lw=1.4))
        ax.add_patch(FancyBboxPatch((4.0,y-.36),5.8,.72,boxstyle='round,pad=.05',fc='white',ec=STEEL))
        ax.text(4.15,y,f'{lab}  {txt}',color=NAVY,fontsize=10.5,va='center')
        ax.text(9.65,y,judge,color=GOLD,fontsize=10,weight='bold',va='center',ha='right')
    ax.set_title('図0 現象→仮説地図（判定は本文の予測照合による）',color=NAVY,fontsize=15,weight='bold',loc='left')
    fig.text(.01,.005,foot,fontsize=8.5,color='#44586B')
    save(fig,dir_,'fig0-hypothesis-map.png')

i7=D['item07']; i8=D['item08']
# ===== 07 =====
hyp_map('phenomenon-07-visuals','現象\nSasai 838分・\n複数機能の兼任',
 [('A','機能集中で代替不在','部分支持'),('B','集める設計が代替を効かなくする','未分離'),
  ('C','スコア・時間帯・交代文脈の交絡','支持'),('D','疲労で終盤出力低下','不支持/未測定'),
  ('E','能力差による合理的集中','部分支持'),('F','代償（消耗・同時喪失）','未測定')],
 '母数: 9試合。寄与率への分解はできないため割合では示さない。Hazekawaは対照として扱う。')
# fig1 function share
fns=[('corner_crosses','コーナー'),('final_third_receptions','ファイナルサード\n受け手'),('open_crosses','オープンプレー\nクロス'),('shots','シュート'),('receptions','受け手'),('progressive_passes_gain10','前進10m以上\n完了パス')]
fig,ax=base('図1 Sasaiの機能占有率と順位（9試合）','母数: チーム総数（コーナー49本、ファイナルサード受け手1,284回、クロス200本、シュート86本、受け手4,293回、前進パス1,240本）。出場838分を含む占有率であり、90分あたりの優劣ではない。')
y=range(len(fns))
ax.barh(list(y),[i7['functions'][k]['share_pct'] for k,_ in fns],color=[GOLD if k in('corner_crosses','final_third_receptions') else NAVY for k,_ in fns],height=.58)
for i,(k,_) in enumerate(fns):
    v=i7['functions'][k]; ax.text(v['share_pct']+.7,i,f"{v['share_pct']}%（{v['n']}/{v['team_total']}、{v['rank']}位、{v['per90']}/90）",va='center',color=NAVY,fontsize=10)
ax.set_yticks(list(y)); ax.set_yticklabels([l for _,l in fns]); ax.invert_yaxis(); ax.set_xlabel('チーム総数に占める割合（%）'); ax.set_xlim(0,62)
save(fig,'phenomenon-07-visuals','fig1-function-share.png')
# fig2 presence stratification
fig,axes=plt.subplots(1,2,figsize=(11,5.6),sharex=False); fig.patch.set_facecolor(BG)
for ax in axes:
    ax.set_facecolor(BG)
    for s in ax.spines.values(): s.set_color(STEEL)
    ax.tick_params(colors=NAVY,labelsize=10); ax.grid(axis='x',color=GRID)
# Sasai on/off (absence tiny, red warning)
ax=axes[0]; vals=[i7['presence']['shots_per90'],i7['absence']['shots_per90']]; mins=[i7['presence']['minutes'],i7['absence']['minutes']]
ax.barh(['Sasai出場中','Sasai不在'],vals,color=[NAVY,RED],height=.5)
for i,(v,m) in enumerate(zip(vals,mins)): ax.text(v+.2,i,f'{v:.1f}本/90（{m}分）',va='center',color=NAVY)
ax.set_title('Sasai出場有無とチームのシュート',color=NAVY,weight='bold'); ax.set_xlim(0,13); ax.invert_yaxis()
ax=axes[1]; labels=['リード','同点','ビハインド']; on=[i7['hazekawa_by_score'][k]['on']['shots_per90'] for k in labels]; off=[i7['hazekawa_by_score'][k]['off']['shots_per90'] for k in labels]
yy=list(range(3)); ax.barh([v-.18 for v in yy],on,height=.34,color=NAVY,label='Hazekawa出場中'); ax.barh([v+.18 for v in yy],off,height=.34,color=GOLD,label='Hazekawa不在')
for i,k in enumerate(labels):
    ax.text(on[i]+.3,i-.18,f"{on[i]:.1f}（{i7['hazekawa_by_score'][k]['on']['minutes']}分）",va='center',fontsize=9,color=NAVY)
    ax.text(off[i]+.3,i+.18,f"{off[i]:.1f}（{i7['hazekawa_by_score'][k]['off']['minutes']}分）",va='center',fontsize=9,color=NAVY)
ax.set_yticks(yy); ax.set_yticklabels(labels); ax.invert_yaxis(); ax.legend(frameon=False,fontsize=9); ax.set_xlim(0,19)
ax.set_title('対照: Hazekawaはスコアで向きが変わる',color=NAVY,weight='bold')
fig.suptitle('図2 出場有無の層別（交絡の確認）',color=NAVY,fontsize=15,weight='bold',x=.02,ha='left')
fig.text(.01,.005,'母数: 1分単位区間856分（9試合）。Sasai不在29分は全てリード時・60分以降の1試合のみで、赤は判定不能の警告。交代判断・スコア・相手の偏りを含むため因果ではない。',fontsize=8.5,color='#44586B')
save(fig,'phenomenon-07-visuals','fig2-presence-stratification.png')
# fig3 bands
fig,ax=base('図3 時間帯別の受け手と走行距離（Sasai）','分母: 時間帯別出場分（270／289／126／153分、9試合）。スコア・相手の偏りと分離できていない。75分以降もフル出場8試合の値。')
bands=list(i7['bands'].items()); x=range(len(bands))
ax.bar(x,[v['receptions_per90'] for _,v in bands],color=NAVY,width=.55,label='受け手/90')
for i,(_,v) in enumerate(bands): ax.text(i,v['receptions_per90']+1,f"{v['receptions_per90']:.1f}（{v['minutes']:.0f}分）",ha='center',color=NAVY,fontsize=9.5)
ax2=ax.twinx(); ax2.plot(x,[v['dist_km_per90'] for _,v in bands],color=GOLD,marker='o',lw=2.5,label='走行距離km/90')
for i,(_,v) in enumerate(bands): ax2.text(i,v['dist_km_per90']+.25,f"{v['dist_km_per90']:.2f}km",ha='center',color='#7A5A38',fontsize=9.5)
ax.set_xticks(list(x)); ax.set_xticklabels([k for k,_ in bands]); ax.set_ylim(0,68); ax2.set_ylim(8,14.5); ax.grid(axis='y',color=GRID)
h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels(); ax.legend(h1+h2,l1+l2,frameon=False,loc='lower left')
save(fig,'phenomenon-07-visuals','fig3-load-by-band.png')
# fig4 alternatives scatter
fig,ax=base('図4 代替候補の機能の近さ（点の大きさ＝出場分）','母数: 各選手の出場分（9試合）。右上ほどファイナルサード受け手とシュートの束に近い。コーナーは別途分散可能（Kitahara 2.64本/90、Kamogawa 4.44本/90）。')
alt=i7['alternatives']
for n,v in alt.items():
    if v['final_third_receptions_per90'] is None: continue
    c=GOLD if n=='Sasai' else (STEEL if n=='Hazekawa' else NAVY)
    ax.scatter(v['final_third_receptions_per90'],v['shots_per90'],s=max(60,v['minutes']*.55),color=c,alpha=.85,edgecolor='white')
    ax.annotate(f"{n}\n{v['minutes']:.0f}分",(v['final_third_receptions_per90'],v['shots_per90']),fontsize=9,color=NAVY,xytext=(6,6),textcoords='offset points')
ax.set_xlabel('ファイナルサード受け手（回/90）'); ax.set_ylabel('シュート（本/90）'); ax.grid(color=GRID)
save(fig,'phenomenon-07-visuals','fig4-alternatives.png')
# fig5 pitch schematic zones
fig,ax=plt.subplots(figsize=(11,6.2)); fig.patch.set_facecolor(BG); ax.set_facecolor('#E9EFE7'); ax.set_xlim(0,105); ax.set_ylim(0,68); ax.axis('off')
ax.add_patch(Rectangle((0,0),105,68,fill=False,ec=NAVY,lw=2))
for xx in [35,70]: ax.plot([xx,xx],[0,68],color=STEEL,lw=1.2,ls='--')
for yy in [34-20.16,34-9.16,34+9.16,34+20.16]: ax.plot([0,105],[yy,yy],color=STEEL,lw=.9,ls=':')
ax.add_patch(Rectangle((88.5,13.84),16.5,40.32,fill=False,ec=NAVY,lw=1.4)); ax.add_patch(Rectangle((0,13.84),16.5,40.32,fill=False,ec=NAVY,lw=1.4))
ax.add_patch(Circle((52.5,34),9.15,fill=False,ec=NAVY,lw=1)); ax.plot([52.5,52.5],[0,68],color=NAVY,lw=1)
zones=i7['reception_zones']
# 右ハーフスペース = 下側に描く（攻撃方向→、右は下）。模式図
cells=[('ミドルサード右ハーフスペース',52.5,18.5),('ファイナルサード右ハーフスペース',87.5,18.5),
       ('ミドルサード中央',52.5,34),('ファイナルサード中央',87.5,34),('ファイナルサード右ワイド',87.5,6.5),('ミドルサード右ワイド',52.5,6.5)]
for name,cx,cy in cells:
    n=zones.get(name,0); ax.add_patch(Circle((cx,cy),3.2+n/28,color=GOLD,alpha=.75,ec=NAVY))
    ax.text(cx,cy,f'{n}',ha='center',va='center',fontsize=11,weight='bold',color=NAVY)
ax.annotate('',xy=(100,64),xytext=(70,64),arrowprops=dict(arrowstyle='->',color=NAVY,lw=2)); ax.text(85,65.5,'攻撃方向',ha='center',color=NAVY)
ax.text(52.5,64,'ミドルサード',ha='center',color=NAVY); ax.text(87.5,60,'ファイナルサード',ha='center',color=NAVY)
ax.text(52.5,1.2,'右ワイド／右ハーフスペース（下側）',ha='center',color=NAVY,fontsize=10)
ax.set_title('図5 Sasaiの受け手ゾーン（模式図・実配置ではない）',color=NAVY,fontsize=15,weight='bold',loc='left')
fig.text(.01,.005,f"母数: Sasai受け手{i7['reception_zone_total']}回（9試合、838分）。円はゾーン内回数を置いた模式図で、選手位置の実測ではない。右ハーフスペース（ミドル＋ファイナル）{i7['right_halfspace_n']}回＝{i7['right_halfspace_pct']}%。",fontsize=8.5,color='#44586B')
save(fig,'phenomenon-07-visuals','fig5-pitch-reception-zones.png')
# fig6 sensitivity
fig,ax=base('図6 ベレーザ除外感度（Sasai 90分あたり）','母数: 全9試合838分／ベレーザ除外7試合645分。向きが変わらないことの確認であり、除外が正しいという意味ではない。')
items=[('受け手',i7['functions']['receptions']['per90'],i7['functions_no_beleza_per90']['receptions']),
       ('ファイナルサード受け手',i7['functions']['final_third_receptions']['per90'],i7['functions_no_beleza_per90']['final_third_receptions']),
       ('コーナー',i7['functions']['corner_crosses']['per90'],i7['functions_no_beleza_per90']['corner_crosses']),
       ('シュート',i7['functions']['shots']['per90'],i7['functions_no_beleza_per90']['shots'])]
yy=list(range(len(items)))
ax.barh([v-.18 for v in yy],[x[1] for x in items],height=.34,color=NAVY,label='全9試合（838分）')
ax.barh([v+.18 for v in yy],[x[2] for x in items],height=.34,color=GOLD,label='ベレーザ除外7試合（645分）')
for i,x in enumerate(items):
    ax.text(x[1]+.6,i-.18,f'{x[1]:.2f}',va='center',color=NAVY); ax.text(x[2]+.6,i+.18,f'{x[2]:.2f}',va='center',color=NAVY)
ax.set_yticks(yy); ax.set_yticklabels([x[0] for x in items]); ax.invert_yaxis(); ax.legend(frameon=False); ax.set_xlabel('回・本/90')
save(fig,'phenomenon-07-visuals','fig6-sensitivity.png')

# ===== 08 =====
hyp_map('phenomenon-08-visuals','現象\n相手GKロング131本\n割合は自GKと同水準',
 [('A','配球ロング化・ワイド化が成果','部分支持'),('B','到達抑制が成果','支持'),
  ('C','相手の第一選択を許しているだけ','部分支持'),('D','回収位置・ワイド着地が律速','支持'),
  ('E','相手・スコア差','部分支持'),('F','代償＝ワイド被クロス・消耗','部分/未測定')],
 '母数: 9試合。相手GK配球320本、自GK配球193本。寄与率への分解はできない。')
# fig1 GK funnel counts vs pct
fig,axes=plt.subplots(1,2,figsize=(11,5.6)); fig.patch.set_facecolor(BG)
for ax in axes:
    ax.set_facecolor(BG)
    for s in ax.spines.values(): s.set_color(STEEL)
    ax.tick_params(colors=NAVY); ax.grid(axis='x',color=GRID)
ax=axes[0]
for i,team in enumerate(['相手','ノジマ']):
    v=i8['all9'][team]; left=0
    for lab,key,c in [('ショート','short_n',STEEL),('ミドル','middle_n',NAVY),('ロング','long_n',GOLD)]:
        ax.barh(i,v[key],left=left,color=c,height=.5); ax.text(left+v[key]/2,i,f"{lab}\n{v[key]}",ha='center',va='center',color='white',fontsize=9); left+=v[key]
ax.set_yticks([0,1]); ax.set_yticklabels(['相手GK\n320本','自GK\n193本']); ax.invert_yaxis(); ax.set_title('本数（距離区分）',color=NAVY,weight='bold'); ax.set_xlabel('本')
ax=axes[1]
vals=[i8['all9']['相手']['long_pct'],i8['all9']['ノジマ']['long_pct'],
      i8['all9']['相手']['excl_type24']['long_pct'],i8['all9']['ノジマ']['excl_type24']['long_pct']]
labs=['相手GK\n131/320','自GK\n81/193','相手GK 種別24除外\n88/277','自GK 種別24除外\n74/186']
ax.barh(range(4),vals,color=[GOLD,NAVY,STEEL,STEEL],height=.55)
for i,v in enumerate(vals): ax.text(v+.8,i,f'{v}%',va='center',color=NAVY)
ax.set_yticks(range(4)); ax.set_yticklabels(labs,fontsize=9); ax.invert_yaxis(); ax.set_xlim(0,55); ax.set_title('ロング割合（30m超）',color=NAVY,weight='bold'); ax.set_xlabel('%')
fig.suptitle('図1 相手GK配球は本数が多く、ロング割合は高くない',color=NAVY,fontsize=15,weight='bold',x=.02,ha='left')
fig.text(.01,.005,'母数: GK配球（9試合、相手320本・自193本）。種別24はクリア等とみられる配球（相手43本・自7本、全てロング区分）。距離はショート15m未満／ミドル15〜30m／ロング30m超。',fontsize=8.5,color='#44586B')
save(fig,'phenomenon-08-visuals','fig1-gk-distribution.png')
# fig2 press distance
fig,ax=base('図2 GKへの最寄り距離とロング割合（相手GK配球）','母数: 相手GK配球320本（9試合）。5m未満は3本のみ。寄せ距離単独では、短い配球先を消せているかは分からない。')
bins=list(i8['all9']['相手']['by_press_distance'].items())
ax.bar([k for k,_ in bins],[v['long_pct'] for _,v in bins],color=[RED if v['n']<10 else NAVY for _,v in bins],width=.55)
for i,(k,v) in enumerate(bins): ax.text(i,v['long_pct']+1.5,f"{v['long_pct']}%\n{v['long_n']}/{v['n']}本",ha='center',color=NAVY,fontsize=10)
ax.set_ylabel('ロング割合（%）'); ax.set_ylim(0,68); ax.grid(axis='y',color=GRID); ax.set_xlabel('配球時点でGKへの最寄りノジマ選手までの距離（中央値13.2m）')
save(fig,'phenomenon-08-visuals','fig2-press-distance.png')
# fig3 back sequence
fig,ax=base('図3 後方開始局面のファイナルサード到達率','母数: 後方開始局面（相手556局面・自462局面、9試合）。最初の配球距離は途中で決まる量のため、因果ではなく経路の記述。')
cats=['全体','ショート','ミドル','ロング','配球なし']
opp=[i8['all9']['back']['相手']['reached_final_pct']]+[i8['all9']['back']['相手']['by_first_dist'][c]['reached_final_pct'] for c in cats[1:]]
own=[i8['all9']['back']['ノジマ']['reached_final_pct']]+[i8['all9']['back']['ノジマ']['by_first_dist'][c]['reached_final_pct'] for c in cats[1:]]
x=list(range(len(cats))); w=.36
ax.bar([v-w/2 for v in x],opp,width=w,color=GOLD,label='相手の後方開始局面')
ax.bar([v+w/2 for v in x],own,width=w,color=NAVY,label='自軍の後方開始局面')
for i,v in enumerate(opp): ax.text(i-w/2,v+1.5,f'{v}%',ha='center',fontsize=9.5,color=NAVY)
for i,v in enumerate(own): ax.text(i+w/2,v+1.5,f'{v}%',ha='center',fontsize=9.5,color=NAVY)
ax.set_xticks(x); ax.set_xticklabels(['全体\n相手556/自462']+[f"{c}\n相手{i8['all9']['back']['相手']['by_first_dist'][c]['n']}/自{i8['all9']['back']['ノジマ']['by_first_dist'][c]['n']}" for c in cats[1:]])
ax.set_ylabel('ファイナルサード到達率（%）'); ax.set_ylim(0,88); ax.grid(axis='y',color=GRID); ax.legend(frameon=False)
save(fig,'phenomenon-08-visuals','fig3-back-sequence.png')
# fig4 landing recovery
fig,ax=base('図4 相手GKロングの着地レーンと回収','母数: 相手GKロング131本（9試合）。回収は完了なら受け手チーム、未完了なら2秒後の保持チーム。不明19本を含む。15秒窓xGは重複計上があり得る。')
lanes=list(i8['all9']['相手']['long_landing_lane'].items())
yy=list(range(len(lanes)))
ax.barh(yy,[v['recovery_nojima_pct'] for _,v in lanes],color=[NAVY,STEEL,GOLD],height=.55)
for i,(k,v) in enumerate(lanes):
    ax.text(v['recovery_nojima_pct']+.8,i,f"{v['recovery_nojima_pct']}%（{v['recovery_nojima']}/{v['n']}本、15秒自xG{v['nojima_xg15']:.3f}）",va='center',color=NAVY)
ax.set_yticks(yy); ax.set_yticklabels([k for k,_ in lanes]); ax.invert_yaxis(); ax.set_xlim(0,58); ax.set_xlabel('ノジマ回収率（%）')
save(fig,'phenomenon-08-visuals','fig4-long-landing-recovery.png')
# fig5 pitch schematic press
fig,ax=plt.subplots(figsize=(11,6.2)); fig.patch.set_facecolor(BG); ax.set_facecolor('#E9EFE7'); ax.set_xlim(0,105); ax.set_ylim(0,68); ax.axis('off')
ax.add_patch(Rectangle((0,0),105,68,fill=False,ec=NAVY,lw=2))
for xx in [35,70]: ax.plot([xx,xx],[0,68],color=STEEL,lw=1.2,ls='--')
for yy in [34-20.16,34-9.16,34+9.16,34+20.16]: ax.plot([0,105],[yy,yy],color=STEEL,lw=.9,ls=':')
ax.add_patch(Rectangle((88.5,13.84),16.5,40.32,fill=False,ec=NAVY,lw=1.4)); ax.add_patch(Rectangle((0,13.84),16.5,40.32,fill=False,ec=NAVY,lw=1.4))
ax.text(87.5,64,'相手陣側（ファイナルサード）',ha='center',color=NAVY); ax.text(17.5,64,'自陣サード',ha='center',color=NAVY)
# opponent GK right, long arrows to landing lanes (schematic counts)
ax.add_patch(Circle((98,34),2.6,color=NAVY)); ax.text(98,34,'GK',color='white',ha='center',va='center',fontsize=9,weight='bold')
for (tx,ty,lab) in [(62,34,'中央着地53本\n回収34.0%'),(58,18.5,'ハーフスペース30本\n回収13.3%'),(58,6,'ワイド48本\n回収8.3%'),(58,62,'ワイド（反対側も含む）')]:
    ax.annotate('',xy=(tx,ty),xytext=(95,34),arrowprops=dict(arrowstyle='->',color=GOLD,lw=2.2,connectionstyle='arc3,rad=.12'))
    ax.text(tx,ty-3.2,lab,ha='center',color=NAVY,fontsize=9.5)
ax.add_patch(Circle((82,34),2.2,color=STEEL)); ax.text(82,38.5,'最寄り味方\n中央値13.2m',ha='center',color=NAVY,fontsize=9.5)
ax.set_title('図5 相手GKロングの着地と回収（模式図・実配置ではない）',color=NAVY,fontsize=15,weight='bold',loc='left')
fig.text(.01,.005,'母数: 相手GKロング131本（9試合）。矢印と選手位置は模式図で、着地回数・回収率だけが集計値。ワイドは左右合算48本。',fontsize=8.5,color='#44586B')
save(fig,'phenomenon-08-visuals','fig5-pitch-press-schematic.png')
# fig6 escapes + sensitivity
fig,axes=plt.subplots(1,2,figsize=(11,5.6)); fig.patch.set_facecolor(BG)
for ax in axes:
    ax.set_facecolor(BG)
    for s in ax.spines.values(): s.set_color(STEEL)
    ax.tick_params(colors=NAVY); ax.grid(axis='x',color=GRID)
ax=axes[0]; esc=i8['escapes']; keys=['中央','ハーフスペース','ワイド','ワイド・自陣サード','ワイド・lx+側','ワイド・lx-側']
ax.barh(range(len(keys)),[esc[k]['xg_per100'] for k in keys],color=[NAVY,STEEL,GOLD,RED,GOLD,STEEL],height=.55)
for i,k in enumerate(keys): ax.text(esc[k]['xg_per100']+.03,i,f"{esc[k]['xg_per100']:.2f}（{esc[k]['n']}回、被クロス{esc[k]['cross_any_pct']}%）",va='center',fontsize=9,color=NAVY)
ax.set_yticks(range(len(keys))); ax.set_yticklabels(keys,fontsize=9.5); ax.invert_yaxis(); ax.set_xlim(0,1.55)
ax.set_title('相手受領後15秒の被xG/100回',color=NAVY,weight='bold')
ax=axes[1]
rows=[('相手GKロング割合 全9試合',i8['all9']['相手']['long_pct']),('相手GKロング割合 ベレーザ除外',i8['excl_beleza']['相手']['long_pct']),
      ('相手後方開始→到達 全9試合',i8['all9']['back']['相手']['reached_final_pct']),('相手後方開始→到達 ベレーザ除外',i8['excl_beleza']['back']['相手']['reached_final_pct']),
      ('自軍後方開始→到達 全9試合',i8['all9']['back']['ノジマ']['reached_final_pct']),('自軍後方開始→到達 ベレーザ除外',i8['excl_beleza']['back']['ノジマ']['reached_final_pct'])]
ax.barh(range(len(rows)),[r[1] for r in rows],color=[GOLD,STEEL,GOLD,STEEL,NAVY,STEEL],height=.55)
for i,r in enumerate(rows): ax.text(r[1]+1,i,f'{r[1]}%',va='center',color=NAVY)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows],fontsize=9); ax.invert_yaxis(); ax.set_xlim(0,72)
ax.set_title('ベレーザ除外感度',color=NAVY,weight='bold')
fig.suptitle('図6 ワイドへ逃がす代償とベレーザ除外感度',color=NAVY,fontsize=15,weight='bold',x=.02,ha='left')
fig.text(.01,.005,'左の母数: 相手のミドル／自陣サード受領3,437回（9試合）。15秒窓は重複計上があり得る集中場所の指標。右は全9試合とベレーザ除外7試合。赤は自陣サード・ワイドの警告。',fontsize=8.5,color='#44586B')
save(fig,'phenomenon-08-visuals','fig6-wide-escape-sensitivity.png')
print('done')
