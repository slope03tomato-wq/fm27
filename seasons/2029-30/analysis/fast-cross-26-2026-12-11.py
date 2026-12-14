#!/usr/bin/env python3
"""Q-048 速いクロス26本の記述（2026-12-11夜。決定C維持、記録と検証のみ）。

問い（night-cross-check-2026-12-11.md 組5）: TI-01設計が副指標に置いた
「保持10秒以内のクロス26/174本、その後xG/1本0.078」の高さが、Q-008で
唯一薄く残った幾何（深さ・角度・レーン・低い球）の言い換えなのか、
速さ自体の上乗せなのか。同じ母数・同じ物差しで交差させた表が無かった。

母数: t20-cross-conditions-f13-subs-2026-12-11.json の T-20D 明細174行
（ノジマ、オープンプレー、セットプレー除外、種別12/13/15/16、9試合）。
新規の生フレーム集計はしていない。ゴール角度だけ明細の蹴った座標から
fmlens_metrics.goal_angle_deg（両ポスト±3.66m、FORMAT第9節14項）で足す。

注意（明細の性質）:
- seq_sec = 局面（保持）開始からクロスまでの秒数。局面に属さない2本は
  seq_sec欠測で「速さ不明」。残り148本 = 10秒超146本 + 不明2本であり、
  主対照は26本 対 146本、不明2本は別掲（どちらも受け手なし・その後xG 0）。
- down_xg = 同一局面でクロスの後に来た味方シュートのxG合計（シュート
  単位帰属の足し上げ）。クロス直後とは限らないため shot_within_5s を併記。
- end_* / forward_m / cand_* / land_margin は軌跡終点（traj[-1]）由来で、
  FORMAT第9節17項により狙い・着地点として使わないため本測定では不使用。
- 受領時点の位置は174行明細に無い。Q-008で残ったのは受領の幾何であり、
  本測定で比べられるのは蹴った場所の幾何まで。この欠け自体を結論に残す。
- 10秒の境界と「一番価値が高い層」は、多数の層を見た後の事後の拾い上げ
  である。区間・再抽出は大きさの目安で、確認の検定ではない。

出力: fast-cross-26-2026-12-11.json（174行明細＋交差表＋集中度＋ゲート試算）
      fast-cross-26-2026-12-11.png（図1点）
"""
import collections
import json
import math
import pathlib
import random
import statistics as st
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

SEED = 20261211
random.seed(SEED)

src = json.loads((BASE / "t20-cross-conditions-f13-subs-2026-12-11.json")
                 .read_text(encoding="utf-8"))["T-20D"]
rows = [dict(r) for r in src["rows"]]
_old = json.loads((BASE / "t20-box-entry-method-2026-12-10.json")
                  .read_text(encoding="utf-8"))
_names = {r["supplier_pid"]: r["supplier"] for r in _old["records"]
          if r.get("supplier")}

for r in rows:
    r["kick_angle_deg"] = round(FM.goal_angle_deg(r["kick_lx"],
                                                  r["kick_depth_m"]), 2)
    r["kick_abs_lx"] = abs(r["kick_lx"])
    r["kick_goal_dist_m"] = round(math.hypot(r["kick_lx"],
                                             r["kick_depth_m"]), 2)
    r["speed_group"] = ("速い（保持10秒以内）" if r["seq_sec"] is not None
                        and r["seq_sec"] <= 10 else
                        "10秒超" if r["seq_sec"] is not None else "速さ不明")
    r["supplier"] = _names.get(r["supplier_pid"], "未同定")

F = [r for r in rows if r["speed_group"].startswith("速い")]
S = [r for r in rows if r["speed_group"] == "10秒超"]
U = [r for r in rows if r["speed_group"] == "速さ不明"]

