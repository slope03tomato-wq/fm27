#!/usr/bin/env python3
"""T-10（旧U-10）相手SB能力値の結合（2026-12-11夜 Q-054、ノエル）

問い: Tomoe右ワイド受領316回（t10-upstream-2026-12-11 の主分母）について、
対面の相手左SB相当を fmlens デコーダ（Q-020）で同定し、能力値の差
（質的優位）で戻し・運び・内側進入の層が記述できるか。仮説A（相手SBの
能力差）の卒業条件「相手SB能力値との並び」の測定。決定C維持（記録と
検証のみ、設定変更の試行・採用なし）。判定・支持度は提案までで、
未解決シート・個別レポート・索引・キューは触らない。

=== 結果を見る前に固定した定義（2026-12-12 00時台、能力値×結果の表を見る前） ===
母数: 上流束と同一抽出（t10-upstream の receptions をそのまま再実行し、
  331回→セットプレー除外後316回を再現確認。受領フレームの相手配置は
  同じイベント列に平行して付け、minute/lx/ay の一致を機械検算する）。
  結果の物差しは上流束の列をそのまま使う（戻し試行／5m以上運び／
  内側進入／後ろ向き受領／15秒内喪失／クロス。定義は上流束冒頭）。

対面の同定は2定義を両方見る（どちらか一方に賭けない）:
  A 最寄り守備者: 受領フレームで Tomoe に最も近い相手フィールド選手
    （GKスロット除外。上流束の nearest_opp_m はGK込みなので、GKが
    最寄りだった回数は別に数える）。実際にその回で当たった相手だが、
    CB・DM・戻ったウイングが混ざり、「誰が最寄りか」自体が配置と
    状況で選ばれている（選択の交絡）。
  B 左SB枠（平均位置代理）: その回ピッチ上にいる相手フィールド選手の
    うち、試合平均位置（ノジマ基準）のスコア ay − 2×lx が最大の選手。
    Tomoeの右ワイドは lx<−20.16m、相手の守備側は ay が大きい側で、
    幅を2倍に重み付けするのは「深いCB」が「幅のSB」を追い越さない
    ため。重みの妥当性は結果を見る前に平均位置と名前だけで確認した
    （9試合ともDL/WBL相当の位置の選手が選ばれる。登録ポジションは
    異常レコードで壊れており、正常でも起用位置と違う例があるため
    同定には使わず、正常レコード分だけ検算として併記する）。
    公称布陣ではなく平均位置の代理である。
  異常レコード（PA>200、Q-020の門）の選手は能力値を書かず欠けとして
  数える（名前・スロットは正常なので同定自体はする）。登録ポジションも
  異常分は書かない。

能力値（生値1〜100前後、表示値=round(生値/5)。差は生値で、10=表示2段）:
  選ぶ理由を先に固定する。右ワイドで受けて運ぶ・内側へ入る・前を向く
  かは、(i) 追いつかれるか（スピード・加速）、(ii) 1対1で抜けるか
  （ドリブル対タックル、敏捷性）、(iii) 背負って保てるか（強靭さ）、
  (iv) そもそもコースを消されているか（タックル・マーキング・
  ポジショニング・予測）の4経路で能力値が効くはず、という並び。
  主指標5つ:
    速度差 = Tomoe平均(スピード,加速) − 相手平均(スピード,加速)
    ドリブル対タックル = Tomoeドリブル − 相手タックル（別項目の差で、
      生値の尺度が同じ前提の代理。水準そのものは読まず層の並びだけ読む）
    敏捷性差 / 強靭さ差（同項目の差）
    相手の守備総合 = 平均(タックル,マーキング,ポジショニング,予測)
  副: 相手CA、スピード差・加速差の単独、相手の各項目水準（明細と表）。
  Tomoeの値は試合ごとのレコードから取る（シーズン中の変動込み）。
  層: 差は絶対境界（Tomoe不利 ≤−10／拮抗 −9〜+9／Tomoe優位 ≥+10。
    表示2段以上の差を「差がある」と呼ぶ）、守備総合とCAは受領単位の
    三分位（同値の選手が固まるため件数は均等にならない。境界を明記）。
  分母30回未満の層は表に出すが判定に使わない（上流束と同じ）。

「選手の差か試合の差か」への正面の扱い（相手8チーム・9試合で、SBの
  正体はほぼ試合と1対1）:
  - 実効の単位を数える: ユニーク選手数、試合×選手の組数、能力値の
    分散のうち試合間で説明される割合（eta2）。
  - 試合単位の表（SBの名前・能力値・回数・結果率）を主材料の一つにし、
    試合平均同士の相関は n=試合数 で読む。
  - 試合内変動: 試合平均を引いた残差同士の相関＋試合内だけ能力値を
    並べ替える置換検定（最寄り守備者は試合内で選手が替わるので
    ここに情報がありうる。ただし「誰が最寄りか」の選択は残る。
    左SB枠は試合内変動がほぼ交代だけのはずで、そのこと自体を数字で示す）。
  - 感度: 試合を1つずつ抜いた相関と層別率の幅（LOMO）、ベレーザ2試合
    除外、最寄り10m以内の回だけ（実際に当たっている回）。
  - 相関は Spearman（能力値×0/1結果）。p値は置換のものだけ出し、
    316回を独立とみなす検定はしない。
  - 文脈の点検: 層ごとの受領サード・最寄り距離・向きの偏り（能力値の
    層が状況の層の言い換えになっていないか）。

出力: t10-opponent-sb-2026-12-11.json（行明細316回＋全表）＋図1点。
"""
import collections, importlib.util, json, math, pathlib, random, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402
from fmlens_metadata import latest_metadata  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "t10_upstream", BASE / "t10-upstream-2026-12-11.py")
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)
D = U.D
rate, med = U.rate, U.med

