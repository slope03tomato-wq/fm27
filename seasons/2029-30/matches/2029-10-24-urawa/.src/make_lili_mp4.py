import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

# Common full-pitch parts: files/assets/pitch.py (mirror: common/assets/).
# Coordinates are metres on a 105x68m pitch; see pitch-definition.json.
_here = os.path.dirname(os.path.abspath(__file__))
for _cand in [os.path.join(_here, "..", "..", "assets"),
              os.path.join(_here, "..", "..", "..", "..", "common", "assets"),
              os.path.expanduser("~/workspace/goals/fm27-tactics-and-recruitment/files/assets")]:
    if os.path.exists(os.path.join(_cand, "pitch.py")):
        sys.path.insert(0, os.path.normpath(_cand)); break
from pitch import Transform, draw_pitch, draw_player, draw_ball, NAVY, STEEL, GOLD, BALL, WHITE

W, H = 1120, 760; BAR = 118
OUT = sys.argv[1]
T = Transform(56, 40, 9.6)  # 105m -> 1008px, 68m -> 652.8px, same scale both axes
F = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def font(s): return ImageFont.truetype(F, s)
F11, F12, F14, F15, F16, F20 = font(11), font(12), font(14), font(15), font(16), font(20)
clamp01 = lambda v: max(0, min(1, v))
def smooth(v): v = clamp01(v); return v * v * (3 - 2 * v)
def seg(t, a, b): return smooth((t - a) / (b - a))
lerp = lambda a, b, k: a + (b - a) * k
def lp(a, b, k): return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
def quad(a, c, b, k):
    u = 1 - k; return (u*u*a[0] + 2*u*k*c[0] + k*k*b[0], u*u*a[1] + 2*u*k*c[1] + k*k*b[1])

def scene(branch, t):
    # Schematic keyframes in metres (mirrors lili-animation.html scene()).
    k1, k2, k3, k4 = seg(t,0,.30), seg(t,.30,.58), seg(t,.58,.82), seg(t,.82,1)
    kAll = seg(t,.05,.88)
    wideZone = (102, 52)  # x100-105, y48-56: depth<=5m, 14-22m from centre
    wide = lp((61,59), (79,60), k1)
    wide = lp(wide, wideZone, k2) if branch == "B" else lp(wide, (84,55), k2)
    far = lp((67,10), (93,15), seg(t,.42,.82)) if branch == "A" else lp((67,10), (91,16), k3)
    cf = lp((77,33), (96,32), max(k2*.55, k3)); ap = lp((62,38), (83,41), max(k1*.6, k3*.9))
    sb = lp((46,61), (67,62), k1)
    nGk = lp((6,34), (14,36), kAll)
    kitahara = lp((36,9), (70,12), seg(t,.30,.92)) if branch == "A" else lp((36,9), (60,11), kAll)
    tsutsui = lp((24,26), (38,28), kAll); sokolowska = lp((24,42), (40,41), kAll)
    barreiros = lp((40,34), (56,36), kAll); hazekawa = lp((50,25), (67,29), max(k1*.7, kAll))
    lwb = lp((84,56), (88,57), k1); lcb = lp((91,46), (89,49), max(k1, k2*.8))
    ccb = lp((93,34), (91,37), k2); rcb = lp((91,22), (89,25), k2)
    rwb = lp((84,12), (86,17), max(k2, k3)); dm1 = lp((76,27), (80,30), k2)
    dm2 = lp((76,41), (82,45), max(k1, k2)); gk = lp((102,34), (100, 38 if branch=="B" else 30), k3)
    ito = lp((54,25), (63,22), kAll); sakakibara = lp((54,43), (65,47), max(k1, kAll))
    smothers = lp((40,33), (50,31), kAll)
    twist = seg(t,.34,.62); ballAir = 0
    if t < .30: ball = lp((sb[0]+2, sb[1]-1), (wide[0]+2, wide[1]-1), seg(t,.02,.28))
    elif branch == "B":
        if t < .58: ball = (wide[0]+2, wide[1]-1)
        elif t < .82:
            ball = quad((wideZone[0]+1, wideZone[1]-1), (100,47), (cf[0]+1.5, cf[1]), k3)
            ballAir = math.sin(k3*math.pi)*.55
        else: ball = lp((cf[0]+1.5, cf[1]), (104.5,32), k4)
    else:
        if t < .42: ball = (wide[0]+2, wide[1]-1)
        elif t < .82:
            ball = quad((86,54), (74,30), (far[0]+1.5, far[1]+1), seg(t,.42,.82))
            ballAir = math.sin(seg(t,.42,.82)*math.pi)
        else: ball = lp((far[0]+1.5, far[1]+1), (far[0]+5, far[1]+3), k4)
    return dict(wide=wide,far=far,cf=cf,ap=ap,sb=sb,nGk=nGk,kitahara=kitahara,
                tsutsui=tsutsui,sokolowska=sokolowska,barreiros=barreiros,
                hazekawa=hazekawa,lwb=lwb,lcb=lcb,ccb=ccb,rcb=rcb,rwb=rwb,
                dm1=dm1,dm2=dm2,gk=gk,ito=ito,sakakibara=sakakibara,
                smothers=smothers,ball=ball,ballAir=ballAir,twist=twist)