# ---- 再現照合（出典の集計と一致しなければ止まる）
assert len(rows) == src["denominator"]["all_crosses"] == 174
assert len(F) == src["by_seq_sec"]["10秒以内"]["n"] == 26
assert len(S) == 146 and len(U) == src["denominator"]["no_seq"] == 2
assert round(sum(r["down_xg"] for r in F) / 26, 4) == \
    src["by_seq_sec"]["10秒以内"]["down_xg_per"] == 0.0779
assert round(sum(r["down_xg"] for r in rows) / 174, 4) == \
    src["overall"]["down_xg_per"] == 0.0278
assert sum(r["completed"] for r in rows) == 31
assert all(r["down_xg"] == 0 and not r["completed"] for r in U)


def mean(v):
    return sum(v) / len(v) if v else None


def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, completed=sum(r["completed"] for r in rs),
                completed_pct=round(100 * sum(r["completed"] for r in rs) / n, 1),
                down_xg=round(sum(r["down_xg"] for r in rs), 4),
                down_xg_per=round(sum(r["down_xg"] for r in rs) / n, 4),
                down_shots=sum(r["down_shots"] for r in rs),
                shot_5s=sum(r["shot_within_5s"] for r in rs),
                nonzero=sum(r["down_xg"] > 0 for r in rs))


def dist(rs, k):
    v = sorted(r[k] for r in rs if r.get(k) is not None)
    if not v:
        return None
    q = st.quantiles(v, n=4, method="inclusive") if len(v) > 1 else [v[0]] * 3
    return dict(n=len(v), median=round(st.median(v), 2),
                q1=round(q[0], 2), q3=round(q[2], 2),
                min=v[0], max=v[-1])


def auc(a, b):
    """速い1本と10秒超1本を取り出したとき速い側が大きい割合（0.5=無分離）。"""
    return round((sum(x > y for x in a for y in b)
                  + .5 * sum(x == y for x in a for y in b)) / (len(a) * len(b)), 3)


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


BANDS = {
    "蹴ったレーン": lambda r: r["kick_lane"],
    "左右": lambda r: r["kick_side"],
    "蹴った深さ": lambda r: ("6m以内" if r["kick_depth_m"] <= 6 else
                            "6〜11m" if r["kick_depth_m"] <= 11 else
                            "11〜16.5m" if r["kick_depth_m"] <= 16.5 else "16.5m超"),
    "蹴った場所のゴール角度": lambda r: ("5度未満" if r["kick_angle_deg"] < 5
                                        else "5度以上"),
    "弾道": lambda r: r["height_class"],
    "受け手記録": lambda r: "あり" if r["completed"] else "なし",
    "エリア内味方（蹴った時点）": lambda r: ("1人以下" if r["own_box_n"] <= 1 else
                                          "2人" if r["own_box_n"] == 2 else
                                          "3人" if r["own_box_n"] == 3 else "4人以上"),
    "エリア内守備側": lambda r: ("3人以下" if r["opp_box_n"] <= 3 else
                                "4〜5人" if r["opp_box_n"] <= 5 else "6人以上"),
    "エリア内人数差": lambda r: ("-4以下" if r["box_diff"] <= -4 else
                                "-3〜-2" if r["box_diff"] <= -2 else
                                "-1" if r["box_diff"] == -1 else "0以上"),
    "保持の始まったサード": lambda r: r["start_third"],
    "入口から5秒以内（即クロス）": lambda r: "はい" if (r["ft_sec"] or 99) <= 5 else "いいえ",
    "スコア": lambda r: r["score"],
    "守備ラインの深さ": lambda r: ("10m以内" if r["line_h_m"] <= 10 else
                                  "10〜16.5m" if r["line_h_m"] <= 16.5 else "16.5m超"),
    "エリア内で走って前向きの味方": lambda r: "いる" if r["own_box_run_fwd"] else "いない",
    "試合": lambda r: r["date"],
    "蹴った選手": lambda r: r["supplier"],
}
ORDER = {  # 表の行順（無いキーは出現順）
    "蹴った深さ": ["6m以内", "6〜11m", "11〜16.5m", "16.5m超"],
    "弾道": ["ローボール", "ミドルボール", "ハイボール"],
    "エリア内味方（蹴った時点）": ["1人以下", "2人", "3人", "4人以上"],
    "エリア内守備側": ["3人以下", "4〜5人", "6人以上"],
    "保持の始まったサード": ["自陣サード", "ミドルサード", "ファイナルサード"],
}

