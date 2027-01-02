import json, os, re, csv, hashlib
W=os.path.dirname(os.path.abspath(__file__))
def pitch(name, players, arrows=[], Wd=1600,Ht=1000, crop=None):
    # players: (label,x 0-100 length attack right,y 0-100 top=left flank,bottom=right flank,color)
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd} {Ht}" width="{Wd}" height="{Ht}">',
    '<rect width="100%" height="100%" fill="#14532d"/>',
    f'<rect x="40" y="40" width="{Wd-80}" height="{Ht-80}" fill="none" stroke="#fff" stroke-width="6"/>',
    f'<line x1="{Wd/2}" y1="40" x2="{Wd/2}" y2="{Ht-40}" stroke="#fff" stroke-width="5"/>',
    f'<circle cx="{Wd/2}" cy="{Ht/2}" r="130" fill="none" stroke="#fff" stroke-width="5"/>',
    f'<rect x="40" y="{Ht/2-220}" width="240" height="440" fill="none" stroke="#fff" stroke-width="5"/>',
    f'<rect x="{Wd-280}" y="{Ht/2-220}" width="240" height="440" fill="none" stroke="#fff" stroke-width="5"/>',
    '<defs><marker id="a" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#facc15"/></marker></defs>']
    def XY(x,y): return (40+x/100*(Wd-80),40+y/100*(Ht-80))
    for x1,y1,x2,y2 in arrows:
        a,b=XY(x1,y1);c,d=XY(x2,y2)
        s.append(f'<line x1="{a:.0f}" y1="{b:.0f}" x2="{c:.0f}" y2="{d:.0f}" stroke="#facc15" stroke-width="10" marker-end="url(#a)"/>')
    for label,x,y,col in players:
        a,b=XY(x,y)
        s.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="34" fill="{col}" stroke="#fff" stroke-width="5"/>')
        s.append(f'<text x="{a:.0f}" y="{b+72:.0f}" font-size="42" font-family="sans-serif" font-weight="bold" fill="#fff" text-anchor="middle">{label}</text>')
    s.append('</svg>')
    open(os.path.join(W,name),'w').write('\n'.join(s))

Y='#f8e000'; B='#2563eb'; R='#dc2626'
# Slide4 goal scenes: attack right, Nielsen/Ogawa central
pitch('jef-goal-scenes.svg',[('Nielsen',82,52,Y),('Ogawa',72,44,Y),('Murphy',48,58,Y),('Sokołowska',78,66,B),('Tsutsui',78,36,B)],[(48,58,70,46),(72,44,80,50)])
# avg positions from json: x=length+50, y=50+width (right flank bottom)
data=json.load(open(os.path.join(W,'avg-positions-2029-10-31.json')))
pl=[]
for p in data:
    if not p['starter']: continue
    col=Y if p['team']=='away' else B
    pl.append((p['name'].split()[-1],p['avg_length']+50,50+p['avg_width']*1.4,col))
pitch('avg-positions-2029-10-31.svg',pl)
# Slide5 Chiba possession (Chiba attack right): LB Tsukiji top, RB Shiragaki bottom, Onuma top-center, Hasuwa bottom-center
pitch('jef-pitch-2-chiba-possession.svg',
 [('Shimizu',6,50,Y),('Tsukiji',28,12,Y),('Onuma',24,36,Y),('Hasuwa',24,64,Y),('Shiragaki',28,88,Y),('Murphy',42,56,Y),('Ochiai',42,42,Y),('Lekven',68,14,Y),('Ogawa',64,50,Y),('Kojima',68,86,Y),('Nielsen',84,50,Y)],
 [(28,12,64,18),(28,88,64,82),(42,56,62,50)])
# Slide7 Nojima possession attack right vs Chiba block (Chiba goal right, their LB top)
pitch('jef-pitch-1-nojima-possession.svg',
 [('Tomoe',72,86,B),('Viklund',72,14,B),('Otake',82,50,B),('Sasai',58,60,B),('Hazekawa',46,42,B),('Tsukiji',84,14,Y),('Onuma',88,36,Y),('Hasuwa',88,64,Y),('Shiragaki',84,86,Y),('Murphy',76,56,Y),('Ogawa',68,50,Y)],
 [(72,86,86,70),(72,14,86,34)])