def phase(branch, t):
    pre = "選択B：条件ゾーン→ミドルボール　｜　" if branch == "B" else "選択A：ファーサイド対角　｜　"
    if t < .30: s = "局面 1｜右ワイドで受ける：浦和左WB／左CBが外へ出る"
    elif t < .58: s = "局面 2｜ねじれの遅れを使って条件ゾーンへ運ぶ" if branch=="B" else "局面 2｜ボール側へ寄せ切って、対角の角度を作る"
    elif t < .82: s = "局面 3｜条件ゾーン到達 → ミドルボールのクロス" if branch=="B" else "局面 3｜ファーサイドへ対角パス"
    else: s = "局面 4｜CFがニア〜中央で合わせる" if branch=="B" else "局面 4｜ファーサイドで受けて1対1"
    return pre + s

def rr(d, box, r, **kw): d.rounded_rectangle(box, radius=r, **kw)
def text_c(d, xy, s, f, fill):
    w = d.textlength(s, font=f); d.text((xy[0]-w/2, xy[1]), s, font=f, fill=fill)

def callout(d, x, y, lines, anchor_m):
    w = max(d.textlength(s, font=F15) for s in lines) + 24; h = len(lines)*21 + 16
    if anchor_m:
        a = T.pt(anchor_m); d.line([x+w/2, y+h, a[0], a[1]], fill=GOLD, width=2)
    rr(d, [x, y, x+w, y+h], 12, fill=NAVY, outline=GOLD, width=3)
    for i, s in enumerate(lines): d.text((x+12, y+10+i*21), s, font=F15, fill=(238,242,246))