cross_tabs = {}
for name, fn in BANDS.items():
    keys = ORDER.get(name) or sorted({fn(r) for r in F + S}, key=str)
    cross_tabs[name] = {k: dict(fast=agg([r for r in F if fn(r) == k]),
                                slow=agg([r for r in S if fn(r) == k]))
                        for k in keys if any(fn(r) == k for r in F + S)}

CONT = ["seq_sec", "ft_sec", "passes_before", "kick_depth_m", "kick_angle_deg",
        "kick_abs_lx", "kick_goal_dist_m", "height_m", "flight_sec",
        "own_box_n", "opp_box_n", "box_diff", "own_box_max_speed",
        "line_h_m", "kicker_pressure_m", "kicker_speed"]
continuous = {k: dict(fast=dist(F, k), slow=dist(S, k),
                      auc_fast_higher=auc([r[k] for r in F if r.get(k) is not None],
                                          [r[k] for r in S if r.get(k) is not None]))
              for k in CONT}

# ---- 構成の言い換えか（標準化）: 速い26本の構成に10秒超の層別率を当てる
def standardize(fn):
    keys = sorted({fn(r) for r in F + S}, key=str)
    cells, exp_xg, exp_comp = {}, 0.0, 0.0
    for k in keys:
        f = [r for r in F if fn(r) == k]
        s = [r for r in S if fn(r) == k]
        cells[str(k)] = dict(fast_n=len(f), slow_n=len(s),
                             slow_down_xg_per=round(mean([r["down_xg"] for r in s]), 4)
                             if s else None)
        if s:
            exp_xg += len(f) * mean([r["down_xg"] for r in s])
            exp_comp += len(f) * mean([r["completed"] for r in s])
    return dict(expected_down_xg_per=round(exp_xg / len(F), 4),
                expected_completed_rate=round(exp_comp / len(F), 3), cells=cells)


standardization = {
    "蹴ったレーン": standardize(BANDS["蹴ったレーン"]),
    "弾道": standardize(BANDS["弾道"]),
    "蹴った深さ": standardize(BANDS["蹴った深さ"]),
    "ゴール角度": standardize(BANDS["蹴った場所のゴール角度"]),
    "エリア内味方": standardize(BANDS["エリア内味方（蹴った時点）"]),
    "エリア内守備側": standardize(BANDS["エリア内守備側"]),
    "レーン×弾道": standardize(lambda r: (r["kick_lane"], r["height_class"])),
    "深さ×弾道": standardize(lambda r: (
        "6m以内" if r["kick_depth_m"] <= 6 else
        "6〜11m" if r["kick_depth_m"] <= 11 else "11m超", r["height_class"])),
    "保持の始まったサード": standardize(BANDS["保持の始まったサード"]),
}

# ---- 集中度と小分母
fv = sorted((r["down_xg"] for r in F), reverse=True)
sv = [r["down_xg"] for r in S]
dates = sorted({r["date"] for r in rows})
fc = [sum(r["date"] == d for r in F) for d in dates]
N = 20000
boot = sorted(mean(random.choices(fv, k=26)) for _ in range(N))
boot_d = sorted(mean(random.choices(fv, k=26)) - mean(random.choices(sv, k=146))
                for _ in range(N))