# Slide10 predicted formation correct sides
pitch('jef-predicted-formation.svg',
 [('Shimizu',6,50,Y),('Tsukiji',26,10,Y),('Onuma',22,36,Y),('Hasuwa',22,64,Y),('Shiragaki',26,90,Y),('Ochiai',42,40,Y),('Murphy',42,60,Y),('Lekven',66,12,Y),('Ogawa',62,50,Y),('Kojima',66,88,Y),('Nielsen',84,50,Y)])
# Matchup1 closeup: zone occupies full width (crop final third, right flank bottom)
pitch('jef-matchup1-closeup.svg',
 [('Tomoe',30,82,B),('Sasai',18,58,B),('Otake',72,52,B),('Tsukiji',62,78,Y),('Onuma',78,52,Y),('Hasuwa',88,24,Y),('Murphy',48,38,Y)],
 [(30,82,66,66),(66,66,74,54)])
# Matchup2 central closeup
pitch('jef-matchup2-closeup.svg',
 [('Murphy',22,58,Y),('Ogawa',58,50,Y),('Nielsen',86,50,Y),('Hazekawa',52,36,B),('Barreiros',52,64,B),('Sasai',68,62,B),('Sokołowska',82,68,B)],
 [(22,58,54,52),(58,50,82,50)])
# Ability breakdown charts
rows=list(csv.DictReader(open(os.path.join(W,'nojima-jef-ability-full.csv'),encoding='utf-8-sig')))
attrs=[('finishing','決定力'),('heading','ヘディング'),('off_the_ball','オフザボール'),('passing','パス'),('vision','視野'),('dribbling','ドリブル'),('tackling','タックル'),('positioning','ポジショニング'),('pace','スピード'),('strength','強さ')]
for nm in ['Nielsen','Ogawa','Murphy']:
    r=[x for x in rows if nm in x['name']][0]
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 640" width="900" height="640"><rect width="100%" height="100%" fill="#0b2535"/>']
    for i,(k,lab) in enumerate(attrs):
        v=int(r[k]); y=30+i*60
        s.append(f'<text x="20" y="{y+34}" font-size="34" fill="#fff" font-family="sans-serif">{lab}</text>')
        s.append(f'<rect x="300" y="{y}" width="{v*25}" height="38" fill="#c49363"/>')
        s.append(f'<text x="{315+v*25}" y="{y+34}" font-size="34" fill="#fff" font-family="sans-serif">{v}</text>')
    s.append('</svg>')
    open(os.path.join(W,f'jef-ability-{nm.lower()}.svg'),'w').write('\n'.join(s))
# Neg/pos charts vs league average (baseline=100)
def chart(name,items):
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 700" width="1400" height="700"><rect width="100%" height="100%" fill="#0b2535"/>',
       '<line x1="700" y1="40" x2="700" y2="660" stroke="#fff" stroke-width="5"/>']
    for i,(lab,val,avg) in enumerate(items):
        y=70+i*150; w=val/avg*350
        s.append(f'<text x="30" y="{y+40}" font-size="40" fill="#fff" font-family="sans-serif">{lab}</text>')
        s.append(f'<rect x="700" y="{y}" width="{w:.0f}" height="52" fill="#8597b2"/>')
        s.append(f'<text x="{720+w:.0f}" y="{y+42}" font-size="40" fill="#fff" font-family="sans-serif">{val}</text>')
    s.append('</svg>'); open(os.path.join(W,name),'w').write('\n'.join(s))
chart('jef-negtrans-chart.svg',[('プレス成功率%',19.88,22.54),('再奪取5秒%',17.1,10.8),('再奪取10秒%',30.6,20.0)])
chart('jef-postrans-chart.svg',[('最終3rd到達%',22.4,40.5),('ドリブル成功',13.0,10.04),('決定機',2.0,2.34)])
print('figures done')
for f in sorted(os.listdir(W)):
    if f.endswith('.svg'): print(f,os.path.getsize(os.path.join(W,f)))