ATTRS = {  # 表示名 -> fmlens生値キー
    "スピード": "Pace", "加速": "Acceleration", "敏捷性": "Agility",
    "強靭さ": "Strength", "タックル": "Tackling", "マーキング": "Marking",
    "ポジショニング": "Positioning", "予測": "Anticipation",
    "ドリブル": "Dribbling", "テクニック": "Technique",
    "ファーストタッチ": "First Touch", "スタミナ": "Stamina",
    "運動量": "Work Rate", "バランス": "Balance"}
OUTCOMES = [("return_attempt", "戻し試行"), ("carry_ge5", "5m以上運び"),
            ("inner_entry", "内側進入"), ("back_facing", "後ろ向き受領"),
            ("loss15", "15秒内喪失"), ("cross", "クロス")]


def flat_attrs(p):
    out = {}
    for g in ("technical", "mental", "physical"):
        out.update((p.get("attributes") or {}).get(g) or {})
    return out


def player_info(p):
    """異常レコード（PA>200）は能力値・登録ポジションを書かない。"""
    if p is None:
        return dict(name=None, anomalous=None, attrs=None, ca=None)
    prof = p.get("profile") or {}
    anom = (prof.get("potentialAbility") or 0) > 200
    raw = flat_attrs(p)
    return dict(
        name=p["displayName"], uid=p.get("uid"), shirt=p.get("shirtNumber"),
        anomalous=anom,
        registered_position=None if anom else p.get("position"),
        ca=None if anom else prof.get("currentAbility"),
        attrs=None if anom else {ja: raw.get(en) for ja, en in ATTRS.items()})


def avg_positions(ctx):
    acc = collections.defaultdict(lambda: [0.0, 0.0, 0, None, None])
    for f in ctx["frames"]:
        for pid, v in f["_pos"].items():
            a = acc[pid]; a[0] += v[0]; a[1] += v[1]; a[2] += 1
            a[3], a[4] = v[2], v[4]
    return {pid: dict(lx=a[0]/a[2], ay=a[1]/a[2], frames=a[2], team=a[3],
                      slot=a[4]) for pid, a in acc.items()}