concentration = dict(
    fast_down_xg_total=round(sum(fv), 4), fast_nonzero=sum(v > 0 for v in fv),
    slow_down_xg_total=round(sum(sv), 4), slow_nonzero=sum(v > 0 for v in sv),
    top_shares={f"上位{k}本": dict(share_pct=round(100 * sum(fv[:k]) / sum(fv), 1),
                                  per26_without=round(sum(fv[k:]) / 26, 4))
                for k in range(1, 8)},
    fast_values_sorted=fv,
    fast_mean_bootstrap95=[round(boot[int(.025 * N)], 4),
                           round(boot[int(.975 * N)], 4)],
    diff_bootstrap95=[round(boot_d[int(.025 * N)], 4),
                      round(boot_d[int(.975 * N)], 4)],
    diff_se=round(math.sqrt(st.variance(fv) / 26 + st.variance(sv) / 146), 4),
    completed_wilson95=dict(fast=wilson(7, 26), slow=wilson(24, 146)),
    xg_given_completed=dict(
        fast=dict(n=7, mean=round(mean([r["down_xg"] for r in F if r["completed"]]), 4),
                  median=round(st.median([r["down_xg"] for r in F if r["completed"]]), 4),
                  values=sorted((r["down_xg"] for r in F if r["completed"]), reverse=True)),
        slow=dict(n=24, mean=round(mean([r["down_xg"] for r in S if r["completed"]]), 4),
                  median=round(st.median([r["down_xg"] for r in S if r["completed"]]), 4))),
    leave_one_match_out={d: dict(
        fast_n=len([r for r in F if r["date"] != d]),
        fast_per=round(mean([r["down_xg"] for r in F if r["date"] != d]), 4),
        slow_per=round(mean([r["down_xg"] for r in S if r["date"] != d]), 4))
        for d in dates},
    boundary_sensitivity={
        f"保持{t}秒以内": agg([r for r in rows if r["seq_sec"] is not None
                              and r["seq_sec"] <= t])
        for t in (5, 8, 10, 12, 15, 20)} | {
        "8秒超10秒以内だけ": agg([r for r in rows if r["seq_sec"] is not None
                                  and 8 < r["seq_sec"] <= 10]),
        "ちょうど10.0秒": [dict(date=r["date"], minute=r["minute"],
                                down_xg=r["down_xg"]) for r in F
                           if r["seq_sec"] == 10]},
    per_match=dict(dates=dates, fast_counts=fc,
                   all_cross_counts=[sum(r["date"] == d for r in rows) for d in dates],
                   fast_xg=[round(sum(r["down_xg"] for r in F if r["date"] == d), 3)
                            for d in dates],
                   mean=round(mean(fc), 2), sd=round(st.stdev(fc), 2),
                   variance_over_mean=round(st.variance(fc) / mean(fc), 2)),
)

# ---- TI-01ゲートの試算（本数の跳ね方。試行の提案ではない）
gate = {}
for m in (3, 6, 10):
    lam = 26 / 9 * m
    thr = math.floor(lam / 2)
    tots = sorted(sum(random.choices(fc, k=m)) for _ in range(N))
    pois = lambda k, l: sum(math.exp(-l) * l ** i / math.factorial(i)  # noqa: E731
                            for i in range(k + 1))
    gate[f"{m}試合"] = dict(
        expected=round(lam, 1), half_threshold=thr,
        match_bootstrap_5_95=[tots[int(.05 * N)], tots[int(.95 * N)]],
        p_at_or_below_half_if_unchanged_match_bootstrap=
            round(sum(t <= thr for t in tots) / N, 3),
        p_at_or_below_70pct_if_unchanged_match_bootstrap=
            round(sum(t <= math.floor(lam * .7) for t in tots) / N, 3),
        p_at_or_below_half_if_unchanged_poisson_optimistic=round(pois(thr, lam), 3),
        p_detect_if_truly_halved_poisson=round(pois(thr, lam / 2), 3),
        p_detect_if_truly_minus30pct_poisson=round(pois(thr, lam * .7), 3))