def arrow(d, a_m, b_m, color=GOLD, width=4):
    a, b = T.pt(a_m), T.pt(b_m)
    dist = math.hypot(b[0]-a[0], b[1]-a[1]); n = max(1, int(dist//18))
    for i in range(n):
        if i % 2 == 0: d.line([lp(a,b,i/n), lp(a,b,(i+1)/n)], fill=color, width=width)
    ang = math.atan2(b[1]-a[1], b[0]-a[0])
    d.polygon([b, (b[0]-16*math.cos(ang-.42), b[1]-16*math.sin(ang-.42)),
                  (b[0]-16*math.cos(ang+.42), b[1]-16*math.sin(ang+.42))], fill=color)

def draw(branch, t):
    img = Image.new('RGB', (W, H+BAR), NAVY); d = ImageDraw.Draw(img, 'RGBA')
    s = scene(branch, t)
    draw_pitch(d, T)  # full pitch, 105x68m, true scale both axes
    # Margin labels (never crossing pitch lines)
    d.text((T.x(0), 8), "画面上＝ノジマ左／浦和右", font=F16, fill=(238,242,246))
    text_c(d, (T.x(52.5), 8), "ノジマ攻撃 →", F16, (238,242,246))
    w = d.textlength("浦和ゴール", font=F16); d.text((T.x(105)-w, 8), "浦和ゴール", font=F16, fill=(238,242,246))
    d.text((T.x(0), T.y(68)+10), "画面下＝ノジマ右／浦和左", font=F14, fill=(238,242,246))
    d.text((T.x(0), T.y(68)+32), "ノジマゴール", font=F14, fill=(185,198,212))
    # Conditional zone: x100-105m, y48-56m (depth<=5m, 14-22m from centre)
    zx0, zy0, zx1, zy1 = T.x(100), T.y(48), T.x(105), T.y(56)
    active = branch == "B" and t > .30
    d.rectangle([zx0, zy0, zx1, zy1], fill=(196,147,99,110 if active else 60))
    zh = zy1 - zy0
    for x in range(int(zx0-zh), int(zx1), 18):
        d.line([max(x,zx0), zy1-max(0,zx0-x), min(x+zh,zx1), zy0+max(0,x+zh-zx1)],
               fill=(196,147,99,200), width=5)
    d.rectangle([zx0, zy0, zx1, zy1], outline=GOLD, width=4 if active else 3)
    label = "条件ゾーン：深さ5m以内 × 中央から幅14–22m"; tw = d.textlength(label, font=F14) + 18
    rr(d, [T.x(105)-tw, T.y(68)+8, T.x(105), T.y(68)+36], 8, fill=GOLD)
    d.text((T.x(105)-tw+9, T.y(68)+13), label, font=F14, fill=NAVY)
    if branch == "A" and t > .24:
        pts = [T.pt(quad((86,54), (74,30), (s['far'][0]+1.5, s['far'][1]+1), i/40)) for i in range(41)]
        for i in range(0, 40, 2): d.line([pts[i], pts[i+1]], fill=WHITE, width=3)
    if branch == "B" and .24 < t < .62:
        arrow(d, (s['wide'][0]+2.5, s['wide'][1]-1.5), (101,53))
    # All 22 players, all moving, small icons with numbers (position numbers).
    for key, num in [('ito',10),('sakakibara',11),('smothers',9),('rwb',2),('rcb',4),
                     ('ccb',5),('lcb',6),('dm1',7),('dm2',8)]:
        draw_player(d, T, s[key], NAVY, GOLD, num, (238,242,246), F11)
    draw_player(d, T, s['lwb'], NAVY, GOLD, 3, (238,242,246), F11, wedge=s['twist'])
    draw_player(d, T, s['gk'], GOLD, NAVY, 1, NAVY, F11)
    for key, num in [('nGk',1),('kitahara',3),('tsutsui',4),('sokolowska',5),
                     ('barreiros',6),('hazekawa',8),('sb',2),('ap',10),('cf',9),
                     ('far',11),('wide',7)]:
        draw_player(d, T, s[key], STEEL, NAVY, num, NAVY, F11)
    draw_ball(d, T, s['ball'], s['ballAir'])
    if .10 <= t < .42: callout(d, 400, 58, ["利き足のねじれ（画面下）","浦和3 Tochitani・11 Sakakibaraが内側へ入り、幅が空白になる"], s['lwb'])
    elif branch=="B" and .42 <= t < .64: callout(d, 400, 58, ["選択B：条件ゾーンへ到達できたら","浮かせずミドルボールのクロス"], s['wide'])
    elif branch=="B" and t >= .64: callout(d, 400, 58, ["ミドルボールのクロス","ニア〜中央、CFの前へ"], s['cf'])
    elif branch=="A" and .42 <= t < .84: callout(d, 330, 58, ["選択A：ファーサイド対角","3CBがスライドし切る前に逆サイドへ"], s['far'])
    elif branch=="A" and t >= .84: callout(d, 330, 58, ["ファーサイドで1対1","ここから縦かカットイン"], s['far'])
    wm = "模式図｜選手位置は実測座標ではありません（ピッチは105×68m実寸比率）"
    w = d.textlength(wm, font=F14); d.text((W-18-w, H-30), wm, font=F14, fill=(238,242,246))
    d.rectangle([0, H, W, H+BAR], fill=NAVY); d.line([0, H, W, H], fill=GOLD, width=2)
    text_c(d, (W/2, H+10), phase(branch, t), F20, (238,242,246))
    text_c(d, (W/2, H+44), "ノジマ 1 Iwasaki 2 Shimabukuro 3 Kitahara 4 Tsutsui 5 Sokolowska 6 Barreiros 7 Tomoe 8 Hazekawa 9 Otake 10 Sasai 11 Viklund", F12, (238,242,246))
    text_c(d, (W/2, H+66), "浦和 1 Peña 2 Sakurai 3 Tochitani 4 Araújo 5 Hammond 6 Nagashima 7 Takarada 8 Takatsuka 9 Smothers 10 Ito 11 Sakakibara", F12, (238,242,246))
    text_c(d, (W/2, H+90), "※アイコン内の数字はポジション番号（布陣順1〜11）です。実背番号は未確認のため使っていません", F12, (185,198,212))
    return img

if __name__ == "__main__":
    FPS = 20
    proc = subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s', f'{W}x{H+BAR}', '-r', str(FPS), '-i','-','-an','-c:v','libx264',
        '-preset','medium','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart', OUT],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n = 0
    for branch in ['B','A']:
        for i in range(9*FPS+1):
            proc.stdin.write(draw(branch, min(1, i/(9*FPS))).tobytes()); n += 1
        last = draw(branch, 1).tobytes()
        for i in range(FPS): proc.stdin.write(last); n += 1
    proc.stdin.close(); proc.wait()
    print('frames', n, 'rc', proc.returncode)
