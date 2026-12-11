#!/usr/bin/env python3
"""Q-019 トーク準備の切り出し（新規集計なし）。

既存明細2つから、GK配球/TI-07で次に聞かれそうな問いへの表だけを切る。
- t12-gk-success-failure-reasons-2026-12-11.json（9試合288本、フリー=接触直前で相手4m超）
- t12-long-central-why-2026-12-11.json（同じ288本、配球後15/30秒のシュート列・DF列の空き）
定義・分母は各正本のまま。ここではノジマ128本を試合別／距離帯別に並べ直すだけで、
境界も判定も新しく作らない。シュート列は「窓の中にシュートがあった配球の本数」。
"""
import json, pathlib, statistics as st, collections
HERE = pathlib.Path(__file__).resolve().parent
A = json.loads((HERE/'t12-gk-success-failure-reasons-2026-12-11.json').read_text())['rows']
B = json.loads((HERE/'t12-long-central-why-2026-12-11.json').read_text())['rows']
a = [r for r in A if r['side']=='ノジマ']; b=[r for r in B if r['side']=='ノジマ']
assert len(a)==len(b)==128, (len(a),len(b))
per_match=[]
for date in sorted({r['date'] for r in a}):
    rs=[r for r in a if r['date']==date]
    per_match.append(dict(date=date, opponent=rs[0]['opponent'], n=len(rs),
        bands=dict(collections.Counter(r['band'] for r in rs)),
        long_central_50=sum(r['dist']>=50 and r['central'] for r in rs),
        free_received=sum(r['reason'].startswith('フリー') for r in rs),
        completed=sum(bool(r['receiver_recorded']) for r in rs)))
GROUPS=[('30m未満',lambda r:r['dist']<30),('30〜40m',lambda r:30<=r['dist']<40),
 ('40〜50m',lambda r:40<=r['dist']<50),('50m以上・中央以外',lambda r:r['dist']>=50 and not r['central']),
 ('50m以上・中央',lambda r:r['dist']>=50 and r['central'])]
bands=[]
for name,f in GROUPS:
    rs=[r for r in b if f(r)]
    bands.append(dict(group=name,n=len(rs),
        own_shot_15=sum(r['shot_own_15']>0 for r in rs), opp_shot_15=sum(r['shot_opp_15']>0 for r in rs),
        own_shot_30=sum(r['shot_own_30']>0 for r in rs), opp_shot_30=sum(r['shot_opp_30']>0 for r in rs),
        df_any_free5=sum(r['df_free5_at_kick']>0 for r in rs),
        df_free5_median=st.median([r['df_free5_at_kick'] for r in rs]) if rs else None))
out=dict(source=['t12-gk-success-failure-reasons-2026-12-11.json','t12-long-central-why-2026-12-11.json'],
  population='ノジマGK配球128本／9試合（既存定義のまま）', per_match=per_match, bands=bands,
  not_in_rows=['配球後窓のxG','スコア状態','相手プレス強度','空いたDFの身体の向き・前向きの受け手の有無','27.2.0境界','相手GKの利き足'])
(HERE/'talk-prep-2026-12-11-night.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
for r in per_match: print(r)
for r in bands: print(r)
# 図: 試合別 GK配球の内訳（50m以上・中央を目立たせる）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
plt.rcParams["font.family"]="Noto Sans CJK JP"
fig,ax=plt.subplots(figsize=(10,4.2))
x=range(len(per_match)); lc=[r['long_central_50'] for r in per_match]
rest=[r['n']-r['long_central_50'] for r in per_match]
ax.bar(x,rest,color='#b9c6d3',label='それ以外')
ax.bar(x,lc,bottom=rest,color='#c0392b',label='50m以上・中央')
for i,r in enumerate(per_match): ax.text(i,r['n']+0.3,f"{r['long_central_50']}/{r['n']}",ha='center',fontsize=9)
ax.set_xticks(list(x)); ax.set_xticklabels([r['date'][5:] for r in per_match])
ax.set_ylabel('GK配球（本）'); ax.set_title('ノジマGK配球128本の試合別内訳（9試合、既存明細の切り出し）')
ax.legend(frameon=False); ax.spines[['top','right']].set_visible(False); fig.tight_layout()
fig.savefig(HERE/'talk-prep-2026-12-11-night.png',dpi=160); print('png ok')