def opponent_snapshots(ctx):
    """上流 receptions（ノジマ側）と同一フィルタ・同一順序で相手配置を付ける。"""
    team, frames = ctx["nojima"], ctx["frames"]
    gk = M.frame_gk_slot(ctx["opp"]); avg = avg_positions(ctx)
    out = []
    for r in ctx["rows"]:
        if r["team"] != team:
            continue
        if not (r["type"] == 7 and not (r["flags"] & M.THROW_BIT)
                and r["elx"] < -20.16 and r["receiver"].endswith("Tomoe")):
            continue
        si = ctx["by_tick"].get(r["comp"], r["frame_idx"]); sf = frames[si]
        recv = sf["_pos"].get(r["rid"])
        base = (recv[0], recv[1]) if recv else (r["elx"], r["eay"])
        opps = [dict(pid=pid, lx=round(v[0], 2), ay=round(v[1], 2), slot=v[4],
                     dist=round(math.hypot(v[0]-base[0], v[1]-base[1]), 2))
                for pid, v in sf["_pos"].items() if v[2] != team]
        field = [o for o in opps if o["slot"] != gk]
        nearest_all = min(opps, key=lambda o: o["dist"]) if opps else None
        nearest = min(field, key=lambda o: o["dist"]) if field else None
        slot = max(field, key=lambda o: avg[o["pid"]]["ay"] - 2*avg[o["pid"]]["lx"],
                   default=None)
        out.append(dict(minute=round(sf["displayTick"]/240, 1),
                        lx=round(r["elx"], 2), ay=round(r["eay"], 2),
                        rid=r["rid"], nearest=nearest, slot=slot,
                        gk_was_nearest=bool(nearest_all and nearest_all["slot"] == gk),
                        avg={str(o["pid"]): {k: round(avg[o["pid"]][k], 2)
                                             for k in ("lx", "ay")}
                             for o in (nearest, slot) if o}))
    return out


def indicators(tom, opp):
    """主指標5つ＋副。どちらかの能力値が欠ければ全て None。"""
    if not tom or not opp or tom["attrs"] is None or opp["attrs"] is None:
        return {k: None for k in ("速度差", "スピード差", "加速差",
                                  "ドリブル対タックル", "敏捷性差", "強靭さ差",
                                  "相手守備総合", "相手CA")}
    t, o = tom["attrs"], opp["attrs"]
    return dict(
        速度差=round((t["スピード"]+t["加速"])/2 - (o["スピード"]+o["加速"])/2, 1),
        スピード差=t["スピード"]-o["スピード"], 加速差=t["加速"]-o["加速"],
        ドリブル対タックル=t["ドリブル"]-o["タックル"],
        敏捷性差=t["敏捷性"]-o["敏捷性"], 強靭さ差=t["強靭さ"]-o["強靭さ"],
        相手守備総合=round(statistics.mean(
            o[k] for k in ("タックル", "マーキング", "ポジショニング", "予測")), 1),
        相手CA=opp["ca"])


MAIN_IND = ["速度差", "ドリブル対タックル", "敏捷性差", "強靭さ差", "相手守備総合"]
DIFF_IND = ["速度差", "スピード差", "加速差", "ドリブル対タックル", "敏捷性差", "強靭さ差"]


def outcome_block(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, judgeable=n >= 30,
                **{ja: rate(sum(bool(r[k]) for r in rs), n) for k, ja in OUTCOMES},
                受領サード=dict(collections.Counter(r["third"] for r in rs)),
                最寄り距離中央値m=med([r["nearest_opp_m"] for r in rs]),
                受領ay中央値m=med([r["ay"] for r in rs]))


def diff_band(v):
    return "Tomoe不利（≤−10）" if v <= -10 else "Tomoe優位（≥+10）" if v >= 10 else "拮抗（−9〜+9）"