out = dict(
    title="Q-048 速いクロス26本の記述（保持10秒以内 対 10秒超146本＋速さ不明2本）",
    definition=dict(
        source="t20-cross-conditions-f13-subs-2026-12-11.json T-20D 明細174行"
               "（ノジマ・オープンプレー・セットプレー除外・9試合）",
        fast="seq_sec（保持開始からクロスまで）<= 10秒。ちょうど10.0秒が2本",
        rest="残り148本 = 10秒超146本 + 局面なしで速さ不明2本（受け手なし・xG 0）",
        down_xg="同一局面でクロスの後の味方シュートxG合計。shot_within_5s併記",
        angle="fmlens_metrics.goal_angle_deg（蹴った座標、両ポスト±3.66m）",
        not_used="軌跡終点由来（end_*/forward_m/cand_*/land_margin）は第9節17項で不使用。"
                 "受領時点の位置は明細に無い",
        posthoc="10秒の層は多数の層を見た後の拾い上げ。区間は目安で確認の検定ではない"),
    checks=dict(rows=174, fast=26, slow=146, unknown=2,
                fast_down_xg_per=0.0779, overall_down_xg_per=0.0278,
                slow_down_xg_per=round(mean(sv), 4),
                rest148_down_xg_per=round(sum(r["down_xg"] for r in S + U) / 148, 4)),
    overall=dict(fast=agg(F), slow=agg(S), unknown=agg(U), rest148=agg(S + U)),
    continuous=continuous, cross_tabs=cross_tabs,
    standardization=standardization, concentration=concentration,
    gate_arithmetic=gate,
    fast_rows=sorted(F, key=lambda r: -r["down_xg"]),
    records=rows)
(BASE / "fast-cross-26-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("checks", "overall")},
                 ensure_ascii=False, indent=1))
print("gate", json.dumps(gate, ensure_ascii=False))

# ============================================================ 図1点
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager, patches  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, RED, GRAY, GOLD = "#1b2a4a", "#c0392b", "#9aa3ad", "#d4a017"

fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6),
                         gridspec_kw=dict(width_ratios=[1.15, 1, 1]))
fig.suptitle("速いクロス26本（保持10秒以内、その後xG/1本0.078）は幾何の言い換えか"
             "　— 10秒超146本（0.019）と同じ物差し（Q-048、9試合・オープンプレー）",
             fontsize=13, color=NAVY, weight="bold")

ax = axes[0]  # 蹴った場所。lx+ = 攻撃側の左 → 画面左へ（x反転）
ax.add_patch(patches.Rectangle((-20.16, 0), 40.32, 16.5, fill=False, ec=NAVY, lw=1.2))
ax.add_patch(patches.Rectangle((-9.16, 0), 18.32, 5.5, fill=False, ec=NAVY, lw=.8))
for x in (-20.16, -9.16, 9.16, 20.16):
    ax.axvline(x, color="#d5dbe3", lw=.8, ls="--", zorder=0)
ax.plot([-3.66, 3.66], [0, 0], color=NAVY, lw=4, solid_capstyle="butt")
ax.scatter([-r["kick_lx"] for r in S], [r["kick_depth_m"] for r in S],
           s=22, color=GRAY, alpha=.55, label="10秒超 146本")
z = [r for r in F if r["down_xg"] == 0]
ax.scatter([-r["kick_lx"] for r in z], [r["kick_depth_m"] for r in z],
           s=55, facecolors="none", edgecolors=RED, lw=1.4,
           label="速い・その後xG 0（19本）")
nz = [r for r in F if r["down_xg"] > 0]
ax.scatter([-r["kick_lx"] for r in nz], [r["kick_depth_m"] for r in nz],
           s=[120 + 900 * r["down_xg"] for r in nz], color=RED, alpha=.75,
           edgecolors=NAVY, lw=.7, label="速い・xGあり（7本、大きさ=xG）")
