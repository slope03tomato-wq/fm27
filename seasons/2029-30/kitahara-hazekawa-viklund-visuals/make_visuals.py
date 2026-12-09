#!/usr/bin/env python3
"""fm27 左サイド分析（Kitahara / Hazekawa / Viklund）図版生成。
数値は kitahara-hazekawa-viklund-analysis.md 本文のものだけを使う。
再実行: python3 make_visuals.py （このフォルダに PNG 5点を出力、幅2400px）
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

OUT = Path(__file__).resolve().parent

# --- デザイン定数（先行図版を踏襲） ---
NAVY = "#0B2535"    # 深紺
STEEL = "#8597B2"   # 鋼青
GOLD = "#C49363"    # 金茶
# 赤は不使用。色は選手・分類の区別であり、評価ではない。
INK = "#1c2b36"
MUTED = "#5b6b78"
BG = "#f7f5f1"
GRID = "#d9dee4"
PALE = "#c3cedd"

for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "Noto Sans CJK JP",
    "text.color": INK, "axes.edgecolor": GRID, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": INK, "figure.facecolor": BG,
    "axes.facecolor": BG, "savefig.facecolor": BG,
})


def header(fig, title, subtitle):
    fig.patches.append(Rectangle((0, 0.885), 1, 0.115, transform=fig.transFigure,
                                 facecolor=NAVY, edgecolor="none", zorder=0))
    fig.patches.append(Rectangle((0, 0.878), 1, 0.007, transform=fig.transFigure,
                                 facecolor=GOLD, edgecolor="none", zorder=0))
    fig.text(0.035, 0.982, title, fontsize=18, fontweight="bold", color="white", va="top")
    fig.text(0.035, 0.918, subtitle, fontsize=10.5, color="#c9d4e2", va="top")


def footer(fig, text):
    fig.text(0.035, 0.018, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


def stacked100(ax, rows, seg_labels, seg_colors, legend_scale=1.6, hide_last_label=False):
    """rows: [(行ラベル, [本数...])] を100%帯で描く。"""
    y = np.arange(len(rows))[::-1] * 1.55
    for yi, (label, vals) in zip(y, rows):
        total = sum(vals)
        ax.text(0, yi + 0.62, label, fontsize=12.5, fontweight="bold",
                color=NAVY, va="center")
        left = 0.0
        for idx, (v, c) in enumerate(zip(vals, seg_colors)):
            w = v / total * 100
            ax.barh(yi, w, left=left, height=0.78, color=c, zorder=3,
                    edgecolor=BG, linewidth=2)
            if w >= 7 and not (hide_last_label and idx == len(vals) - 1):
                ax.text(left + w / 2, yi + 0.14, f"{v}本" if ax.get_ylabel() != "回" else f"{v}回",
                        fontsize=14, fontweight="bold", color="white",
                        ha="center", va="center")
                ax.text(left + w / 2, yi - 0.22, f"{w:.1f}%", fontsize=10,
                        color="white", ha="center", va="center")
            left += w
    # 凡例（帯の上）
    x = 0.0
    for lab, c in zip(seg_labels, seg_colors):
        ax.add_patch(Rectangle((x, y[0] + 1.28), 3.2, 0.30, facecolor=c,
                               edgecolor="none", clip_on=False))
        ax.text(x + 4.2, y[0] + 1.43, lab, fontsize=11, color=INK, va="center")
        x += 4.2 + len(lab) * legend_scale + 5
    ax.set_xlim(0, 100)
    ax.set_ylim(y[-1] - 0.75, y[0] + 1.85)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9.5)
    ax.set_yticks([])
    ax.grid(axis="x", color=GRID, lw=0.7, zorder=0)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)


# ============================================================ 1. pass-split
def pass_split():
    fig, ax = plt.subplots(figsize=(12, 5.9))
    header(fig, "Kitaharaのパスは全数ではHazekawaへも入る。前進パスは77.8%（63/81本）がViklund宛",
           "Kitaharaの完了パスの受け手内訳（9試合、スローイン除外）｜Viklund＝IF、Kitahara＝DL位置のWB")
    rows = [("全完了パス（母数 399本）", [113, 90, 196]),
            ("うちプログレッシブパス（母数 81本）", [63, 6, 12])]
    stacked100(ax, rows, ["Viklund宛", "Hazekawa宛", "その他"],
               [NAVY, GOLD, STEEL])
    ax.set_xlabel("受け手の割合（100%帯、本数を併記）", fontsize=10)
    ax.annotate("Hazekawa宛は 22.6% → 7.4% に落ちる",
                xy=(81.5, 0.45), xytext=(58, -1.55), fontsize=11,
                fontweight="bold", color="#8a643c",
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2))
    ax.set_ylim(-2.35, 3.65)
    footer(fig, "プログレッシブパス＝Wyscout式（前進量：自陣ハーフ内30m以上／ハーフ跨ぎ15m以上／相手ハーフ内10m以上）。全完了パス399本には未同定の受け手4本を含む（「その他」に含まれる）。\n"
                "Kitahara→Hazekawa 90/399本の前進量中央値は+0.2m（横・戻し中心）、Kitahara→Viklund 113/399本は+14.7m。2面は母数が違うため割合だけを比べない。色は受け手の区別であり評価ではない。")
    fig.subplots_adjust(left=0.045, right=0.975, top=0.80, bottom=0.20)
    save(fig, "pass-split.png")


# ============================================================ 2. height-gap
def height_gap():
    fig, ax = plt.subplots(figsize=(12, 6.5))
    header(fig, "内側受け手の高さ：HazekawaはKitaharaとほぼ同じ高さの場面が多い",
           "出し手が完了パスを蹴った時点で、内側受け手が出し手より前方にいる割合（9試合）｜左右は役割等が違う参照比較")
    cats = ["前方にいる", "10m以上前方にいる\n（目安。注記参照）"]
    haz = [58.8, 20.3]   # 211/359回、73/359回（JSONの%と母数から一意）
    sas = [95.1, 60.8]   # 391/411回、250/411回（同上）
    haz_n = ["211/359回", "73/359回"]
    sas_n = ["391/411回", "250/411回"]
    x = np.arange(2); w = 0.34
    b1 = ax.bar(x - w / 2, haz, width=w, color=GOLD, zorder=3,
                label="Hazekawa（Kitaharaのパス時、母数359回）")
    b2 = ax.bar(x + w / 2, sas, width=w, color=NAVY, zorder=3,
                label="Sasai（Shimabukuroのパス時、母数411回）")
    for bars, ns in ((b1, haz_n), (b2, sas_n)):
        for b, nlab in zip(bars, ns):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2,
                    f"{b.get_height():.1f}%\n{nlab}", fontsize=13.5, fontweight="bold",
                    ha="center", va="bottom", color=NAVY, linespacing=1.25)
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=12)
    ax.set_ylim(0, 118); ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("割合（%）", fontsize=10.5)
    ax.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.14), ncol=2,
              frameon=False, fontsize=11)
    # 中央値の注記ボックス
    ax.text(0.375, 0.96, "前方への距離の中央値\nHazekawa +2.3m（Kitaharaとほぼ同じ高さ）\nSasai +12.4m",
            transform=ax.transAxes, fontsize=11, color=INK, va="top", linespacing=1.55,
            bbox=dict(boxstyle="round,pad=0.55", facecolor="white", edgecolor=GOLD, lw=1.4))
    ax.text(0.375, 0.72, "コースが空いている割合（小さな参照値）\nHazekawa 77.7%（279/359回）／Sasai 62.5%（257/411回）",
            transform=ax.transAxes, fontsize=10, color=MUTED, va="top", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor=GRID, lw=1.1))
    footer(fig, "母数は候補受け手が出場している出し手の完了パス（Hazekawa出場時のKitahara 359回、Sasai出場時のShimabukuro 411回）。前方距離＝受け手のay−出し手のay、蹴ったフレームで判定。\n"
                "10mはプログレッシブ定義由来の目安であり、受けられる条件そのものではない。左右は出し手・受け手・役割等が違う参照比較で、右が正解の基準ではない。\n"
                "位置の記述であり原因の断定ではない。色は区別であり評価ではない。")
    fig.subplots_adjust(left=0.07, right=0.975, top=0.79, bottom=0.185)
    save(fig, "height-gap.png")


# ============================================================ 3. wide-reception
def wide_reception():
    fig, ax = plt.subplots(figsize=(12, 6.9))
    header(fig, "ワイド受領後：前に出る動きは同等水準、次がクロスの割合に差（参照比較）",
           "ワイド受領の次行動（9試合）｜Viklund（IF）左ワイド対Tomoe（W）右ワイド。役割・受領条件が違う")
    ax.set_ylabel("回")  # stacked100 の単位切替用
    rows = [("Viklund 左ワイド受領（母数 191回）", [16, 101, 74]),
            ("Tomoe 右ワイド受領（母数 331回）", [42, 153, 136])]
    stacked100(ax, rows, ["次行動がクロス", "後ろ向きパス／喪失（合算）", "上記2分類以外"],
               [GOLD, STEEL, PALE], hide_last_label=True)
    ax.set_ylabel("")
    ax.set_xlabel("次行動の割合（100%帯、回数を併記）", fontsize=10)
    ax.set_ylim(-4.35, 3.65)
    # ペース主因不支持の併記（誤読防止のため帯の直下に並べる）
    notes = [("前に出た距離（中央値）", "Viklund +6.2m", "Tomoe +5.7m"),
             ("受領時点の最寄り相手を上回った割合", "Viklund 73.8%（141/191回）", "Tomoe 76.7%（254/331回）")]
    for i, (ttl, a, b) in enumerate(notes):
        xx = 2 + i * 50
        ax.text(xx, -1.55, ttl, fontsize=10.5, color=MUTED, va="center")
        ax.text(xx, -2.12, a, fontsize=13, fontweight="bold", color="#8a643c", va="center")
        ax.text(xx, -2.68, b, fontsize=13, fontweight="bold", color=NAVY, va="center")
    ax.plot([0, 100], [-1.18, -1.18], color=GRID, lw=1)
    ax.text(2, -3.30, "受領条件の違い：オープン受領（最寄り相手5m以上）Viklund 48.2%（92/191回）対 Tomoe 67.4%（223/331回）",
            fontsize=10, color=MUTED, va="center")
    ax.text(2, -3.78, "ファイナルサード受領 Viklund 34.6%（66/191回）対 Tomoe 45.0%（149/331回）",
            fontsize=10, color=MUTED, va="center")
    footer(fig, "受領＝完了パスの到達位置がワイド。次行動＝受領後15秒以内の最初のパス／クロス／シュート。後ろ向き＝前進量−2m未満で、喪失との合算（内訳は分けない）。2分類の合計は100%にならない。\n"
                "前に出た距離＝次行動までのay最大増加の中央値。「上回った」は受領時点の最寄り相手のay基準の近似で、相手の後退対応を含む。相手SBの能力値がなくペースの相対比較は未検証。\n"
                "結論は「ペース不足は主因として不支持」までであり、「ペースに問題はない」とは言わない。色は分類の区別であり評価ではない。")
    fig.subplots_adjust(left=0.045, right=0.975, top=0.80, bottom=0.20)
    save(fig, "wide-reception.png")


# ============================================================ 4. cross-output
def cross_output():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5),
                             gridspec_kw={"width_ratios": [1.55, 1]})
    header(fig, "左ワイドからのクロス：弾道と完了を分けて見る（小標本）",
           "オープンプレークロス（コーナー除く、9試合）｜Viklund（IF）20本対Kitahara（DL位置のWB）13本")
    # 左：弾道の100%帯
    ax = axes[0]
    rows = [("Viklund 左ワイドから（母数 20本）", [3, 4, 13]),
            ("Kitahara 左ワイドから（母数 13本）", [4, 2, 7])]
    stacked100(ax, rows, ["ローボール", "ミドルボール", "ハイボール"],
               [GOLD, STEEL, NAVY], legend_scale=2.7)
    ax.set_title("弾道の内訳", fontsize=13.5, fontweight="bold", color=NAVY,
                 loc="left", pad=8)
    ax.set_xlabel("割合（100%帯、本数を併記）", fontsize=10)
    # 右：完了率（0-100%軸で小標本を過剰強調しない）
    ax = axes[1]
    names = ["Viklund\n2/20本", "Kitahara\n4/13本"]
    rates = [10.0, 30.8]
    bars = ax.bar([0, 1], rates, width=0.52, color=[STEEL, NAVY], zorder=3)
    for b, r in zip(bars, rates):
        ax.text(b.get_x() + b.get_width() / 2, r + 2.5, f"{r:.1f}%",
                fontsize=16, fontweight="bold", ha="center", color=NAVY)
    ax.set_xticks([0, 1]); ax.set_xticklabels(names, fontsize=11)
    ax.set_ylim(0, 100); ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("完了率（%）", fontsize=10.5)
    ax.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.set_title("完了率（軸は0〜100%）", fontsize=13.5, fontweight="bold",
                 color=NAVY, loc="left", pad=10)
    ax.text(0.5, 63, "直後xG／1本（20フレーム）\nViklund 0.0084／Kitahara 0.0227\nクリーン（蹴った時点で最寄り相手3m超）\nViklund 14/20本 70.0%／Kitahara 9/13本 69.2%\n"
                      "＝寄せの距離では同水準（完了・弾道とは別指標）\nエリア内味方3人以上\nViklund 13/20本 65.0%／Kitahara 13/13本 100%",
            ha="center", fontsize=9.5, color=INK, linespacing=1.55,
            bbox=dict(boxstyle="round,pad=0.55", facecolor="white", edgecolor=GRID, lw=1.1))
    footer(fig, "弾道：ローボール最高点0.6m未満／ミドル0.6〜1.8m／ハイ1.8m超。小標本（20本・13本）で、完了1本で完了率はViklund側5.0ポイント、Kitahara側7.7ポイント動く。\n"
                "供給状況（エリア内人数等）も異なるため、完了率の差を能力差として断定しない。色は弾道・選手の区別であり評価ではない。")
    fig.subplots_adjust(left=0.045, right=0.975, top=0.765, bottom=0.175, wspace=0.22)
    save(fig, "cross-output.png")


# ============================================================ 5. pitch-role
def draw_pitch(ax):
    # ミドルサード途中〜ファイナルサードを表示。x=中央線からの横位置（左が負＝画面左）, y=自陣ゴール側から
    ax.set_xlim(-41, 41); ax.set_ylim(14, 112); ax.set_aspect("equal"); ax.axis("off")
    for x0, x1, c in [(-34, -20.16, "#e3e9f0"), (-20.16, -9.16, "#f3ead9"),
                      (-9.16, 9.16, "#e3e9f0"), (9.16, 20.16, "#f3ead9"),
                      (20.16, 34, "#e3e9f0")]:
        ax.add_patch(Rectangle((x0, 25), x1 - x0, 80, facecolor=c, edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((-34, 25), 68, 80, facecolor="none",
                           edgecolor=STEEL, lw=1.4, zorder=2))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.plot([x, x], [25, 105], color=STEEL, lw=1, ls=(0, (4, 3)), zorder=2)
    for yy in (35, 70):  # サード境界
        ax.plot([-34, 34], [yy, yy], color=STEEL, lw=1.1, zorder=2)
    # ペナルティエリア模式
    ax.add_patch(Rectangle((-20.16, 88.5), 40.32, 16.5, facecolor="none",
                           edgecolor=STEEL, lw=1.1, zorder=2))
    for x, lab in [(-27, "左ワイド"), (-14.7, "左HS"), (0, "中央"),
                   (14.7, "右HS"), (27, "右ワイド")]:
        ax.text(x, 108, lab, fontsize=9.5, ha="center", color=MUTED)
    for yy, lab in [(52.5, "ミドルサード"), (80, "ファイナルサード")]:
        ax.text(27, yy, lab, fontsize=9, ha="center", va="center", color=MUTED,
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white",
                          edgecolor="none", alpha=0.75), zorder=3)
    ax.text(-34, 110.5, "左", fontsize=12, fontweight="bold", color=NAVY, ha="center")
    ax.text(34, 110.5, "右", fontsize=12, fontweight="bold", color=NAVY, ha="center")
    ax.annotate("", xy=(-38, 100), xytext=(-38, 82),
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2.6))
    ax.text(-38, 76, "攻撃\n方向", fontsize=9, ha="center", color="#8a643c",
            fontweight="bold", linespacing=1.2)


def player(ax, x, y, name, color, tx, ty, ha="center"):
    ax.scatter([x], [y], s=210, color=color, edgecolor="white", lw=1.6, zorder=6)
    ax.text(tx, ty, name, fontsize=10, fontweight="bold", color=NAVY, ha=ha,
            va="center", zorder=7, linespacing=1.25,
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=GRID))


def arrow(ax, p0, p1, color, ls="-", rad=0.0, lw=3.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=17,
                                 color=color, lw=lw, linestyle=ls, zorder=5,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=9, shrinkB=9))


def pitch_role():
    fig, axes = plt.subplots(1, 2, figsize=(12, 8.1))
    header(fig, "左サイドの形：実測分類の模式配置と、役割分担の仮説（ピッチ模式図・実座標ではない）",
           "Viklund＝IF、Kitahara＝DL位置のWB。配置・距離・レーン幅は概念説明用で実測ではない（ミドルサード途中〜ファイナルサード）")
    # --- 左：実測の形 ---
    ax = axes[0]; draw_pitch(ax)
    ax.set_title("実測分類に基づく模式配置（実線＝実測傾向の模式）", fontsize=13,
                 fontweight="bold", color=NAVY, pad=30, loc="left")
    kit, haz, vik, ota = (-24, 48), (-15, 50), (-27, 76), (-2, 86)
    arrow(ax, kit, vik, NAVY, rad=-0.10)                    # 実測傾向の模式（実軌跡ではない）
    arrow(ax, kit, haz, STEEL, rad=0.25)                    # 横・戻し
    arrow(ax, vik, (-8, 93), GOLD, rad=0.18)                # クロス方向の模式
    player(ax, *kit, "Kitahara（WB）", NAVY, -24, 41)
    player(ax, *haz, "Hazekawa", GOLD, -13, 57.5)
    player(ax, *vik, "Viklund（IF）\n左ワイド受領191回", GOLD, -24, 83.5)
    player(ax, *ota, "Otake", STEEL, 4.5, 86)
    ax.text(-33.5, 63, "プログレッシブ\n63/81本（77.8%）が\nViklund宛", fontsize=9.5, color=NAVY,
            fontweight="bold", linespacing=1.35, zorder=8,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="none", alpha=0.85))
    ax.text(-10.5, 44.5, "前方距離中央値+2.3m\n（359回、別母数）", fontsize=9,
            color=MUTED, linespacing=1.35, zorder=8,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="none", alpha=0.85))
    ax.text(-33.5, 22.5, "実線＝実測傾向を模式化した矢印（実軌跡ではない）。\n"
                          "数値は別母数の注記（63/81本・359回・左ワイド受領191回で\n最寄り味方〈出し手除く〉中央値14.0m）。中央値を合成した\n1場面ではなく、配置は平均位置でも実座標でもない。",
            fontsize=9.5, color=INK, va="top", linespacing=1.55)
    # --- 右：役割分担の形 ---
    ax = axes[1]; draw_pitch(ax)
    ax.set_title("役割分担の仮説・承認待ち（破線＝仮説）", fontsize=13,
                 fontweight="bold", color=NAVY, pad=30, loc="left")
    kit, haz, vik, ota = (-27, 74), (-15, 58), (-13, 82), (-1, 88)
    arrow(ax, (-24, 48), kit, NAVY, ls=(0, (4, 2)), rad=-0.08)   # 仮説：WBが幅を引き取る
    arrow(ax, kit, (-7, 94), NAVY, ls=(0, (4, 2)), rad=0.15)     # 仮説：外側からの供給
    arrow(ax, haz, vik, GOLD, ls=(0, (4, 2)), rad=-0.15)         # 仮説：内側でつなぐ
    player(ax, *kit, "Kitahara（WB）\n左ワイドの幅・供給", NAVY, -24.5, 66)
    player(ax, *haz, "Hazekawa\n内側支援", GOLD, -14, 51)
    player(ax, *vik, "Viklund（IF）\n左HS／中央寄り", GOLD, -13, 89.5)
    player(ax, *ota, "Otake", STEEL, 5.5, 88)
    ax.text(-33.5, 22.5, "破線＝仮説・承認待ちの動き（未実施。Kitaharaの追い越しは未集計）。\n"
                          "左ワイドクロス完了はKitahara 4/13本（30.8%）、Viklund 2/20本（10.0%）。\n"
                          "小標本で供給状況も違うため、能力比較や効果の確定ではない。",
            fontsize=9.5, color=INK, va="top", linespacing=1.55)
    footer(fig, "模式図であり実座標ではない。関係選手のみを概念配置し、ドット間の距離・レーン幅は実寸ではないため、近さ・遠さの印象で読まない。攻撃方向は上。数値は別々の母数の実測注記である。\n"
                "左の実線は実測傾向の模式、右の破線は仮説・承認待ちであり混同しない。Kitaharaの追い越し頻度は未集計のため原因を個人の動きだけに帰属させない。色は選手の区別であり評価ではない。")
    fig.subplots_adjust(left=0.03, right=0.98, top=0.79, bottom=0.11, wspace=0.10)
    save(fig, "pitch-role.png")


if __name__ == "__main__":
    pass_split(); height_gap(); wide_reception(); cross_output(); pitch_role()