def strata_for(rs, defn, ind):
    ok = [r for r in rs if r[defn]["indicators"][ind] is not None]
    if ind in DIFF_IND:
        order = ["Tomoe不利（≤−10）", "拮抗（−9〜+9）", "Tomoe優位（≥+10）"]
        key = lambda r: diff_band(r[defn]["indicators"][ind])  # noqa: E731
        cuts = "絶対境界 ±10（生値、表示2段）"
    else:
        vs = sorted(r[defn]["indicators"][ind] for r in ok)
        c1, c2 = vs[len(vs)//3], vs[2*len(vs)//3]
        order = [f"低（<{c1}）", f"中（{c1}〜{c2}未満）", f"高（≥{c2}）"] \
            if c1 < c2 else [f"低（<{c1}）", f"高（≥{c1}）"]
        def key(r, c1=c1, c2=c2, order=order):
            v = r[defn]["indicators"][ind]
            return order[0] if v < c1 else order[-1] if v >= c2 else order[1]
        cuts = f"受領単位の三分位 境界 {c1} / {c2}（同値が固まるため件数は不均等）"
    def layer(g):
        b = outcome_block(g)
        b["選手内訳"] = dict(collections.Counter(
            r[defn]["player"]["name"] for r in g).most_common())
        b["登録ポジション内訳"] = dict(collections.Counter(
            r[defn]["player"]["registered_position"] for r in g))
        b["試合内訳"] = dict(sorted(collections.Counter(
            r["date"] for r in g).items()))
        b["最寄りが左SB枠本人n"] = sum(r["nearest_is_slot"] for r in g)
        return b
    return dict(indicator=ind, cuts=cuts, n_with_attrs=len(ok),
                n_missing=len(rs)-len(ok),
                layers={k: layer([r for r in ok if key(r) == k])
                        for k in order if any(key(r) == k for r in ok)})


def ranks(vs):
    order = sorted(range(len(vs)), key=lambda i: vs[i]); out = [0.0]*len(vs); i = 0
    while i < len(order):
        j = i
        while j+1 < len(order) and vs[order[j+1]] == vs[order[i]]:
            j += 1
        for k in range(i, j+1):
            out[order[k]] = (i+j)/2 + 1
        i = j+1
    return out


def corr(xs, ys):
    if len(xs) < 3:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sx = math.sqrt(sum((x-mx)**2 for x in xs)); sy = math.sqrt(sum((y-my)**2 for y in ys))
    if not sx or not sy:
        return None
    return round(sum((x-mx)*(y-my) for x, y in zip(xs, ys))/(sx*sy), 3)


def spearman(xs, ys):
    return corr(ranks(xs), ranks(ys)) if len(xs) >= 3 else None


def eta2(rs, defn, ind):
    ok = [(r["date"], r[defn]["indicators"][ind]) for r in rs
          if r[defn]["indicators"][ind] is not None]
    if not ok:
        return None
    grand = statistics.mean(v for _, v in ok)
    tot = sum((v-grand)**2 for _, v in ok)
    if not tot:
        return None
    by = collections.defaultdict(list)
    for d, v in ok:
        by[d].append(v)
    return round(sum(len(vs)*(statistics.mean(vs)-grand)**2
                     for vs in by.values())/tot, 3)


def within_match(rs, defn, ind, out_key, nperm=2000, seed=20261211):
    """試合平均を引いた残差相関＋試合内並べ替えの置換p（両側）。"""
    by = collections.defaultdict(list)
    for r in rs:
        v = r[defn]["indicators"][ind]
        if v is not None:
            by[r["date"]].append((v, float(bool(r[out_key]))))
    # 試合内で並べ替えても群平均と分母は不変なので、残差化した値の
    # 内積だけで置換分布が作れる（元の定義と同値の高速化）
    groups = []
    for g in by.values():
        if len(g) < 2:
            continue
        mx = statistics.mean(a for a, _ in g); my = statistics.mean(b for _, b in g)
        groups.append(([a-mx for a, _ in g], [b-my for _, b in g]))
    xs = [x for g, _ in groups for x in g]; ys = [y for _, g in groups for y in g]
    obs, n = corr(xs, ys), len(xs)
    if obs is None:
        return dict(n=n, residual_corr=None, note="試合内変動なし等で計算不可")
    denom = math.sqrt(sum(x*x for x in xs) * sum(y*y for y in ys))
    obs = sum(x*y for x, y in zip(xs, ys)) / denom  # 丸め前の値で比較し、報告時に丸める
    rng = random.Random(seed); hits = 0
    for _ in range(nperm):
        s = 0.0
        for gx, gy in groups:
            vs = gx[:]; rng.shuffle(vs)
            s += sum(a*b for a, b in zip(vs, gy))
        if abs(s/denom) >= abs(obs) - 1e-12:
            hits += 1
    varying = {d: len({a for a, _ in g}) for d, g in sorted(by.items())}
    return dict(n=n, residual_corr=round(obs, 3),
                permutation_p=round((hits+1)/(nperm+1), 3),
                matches_used=len([g for g in by.values() if len(g) >= 2]),
                distinct_values_per_match=varying)


def association(rs, defn, ind):
    ok = [r for r in rs if r[defn]["indicators"][ind] is not None]
    dates = sorted({r["date"] for r in ok})
    out = dict(indicator=ind, n=len(ok), eta2_by_match=eta2(rs, defn, ind),
               value_range=[min(r[defn]["indicators"][ind] for r in ok),
                            max(r[defn]["indicators"][ind] for r in ok)] if ok else None,
               outcomes={})
    for k, ja in OUTCOMES:
        xs = [r[defn]["indicators"][ind] for r in ok]
        ys = [float(bool(r[k])) for r in ok]
        lomo = {}
        for d in dates:
            sub = [r for r in ok if r["date"] != d]
            lomo[d] = spearman([r[defn]["indicators"][ind] for r in sub],
                               [float(bool(r[k])) for r in sub])
        vals = [v for v in lomo.values() if v is not None]
        nb = [r for r in ok if not r["beleza"]]
        means = [(statistics.mean(r[defn]["indicators"][ind] for r in ok if r["date"] == d),
                  statistics.mean(float(bool(r[k])) for r in ok if r["date"] == d))
                 for d in dates]
        out["outcomes"][ja] = dict(
            spearman_all=spearman(xs, ys),
            lomo_range=[min(vals), max(vals)] if vals else None, lomo=lomo,
            spearman_excl_beleza=spearman(
                [r[defn]["indicators"][ind] for r in nb],
                [float(bool(r[k])) for r in nb]),
            between_match=dict(n_matches=len(means),
                               corr_of_means=corr([a for a, _ in means],
                                                  [b for _, b in means])),
            within_match=within_match(rs, defn, ind, k))
    return out


def match_table(rs):
    out = []
    for d in sorted({r["date"] for r in rs}):
        g = [r for r in rs if r["date"] == d]
        def who(defn):
            c = collections.Counter()
            info = {}
            for r in g:
                p = r[defn]["player"]; c[p["name"]] += 1; info[p["name"]] = r[defn]
            return [dict(name=n, n=k, anomalous=info[n]["player"]["anomalous"],
                         registered_position=info[n]["player"]["registered_position"],
                         ca=info[n]["player"]["ca"], attrs=info[n]["player"]["attrs"],
                         indicators=info[n]["indicators"],
                         dist_median_m=med([r[defn]["dist_m"] for r in g
                                            if r[defn]["player"]["name"] == n]))
                    for n, k in c.most_common()]
        out.append(dict(date=d, opponent=g[0]["opponent"], beleza=g[0]["beleza"],
                        n=len(g), outcomes=outcome_block(g),
                        tomoe_attrs=g[0]["tomoe"]["attrs"], tomoe_ca=g[0]["tomoe"]["ca"],
                        slot_players=who("slot"), nearest_players=who("nearest"),
                        nearest_is_slot_n=sum(r["nearest_is_slot"] for r in g)))
    return out


def figure(rs, tables, matches_tbl):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
            break
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.8),
                             gridspec_kw=dict(width_ratios=[1.15, 1.0]))
    ax = axes[0]
    rows = []
    for defn, dlab in (("nearest", "最寄り"), ("slot", "左SB枠")):
        for ind in MAIN_IND:
            t = tables[defn][ind]
            for k, b in t["layers"].items():
                rows.append((f"{dlab}・{ind}: {k}（{b['n']}回）",
                             b["戻し試行"]["pct"], b["5m以上運び"]["pct"],
                             b["内側進入"]["pct"], b["judgeable"]))
    y = range(len(rows))
    for off, idx, col, lab in ((.27, 1, "#b0483e", "戻し試行%"),
                               (0, 2, "#2456a6", "5m以上運び%"),
                               (-.27, 3, "#3e7d4e", "内側進入%")):
        ax.barh([i+off for i in y], [r[idx] or 0 for r in rows], height=.25,
                color=col, label=lab,
                alpha=1)
        for i, r in enumerate(rows):
            if r[idx] is not None:
                ax.text(r[idx]+1, i+off, f"{r[idx]}", va="center", fontsize=7,
                        color="#222222" if r[4] else "#999999")
    ax.set_yticks(list(y), [r[0] for r in rows], fontsize=7.5); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("%（灰色の数字=分母30回未満、判定に使わない）", fontsize=8.5)
    ax.set_title("能力値の層別の結果（2定義×主指標5つ）", fontsize=11, loc="left")
    ax.legend(fontsize=8.5, frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    ax = axes[1]
    missing = []
    for m in matches_tbl:
        g = [r for r in rs if r["date"] == m["date"]
             and r["slot"]["indicators"]["相手守備総合"] is not None]
        short = m["date"][5:] + " " + m["opponent"][:6]
        if not g:
            missing.append(short + f"（{m['n']}回・能力値欠け）"); continue
        x = statistics.mean(r["slot"]["indicators"]["相手守備総合"] for r in g)
        for k, col, mk in (("戻し試行", "#b0483e", "o"), ("5m以上運び", "#2456a6", "^")):
            ax.scatter([x], [m["outcomes"][k]["pct"]], s=55, c=col, marker=mk)
        ax.annotate(f"{short} {m['n']}回", (x, m["outcomes"]["5m以上運び"]["pct"]),
                    fontsize=7.5, xytext=(3, 4), textcoords="offset points")
    ax.scatter([], [], c="#b0483e", marker="o", label="戻し試行%")
    ax.scatter([], [], c="#2456a6", marker="^", label="5m以上運び%")
    ax.set_xlabel("左SB枠の守備総合（生値、試合平均）", fontsize=9)
    ax.set_ylabel("試合の結果率 %", fontsize=9)
    ax.set_title("試合単位で見る（1点=1試合）", fontsize=11, loc="left")
    ax.legend(fontsize=8.5, frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    if missing:
        ax.set_xlabel(ax.get_xlabel() + "\n図に無い試合: " + " / ".join(missing),
                      fontsize=8.5)
    fig.suptitle(f"T-10（旧U-10）相手SB能力値: Tomoe右ワイド受領{len(rs)}回"
                 "（セットプレー除外後、9試合・相手8チーム）",
                 fontsize=12, x=.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.savefig(BASE / "t10-opponent-sb-2026-12-11.png", dpi=180)
    plt.close(fig)


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name, rows = {}, []
    for m in ordered:
        ctx = D.extract(m, id2name)
        base = U.receptions(ctx, ctx["nojima"], id2name,
                            lambda r, g: r["receiver"].endswith("Tomoe"))
        snaps = opponent_snapshots(ctx)
        assert len(base) == len(snaps), (m["date"], len(base), len(snaps))
        meta = latest_metadata(m["path"])
        players = {p["playerId"]: p for p in meta["players"]}
        for r, s in zip(base, snaps):
            assert (r["minute"], r["lx"], r["ay"]) == (s["minute"], s["lx"], s["ay"]), (r, s)
            tom = player_info(players.get(s["rid"]))
            rec = dict(r)
            rec["back_facing"] = r["facing"] == "後ろ向き"
            rec["cross"] = r["next_action"] == "クロス"
            rec["tomoe"] = tom
            rec["gk_was_nearest"] = s["gk_was_nearest"]
            for defn in ("nearest", "slot"):
                o = s[defn]
                info = player_info(players.get(o["pid"])) if o else player_info(None)
                rec[defn] = dict(
                    pid=o["pid"] if o else None, dist_m=o["dist"] if o else None,
                    lx=o["lx"] if o else None, ay=o["ay"] if o else None,
                    match_avg=s["avg"].get(str(o["pid"])) if o else None,
                    player=info, indicators=indicators(tom, info))
            rec["nearest_is_slot"] = bool(s["nearest"] and s["slot"]
                                          and s["nearest"]["pid"] == s["slot"]["pid"])
            rows.append(rec)
        print(m["date"], len(base), "累計", len(rows), flush=True)
        del ctx
    main_rs = [r for r in rows if not r["in_setpiece_interval"]]
    assert len(rows) == 331 and len(main_rs) == 316, (len(rows), len(main_rs))
    upstream = json.loads((BASE / "t10-upstream-2026-12-11.json").read_text())
    check = dict(
        n_331=len(rows), n_316=len(main_rs),
        return_attempt=sum(r["return_attempt"] for r in main_rs),
        carry_ge5=sum(r["carry_ge5"] for r in main_rs),
        inner_entry=sum(r["inner_entry"] for r in main_rs),
        upstream_overall_n=upstream["overall"]["n"])
    assert check["return_attempt"] == upstream["overall"]["return_attempt"]["k"]
    assert check["carry_ge5"] == upstream["overall"]["carry_ge5"]["k"]
    assert check["inner_entry"] == upstream["overall"]["inner_entry"]["k"]

    ident = {}
    for defn in ("nearest", "slot"):
        named = [r for r in main_rs if r[defn]["player"]["name"]]
        with_attrs = [r for r in main_rs if r[defn]["player"]["attrs"] is not None]
        anom = collections.Counter(r[defn]["player"]["name"] for r in main_rs
                                   if r[defn]["player"]["anomalous"])
        ident[defn] = dict(
            identified_n=len(named), of=len(main_rs),
            with_attrs_n=len(with_attrs), anomalous_n=sum(anom.values()),
            anomalous_players=dict(anom),
            unique_players=len({r[defn]["player"]["name"] for r in named}),
            unique_match_player=len({(r["date"], r[defn]["player"]["name"])
                                     for r in named}),
            registered_positions=dict(collections.Counter(
                r[defn]["player"]["registered_position"] for r in with_attrs)),
            dist_median_m=med([r[defn]["dist_m"] for r in main_rs]),
            players=dict(collections.Counter(
                r[defn]["player"]["name"] for r in named).most_common()))
    ident["nearest_is_slot_n"] = sum(r["nearest_is_slot"] for r in main_rs)
    ident["gk_was_nearest_n"] = sum(r["gk_was_nearest"] for r in main_rs)

    tables = {defn: {ind: strata_for(main_rs, defn, ind)
                     for ind in MAIN_IND + ["スピード差", "加速差", "相手CA"]}
              for defn in ("nearest", "slot")}
    assoc = {defn: {ind: association(main_rs, defn, ind) for ind in MAIN_IND}
             for defn in ("nearest", "slot")}
    near10 = [r for r in main_rs if (r["nearest"]["dist_m"] or 99) <= 10]
    sens = dict(
        nearest_within10m=dict(
            n=len(near10),
            strata={ind: strata_for(near10, "nearest", ind) for ind in MAIN_IND},
            association={ind: association(near10, "nearest", ind)
                         for ind in MAIN_IND}),
        excl_beleza=dict(
            n=sum(not r["beleza"] for r in main_rs),
            strata={defn: {ind: strata_for([r for r in main_rs if not r["beleza"]],
                                           defn, ind) for ind in MAIN_IND}
                    for defn in ("nearest", "slot")}))
    mt = match_table(main_rs)
    tomoe_by_match = {m["date"]: dict(attrs=m["tomoe_attrs"], ca=m["tomoe_ca"])
                      for m in mt}
    out = dict(
        scope=dict(matches=len(matches), dates=sorted(m["date"] for m in matches),
                   main_n=len(main_rs), reproduction=check,
                   definitions=dict(
                       nearest="受領フレームで最も近い相手フィールド選手（GKスロット除外）",
                       slot="ピッチ上の相手フィールド選手のうち試合平均位置スコア ay−2lx 最大（ノジマ基準、平均位置代理）",
                       anomaly_gate="PA>200 は能力値・登録ポジションを書かず欠け",
                       diff_bands="生値 ≤−10／−9〜+9／≥+10（10=表示2段）",
                       level_bands="守備総合・CAは受領単位の三分位")),
        identification=ident, overall=outcome_block(main_rs),
        # 欠けが無作為でないかの点検（主集計の後に必要になって足した。
        # 異常レコードの2試合に結果が偏っていないかを見る）
        missingness={defn: dict(
            with_attrs=outcome_block([r for r in main_rs
                                      if r[defn]["player"]["attrs"]]),
            missing=outcome_block([r for r in main_rs
                                   if not r[defn]["player"]["attrs"]]),
            missing_matches=sorted({r["date"] for r in main_rs
                                    if not r[defn]["player"]["attrs"]}))
            for defn in ("nearest", "slot")},
        tomoe_by_match=tomoe_by_match, match_table=mt,
        strata=tables, association=assoc, sensitivity=sens, detail=main_rs)
    (BASE / "t10-opponent-sb-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    figure(main_rs, tables, mt)
    print("IDENT", json.dumps(ident, ensure_ascii=False))
    print("TOMOE", json.dumps(tomoe_by_match, ensure_ascii=False))
    for m in mt:
        print("MATCH", m["date"], m["opponent"][:14], m["n"],
              {k: m["outcomes"][k]["pct"] for k in ("戻し試行", "5m以上運び", "内側進入", "後ろ向き受領")},
              "slot", [(p["name"], p["n"], p["anomalous"], p["indicators"]) for p in m["slot_players"]],
              "near=slot", m["nearest_is_slot_n"])
    for defn in ("nearest", "slot"):
        for ind in MAIN_IND + ["相手CA"]:
            t = tables[defn][ind]
            print("STRATA", defn, ind, t["cuts"], "欠け", t["n_missing"],
                  {k: (b["n"], b["戻し試行"]["pct"], b["5m以上運び"]["pct"],
                       b["内側進入"]["pct"], b["後ろ向き受領"]["pct"], b["15秒内喪失"]["pct"])
                   for k, b in t["layers"].items()})
        for ind in MAIN_IND:
            a = assoc[defn][ind]
            print("ASSOC", defn, ind, "n", a["n"], "eta2", a["eta2_by_match"],
                  "range", a["value_range"],
                  {k: (v["spearman_all"], v["lomo_range"], v["spearman_excl_beleza"],
                       v["between_match"]["corr_of_means"],
                       v["within_match"].get("residual_corr"),
                       v["within_match"].get("permutation_p"))
                   for k, v in a["outcomes"].items()
                   if k in ("戻し試行", "5m以上運び", "内側進入", "後ろ向き受領")})


if __name__ == "__main__":
    main()