for r in sorted(nz, key=lambda r: -r["down_xg"])[:3]:
    ax.annotate(f"{r['down_xg']:.2f}", (-r["kick_lx"], r["kick_depth_m"]),
                fontsize=9, color=NAVY, weight="bold",
                xytext=(6, 6), textcoords="offset points")
ax.set_xlim(-36, 36); ax.set_ylim(30, -4)
ax.set_xlabel("横位置（m、画面左＝攻撃側の左。破線＝レーン境界）", fontsize=9)
ax.set_ylabel("ゴールラインからの深さ（m、ゴールは上・下ほど手前）", fontsize=9)
ax.set_title("蹴った場所：速い26本はむしろ手前・ワイド寄り\n"
             "（深さ中央値7.2m 対 4.6m、ワイド21/26本 対 108/146本）", fontsize=10.5)
from matplotlib.lines import Line2D  # noqa: E402
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=GRAY, label="10秒超 146本"),
                   Line2D([], [], marker="o", ls="", mfc="none", mec=RED, mew=1.4,
                          label="速い・その後xG 0（19本）"),
                   Line2D([], [], marker="o", ls="", color=RED, ms=10,
                          label="速い・xGあり（7本、大きさ=xG）")],
          fontsize=8.5, loc="lower center")

ax = axes[1]  # 集中度
cum = [100 * sum(fv[:k]) / sum(fv) for k in range(0, 27)]
svs = sorted(sv, reverse=True)
cum_s = [100 * sum(svs[:k]) / sum(svs) for k in range(0, 27)]
ax.plot(range(27), cum, color=RED, lw=2.4, marker="o", ms=3.5,
        label="速い26本（xG合計2.026）")
ax.plot(range(27), cum_s, color=GRAY, lw=2, label="10秒超146本（同2.812、上位26本まで）")
for k, lab in ((1, "1本で34%"), (2, "2本で57%"), (3, "3本で71%"), (7, "7本で全部")):
    ax.annotate(lab, (k, cum[k]), fontsize=9.5, color=NAVY,
                xytext=(8, -4), textcoords="offset points")
ax.set_xlabel("xGの大きい順に何本まで数えたか", fontsize=9)
ax.set_ylabel("その後xG合計の何%か", fontsize=9)
ax.set_ylim(0, 108); ax.grid(alpha=.25)
ax.set_title("0.078の中身：受け手のあった7本だけ\n上位3本を外すと残りは0.022/本", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower right")

ax = axes[2]  # 試合ごと
x = range(len(dates))
ax.bar(x, fc, color=RED, alpha=.8, label="速いクロス（本）")
ax2 = ax.twinx()
ax2.bar([i + .0 for i in x], concentration["per_match"]["fast_xg"],
        width=.38, color=GOLD, edgecolor=NAVY, lw=.6, label="その後xG")
ax.set_xticks(list(x))
ax.set_xticklabels([d[5:] for d in dates], rotation=45, fontsize=8.5)
ax.set_ylabel("速いクロス（本/試合）", fontsize=9)
ax2.set_ylabel("その後xG合計", fontsize=9)
ax.set_title("試合ごと：0〜7本（平均2.9本、ばらつきは\nポアソンの2.5倍）、xGは10-07の1試合で57%", fontsize=10.5)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=8.5, loc="upper left")
ax.grid(axis="y", alpha=.25)

fig.text(.01, .005, "その後xG＝同一局面でクロスの後の味方シュートxG合計（速い7本は全部5秒以内のシュート）。"
         "速さ不明2本（局面なし、xG 0）は図から除く。深さが負の点は座標上ゴールラインの外（速い側の0.47を含む）。",
         fontsize=8.5, color="#555555")
fig.tight_layout(rect=(0, .03, 1, .93))
fig.savefig(BASE / "fast-cross-26-2026-12-11.png", dpi=170)
print("saved json + png")
