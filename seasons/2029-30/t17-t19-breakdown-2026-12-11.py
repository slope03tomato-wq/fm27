#!/usr/bin/env python3
"""Q-006 T-17+T-19 内訳測定 (2026-12-11夜). 判定・卒業はしない。

定義・分母 (事前固定、FORMAT.md第9節 2026-12-11固定 1/4/6/7/12/18項):
- 唯一の入力は minute-bins-canonical-2026-12-11.json (Q-009共通基盤、9試合856区間)。
  fmlens からの再抽出はしない。区間=試合時計1分、出場=区間フレームの半数以上、
  スコア=区間開始時、完了パス=種別7・スローイン除外、試行=種別7/8/10/11・スローイン除外、
  シュート=種別1〜5、xG=シュート単位帰属(第9節1)、セットプレー振り分け=第9節4除外区間方式、
  前進パス=完了で縦の前進10m以上(旧定義・軌跡終点基準。基盤の列のまま)、
  ファイナルサード受領=攻撃方向基準(第9節18)。
- 集合: A=Hazekawa不在かつSasai出場 189区間 / B=両名出場 638区間 (T-17の旧母数のまま、第9節7)。
  K=Kiryu出場 177区間 (T-19)。両方不在29区間はT-17比較の外 (Kの内訳では明示して分ける)。
- 分の2系統: 母数到達判定は約束どおり区間数 (不在189/300、Kiryu177区間・フレーム積算170.6分/300)。
  率は実長 actual_minutes_frame_dt 分母を主、区間数分母を併記する。この固定自体が06:00束の
  承認件なので両方をJSONに残す。区間は等長でない (45〜48分の26区間が約2分ぶん、全てB側)。
- セットプレー: パスの量の主比較は旧母数(込み)で再現を保ち、オープンプレー/セットプレー内訳を
  併記する。xGはオープンプレーを主、込みを併記 (T-17卒業条件「セットプレー除外後を主」の先取り
  ではなく内訳の提示)。
- 分解: 完了パス/90 の差 (B-A) を3通りに分ける。いずれも対称形 (Bennet: 変化量 x 相手の両集合平均)
  で残差なし。(i) 受け手別: チーム率 = sum(出場時間の割合 x 出場中受領率)。片側にしか出ていない
  選手 (出場5分未満の側) は編成分に全額入れる。(ii) 試行数/90 x 完了率。(iii) 保持分/90 x 保持1分
  あたり完了パス (保持=持ち越し表示フレーム/240。第9節12の留保つき補助)。
- 標準化: Aの実長構成を重みにする直接標準化。Bに区間の無いセルは重みを落として被覆率を明記し、
  推測で埋めない。要因は1つずつ + スコアx15分帯の同時 (被覆が足りる範囲のみ)。
- 基盤に無いものは測らない: 受領のレーン (中央/ハーフスペース/ワイド) とディフェンシブ/ミドル
  サードの区別は基盤の列に無く (あるのはファイナルサード受領か否か)、再抽出禁止のため今回は
  ファイナルサード対それ以外まで。列追加は承認件として提案する。
- 時間は90分制。決定C維持。同じ区間をT-17とT-19の独立した根拠にしない。
"""
import json, collections, pathlib
HERE = pathlib.Path(__file__).parent
D = json.load(open(HERE / "minute-bins-canonical-2026-12-11.json"))
R = D["rows"]; PIDS = {k: str(v) for k, v in D["player_ids"].items()}
NAMES = {}
for r in R:
    for p, n in zip(r["on_nojima_pids"], r["on_nojima_names"]):
        NAMES[str(p)] = n or f"未同定(pid{p})"

A = [r for r in R if r["sasai_on"] and not r["hazekawa_on"]]
B = [r for r in R if r["sasai_on"] and r["hazekawa_on"]]
K = [r for r in R if r["kiryu_on"]]
assert (len(A), len(B), len(K), len(R)) == (189, 638, 177, 856)

def mins(S): return sum(r["actual_minutes_frame_dt"] for r in S)
def s(S, k): return sum(r[k] for r in S)
def r90(x, m): return round(x / m * 90, 3) if m else None

def summary(S):
    m, n = mins(S), len(S)
    p, att = s(S, "nojima_passes_completed"), s(S, "nojima_pass_attempts")
    poss = s(S, "possession_frames_carried_nojima") / 240
    opposs = s(S, "possession_frames_carried_opp") / 240
    prog = sum(c["progressive_gain10"] for r in S for c in r["nojima_player_counts"].values())
    ft = s(S, "nojima_final_third_receptions")
    return dict(bins=n, actual_minutes=round(m, 2),
        passes=p, passes_per90_actual=r90(p, m), passes_per90_bins=r90(p, n),
        passes_open=s(S,"nojima_passes_open"), passes_open_per90=r90(s(S,"nojima_passes_open"), m),
        passes_setpiece=s(S,"nojima_passes_setpiece"), passes_setpiece_per90=r90(s(S,"nojima_passes_setpiece"), m),
        attempts=att, attempts_per90=r90(att, m), completion_pct=round(p/att*100,2) if att else None,
        incomplete=att-p, incomplete_per90=r90(att-p, m),
        final_third_receptions=ft, ft_per90=r90(ft, m), ft_share_of_passes_pct=round(ft/p*100,2) if p else None,
        non_ft_receptions=p-ft, non_ft_per90=r90(p-ft, m),
        progressive_gain10=prog, progressive_per90=r90(prog, m),
        progressive_share_of_passes_pct=round(prog/p*100,2) if p else None,
        crosses=s(S,"nojima_crosses"), crosses_per90=r90(s(S,"nojima_crosses"), m),
        possession_minutes_carried=round(poss,2), possession_share_carried_pct=round(poss/(poss+opposs)*100,2),
        passes_per_possession_minute=round(p/poss,3) if poss else None,
        attempts_per_possession_minute=round(att/poss,3) if poss else None,
        opp_passes_per90=r90(s(S,"opp_passes_completed"), m), opp_passes=s(S,"opp_passes_completed"),
        shots=s(S,"nojima_shots"), shots_open=s(S,"nojima_shots_open"), shots_setpiece=s(S,"nojima_shots_setpiece"),
        xg=round(s(S,"nojima_xg"),3), xg_open=round(s(S,"nojima_xg_open"),3), xg_setpiece=round(s(S,"nojima_xg_setpiece"),3),
        xg_per90=r90(s(S,"nojima_xg"), m), xg_open_per90=r90(s(S,"nojima_xg_open"), m),
        xg_setpiece_per90=r90(s(S,"nojima_xg_setpiece"), m),
        shots_open_per90=r90(s(S,"nojima_shots_open"), m),
        xg_per_open_shot=round(s(S,"nojima_xg_open")/s(S,"nojima_shots_open"),3) if s(S,"nojima_shots_open") else None,
        opp_xg_open=round(s(S,"opp_xg_open"),3), opp_xg_open_per90=r90(s(S,"opp_xg_open"), m),
        mean_minute=round(sum(r["minute"] for r in S)/n,1) if n else None,
        mean_own_sub_entries_before=round(sum(r["subs_own"]["entries_made_before_bin"] for r in S)/n,2) if n else None,
        mean_opp_sub_entries_before=round(sum(r["subs_opp"]["entries_made_before_bin"] for r in S)/n,2) if n else None)

out = {"title":"T-17+T-19 内訳 (Q-006, 2026-12-11夜)。判定なし",
 "input":"minute-bins-canonical-2026-12-11.json (856区間)",
 "denominators":{"A_bins":189,"B_bins":638,"K_bins":177,
   "A_actual":round(mins(A),2),"B_actual":round(mins(B),2),"K_actual":round(mins(K),2),
   "arrival":"不在189/300区間、Kiryu177区間・フレーム積算170.6分/300。未達のため判定しない"},
 "summary":{"A_absent":summary(A),"B_both":summary(B),"K_kiryu":summary(K)}}

# --- 分解 (Bennet対称形) ---
def bennet(xA,yA,xB,yB):
    return {"x_effect":round((xB-xA)*(yA+yB)/2,2), "y_effect":round((yB-yA)*(xA+xB)/2,2),
            "total":round(xB*yB-xA*yA,2)}
mA,mB = mins(A),mins(B)
attA,attB = s(A,"nojima_pass_attempts"),s(B,"nojima_pass_attempts")
pA,pB = s(A,"nojima_passes_completed"),s(B,"nojima_passes_completed")
out["decomposition_attempts_x_completion"] = dict(
  note="x=試行/90, y=完了率。差はB-A (本/90)",
  attempts_per90=[r90(attA,mA),r90(attB,mB)], completion=[round(pA/attA,4),round(pB/attB,4)],
  **bennet(attA/mA*90,pA/attA,attB/mB*90,pB/attB))
possA,possB = s(A,"possession_frames_carried_nojima")/240, s(B,"possession_frames_carried_nojima")/240
out["decomposition_possession_x_density"] = dict(
  note="x=保持分/90 (持ち越し表示、第9節12の留保つき補助), y=保持1分あたり完了パス",
  possession_minutes_per90=[r90(possA,mA),r90(possB,mB)],
  passes_per_possession_minute=[round(pA/possA,3),round(pB/possB,3)],
  **bennet(possA/mA*90,pA/possA,possB/mB*90,pB/possB))

def player_agg(S):
    c=collections.defaultdict(collections.Counter); e=collections.Counter(); b=collections.Counter()
    for r in S:
        for p,v in r["nojima_player_counts"].items(): c[p].update(v)
        for p,v in r["frame_dt_minutes_nojima"].items(): e[p]+=v
        for p in r["on_nojima_pids"]: b[str(p)]+=1
    return c,e,b
cA,eA,bA = player_agg(A); cB,eB,bB = player_agg(B)
rows=[]; comp_tot=within_tot=0.0
for p in sorted(set(cA)|set(cB)):
    sA_,sB_ = eA[p]/mA, eB[p]/mB
    rA_ = cA[p]["receptions"]/eA[p]*90 if eA[p]>=5 else None
    rB_ = cB[p]["receptions"]/eB[p]*90 if eB[p]>=5 else None
    if rA_ is None or rB_ is None:
        comp = cB[p]["receptions"]/mB*90 - cA[p]["receptions"]/mA*90; within=0.0; kind="片側のみ(編成に全額)"
    else:
        comp=(sB_-sA_)*(rA_+rB_)/2; within=(rB_-rA_)*(sA_+sB_)/2; kind="両側"
    comp_tot+=comp; within_tot+=within
    rows.append(dict(pid=p,name=NAMES.get(p,p),kind=kind,
      exposure_minutes_A=round(eA[p],1),exposure_minutes_B=round(eB[p],1),
      exposure_share_A_pct=round(sA_*100,1),exposure_share_B_pct=round(sB_*100,1),
      bins_A=bA[p],bins_B=bB[p],
      receptions_A=cA[p]["receptions"],receptions_B=cB[p]["receptions"],
      receptions_per90_on_A=round(rA_,1) if rA_ else None, receptions_per90_on_B=round(rB_,1) if rB_ else None,
      ft_A=cA[p]["final_third_receptions"],ft_B=cB[p]["final_third_receptions"],
      progressive_by_A=cA[p]["progressive_gain10"],progressive_by_B=cB[p]["progressive_gain10"],
      passes_completed_by_A=cA[p]["passes_completed_by"],passes_completed_by_B=cB[p]["passes_completed_by"],
      unconditional_diff_B_minus_A=round(cB[p]["receptions"]/mB*90-cA[p]["receptions"]/mA*90,1),
      composition_effect=round(comp,1), within_player_effect=round(within,1)))
rows.sort(key=lambda x:-(x["composition_effect"]+x["within_player_effect"]))
_sens={}
for _ref in ("A_rates","B_rates"):
    _c=_w=0.0
    for p in set(cA)|set(cB):
        sA_,sB_=eA[p]/mA,eB[p]/mB
        rA_=cA[p]["receptions"]/eA[p]*90 if eA[p]>=5 else None
        rB_=cB[p]["receptions"]/eB[p]*90 if eB[p]>=5 else None
        if rA_ is None or rB_ is None:
            _c+=cB[p]["receptions"]/mB*90-cA[p]["receptions"]/mA*90; continue
        if _ref=="B_rates": _c+=(sB_-sA_)*rB_; _w+=(rB_-rA_)*sA_
        else: _c+=(sB_-sA_)*rA_; _w+=(rB_-rA_)*sB_
    _sens[_ref]=dict(composition=round(_c,1),within=round(_w,1))
out["decomposition_by_receiver"]=dict(
  reference_sensitivity=_sens,
  note="完了パス/90(実長)の差B-A = 編成(誰が出ているか) + 同選手内(出場中受領率の変化)。対称形、残差なし",
  diff_total=round(pB/mB*90-pA/mA*90,1), composition_total=round(comp_tot,1),
  within_player_total=round(within_tot,1),
  composition_gross_positive=round(sum(x["composition_effect"] for x in rows if x["composition_effect"]>0),1),
  composition_gross_negative=round(sum(x["composition_effect"] for x in rows if x["composition_effect"]<0),1),
  common_players_all_lower_in_A=all(x["receptions_per90_on_A"]<x["receptions_per90_on_B"]
      for x in rows if x["kind"]=="両側"),
  common_players_n=sum(1 for x in rows if x["kind"]=="両側"),
  common_players_50min_both_sides=dict(
    n=sum(1 for x in rows if x["kind"]=="両側" and x["exposure_minutes_A"]>=50 and x["exposure_minutes_B"]>=50),
    all_lower_in_A=all(x["receptions_per90_on_A"]<x["receptions_per90_on_B"] for x in rows
        if x["kind"]=="両側" and x["exposure_minutes_A"]>=50 and x["exposure_minutes_B"]>=50),
    note="両側5分以上の17人には出場の薄い選手(未同定32/27分、Ikeda等)を含むため、見出しの件数は両側50分以上で数える"),
  composition_top5_positive=round(sum(sorted((x["composition_effect"] for x in rows if x["composition_effect"]>0),reverse=True)[:5]),1),
  composition_top5_negative=round(sum(sorted(x["composition_effect"] for x in rows if x["composition_effect"]<0)[:5]),1),
  players=rows)

# --- 文脈の層と標準化 ---
def strata(keyfn, order=None):
    keys = order or sorted(set(keyfn(r) for r in A+B), key=str)
    d={}
    for k in keys:
        X=[r for r in A if keyfn(r)==k]; Y=[r for r in B if keyfn(r)==k]
        if X or Y: d[str(k)]={"A":summary(X) if X else None,"B":summary(Y) if Y else None}
    return d
out["by_score"]=strata(lambda r:r["score_state"],["リード","同点","ビハインド"])
out["by_band15"]=strata(lambda r:r["band15"])
out["by_match"]=strata(lambda r:f'{r["date"]} {r["opponent"]}')
out["by_own_sub_entries"]=strata(lambda r:r["subs_own"]["entries_made_before_bin"])
out["late_only"]={f"minute>={lo}":{"A":summary([r for r in A if r["minute"]>=lo]),
                                     "B":summary([r for r in B if r["minute"]>=lo])} for lo in (60,70,75)}
out["score_x_late"]={}
for sc in ("リード","同点","ビハインド"):
    for lo in (0,60):
        X=[r for r in A if r["score_state"]==sc and r["minute"]>=lo]
        Y=[r for r in B if r["score_state"]==sc and r["minute"]>=lo]
        out["score_x_late"][f"{sc} {lo}分以降"]={"A":summary(X) if X else None,"B":summary(Y) if Y else None}

def standardize(keyfn, metric):
    """Aの実長構成でBを重み付け。Bに無いセルは落とし被覆率を返す。metric=区間リスト->/90"""
    cells=collections.defaultdict(lambda:([],[]))
    for r in A: cells[keyfn(r)][0].append(r)
    for r in B: cells[keyfn(r)][1].append(r)
    tot=mins(A); cov=0.0; val=0.0; dropped=[]
    for k,(X,Y) in cells.items():
        if not X: continue
        if not Y: dropped.append(str(k)); continue
        w=mins(X); cov+=w; val+=w*metric(Y)
    return dict(B_standardized_to_A=round(val/cov,3) if cov else None,
                coverage_of_A_actual_pct=round(cov/tot*100,1), dropped_cells=dropped)
MP=lambda S: s(S,"nojima_passes_completed")/mins(S)*90
MX=lambda S: s(S,"nojima_xg_open")/mins(S)*90
MXA=lambda S: s(S,"nojima_xg")/mins(S)*90
factors={"score":lambda r:r["score_state"],"band15":lambda r:r["band15"],
 "match":lambda r:r["date"],"own_sub_entries":lambda r:r["subs_own"]["entries_made_before_bin"],
 "score_x_band15":lambda r:(r["score_state"],r["band15"]),
 "score_x_sub_entries":lambda r:(r["score_state"],r["subs_own"]["entries_made_before_bin"])}
out["standardization"]=dict(
  note="A実長構成へBを直接標準化。素の値と並べて読む。被覆<100%はBに区間の無いセルを落とした分",
  raw={"A_passes_per90":round(MP(A),1),"B_passes_per90":round(MP(B),1),
       "A_xg_open_per90":round(MX(A),3),"B_xg_open_per90":round(MX(B),3),
       "A_xg_all_per90":round(MXA(A),3),"B_xg_all_per90":round(MXA(B),3)},
  **{k:{"passes":standardize(f,MP),"xg_open":standardize(f,MX),"xg_all":standardize(f,MXA)}
     for k,f in factors.items()})

# 1試合抜き (不在のある試合)
dates=sorted(set(r["date"] for r in A))
out["leave_one_match_out"]={}
for dt in dates:
    X=[r for r in A if r["date"]!=dt]; Y=[r for r in B if r["date"]!=dt]
    Xt=[r for r in X if r["score_state"]=="同点"]; Yt=[r for r in Y if r["score_state"]=="同点"]
    out["leave_one_match_out"][dt]=dict(A_bins=len(X),
      passes_diff_B_minus_A=round(MP(Y)-MP(X),1),
      xg_open_A=round(MX(X),3),xg_open_B=round(MX(Y),3),
      tied_A_bins=len(Xt), tied_xg_open_A=round(MX(Xt),3) if Xt else None,
      tied_xg_open_B=round(MX(Yt),3) if Yt else None)

# xGの集中 (区間単位。1区間2本の区間は合算のまま明示)
def shot_bins(S):
    return [dict(date=r["date"],opponent=r["opponent"],minute=r["minute"],score=r["score_state"],
        shots=r["nojima_shots"],shots_open=r["nojima_shots_open"],shots_setpiece=r["nojima_shots_setpiece"],
        xg=round(r["nojima_xg"],3),xg_open=round(r["nojima_xg_open"],3),
        xg_setpiece=round(r["nojima_xg_setpiece"],3),kiryu_on=r["kiryu_on"],
        shooters={NAMES.get(p,p):[c["shots"],round(c["xg"],3)] for p,c in r["nojima_player_counts"].items() if c["shots"]})
        for r in S if r["nojima_shots"]]
out["A_shot_bins"]=shot_bins(A)
tiedA=[r for r in A if r["score_state"]=="同点"]
tb=sorted(shot_bins(tiedA),key=lambda x:-x["xg_open"])
out["tied_A_xg_concentration"]=dict(bins=len(tiedA),actual=round(mins(tiedA),1),
  shots_open=s(tiedA,"nojima_shots_open"),xg_open=round(s(tiedA,"nojima_xg_open"),3),
  top2_bins_xg=round(sum(x["xg_open"] for x in tb[:2]),3),
  top2_share_pct=round(sum(x["xg_open"] for x in tb[:2])/s(tiedA,"nojima_xg_open")*100,1),
  xg_open_per90_without_top2_bins=round((s(tiedA,"nojima_xg_open")-sum(x["xg_open"] for x in tb[:2]))/mins(tiedA)*90,3),
  note="上位2区間を引くのは集中度の記述であって推定値ではない", bins_detail=tb)

# --- T-19 Kiryu ---
kp=PIDS["Kiryu"]
def kiryu(S,label):
    if not S: return None
    m=mins(S); c=collections.Counter()
    for r in S: c.update(r["nojima_player_counts"].get(kp,{}))
    exp=sum(r["frame_dt_minutes_nojima"].get(kp,0) for r in S); tp=s(S,"nojima_passes_completed")
    return dict(label=label,bins=len(S),actual_minutes=round(m,1),kiryu_exposure_minutes=round(exp,1),
      team_passes=tp,team_passes_per90=r90(tp,m),
      receptions=c["receptions"],share_of_team_passes_pct=round(c["receptions"]/tp*100,1) if tp else None,
      receptions_per90_actual=r90(c["receptions"],m),receptions_per90_bins=r90(c["receptions"],len(S)),
      receptions_per90_on=r90(c["receptions"],exp),
      ft=c["final_third_receptions"],progressive_by=c["progressive_gain10"],
      progressive_per90_on=r90(c["progressive_gain10"],exp),
      passes_completed_by=c["passes_completed_by"],shots=c["shots"],xg=round(c["xg"],3),
      team_xg_open_per90=r90(s(S,"nojima_xg_open"),m),team_xg_all_per90=r90(s(S,"nojima_xg"),m),
      team_shots_open=s(S,"nojima_shots_open"),team_shots_setpiece=s(S,"nojima_shots_setpiece"),
      score_bins=dict(collections.Counter(r["score_state"] for r in S)),
      matches=dict(collections.Counter(r["date"] for r in S)),
      mean_minute=round(sum(r["minute"] for r in S)/len(S),1),
      mean_own_sub_entries=round(sum(r["subs_own"]["entries_made_before_bin"] for r in S)/len(S),2))
out["kiryu"]=dict(
  all=kiryu(K,"Kiryu出場177区間"),
  hazekawa_on=kiryu([r for r in K if r["hazekawa_on"]],"Hazekawa同時 (全てSasaiも出場)"),
  hazekawa_off_sasai_on=kiryu([r for r in K if not r["hazekawa_on"] and r["sasai_on"]],"Hazekawa不在・Sasai出場 (=T-17のAの部分集合)"),
  both_off=kiryu([r for r in K if not r["hazekawa_on"] and not r["sasai_on"]],"両方不在 (埼玉戦のみ)"),
  hazekawa_off_all=kiryu([r for r in K if not r["hazekawa_on"]],"Hazekawa不在 合計"),
  by_match={dt:kiryu([r for r in K if r["date"]==dt],dt) for dt in sorted(set(r["date"] for r in K))},
  by_score={sc:kiryu([r for r in K if r["score_state"]==sc],sc) for sc in ("リード","同点","ビハインド")},
  note="Kiryu区間177のうち110区間はT-17のAそのもの、53区間はBの部分集合。独立した根拠にしない")
# 同じAの中でKiryu出場/不在 (交絡つき記述)
out["A_split_by_kiryu"]={"kiryu_on":summary([r for r in A if r["kiryu_on"]]),
                         "kiryu_off":summary([r for r in A if not r["kiryu_on"]]),
  "note":"試合・スコアが違う部分集合どうしの記述。因果ではない"}
out["B_split_by_kiryu"]={"kiryu_on":summary([r for r in B if r["kiryu_on"]]),
                         "kiryu_off":summary([r for r in B if not r["kiryu_on"]])}
# 代替の受け皿: Aでの受領率上位と取り分
out["A_receiver_shares"]=sorted(
  [dict(name=x["name"],receptions=x["receptions_A"],
        share_pct=round(x["receptions_A"]/pA*100,1),per90_on=x["receptions_per90_on_A"],
        exposure_share_pct=x["exposure_share_A_pct"],ft=x["ft_A"])
   for x in rows if x["receptions_A"]], key=lambda x:-x["receptions"])
out["B_receiver_shares"]=sorted(
  [dict(name=x["name"],receptions=x["receptions_B"],
        share_pct=round(x["receptions_B"]/pB*100,1),per90_on=x["receptions_per90_on_B"],
        exposure_share_pct=x["exposure_share_B_pct"],ft=x["ft_B"])
   for x in rows if x["receptions_B"]], key=lambda x:-x["receptions"])[:8]

out["not_measured"]=[
 "受領のレーン(中央/ハーフスペース/ワイド)とディフェンシブ/ミドルサードの区別: 基盤に列が無く再抽出禁止のため未測定。基盤への列追加を承認件として提案",
 "受けられる位置にいたのに選ばれなかった場面(仮説C)、代替の身体の向き(仮説E)、相手の寄せ先(仮説I): 区間明細では測れない",
 "役割・指示が代替に渡ったか(仮説H): 役割の記録が基盤に無い",
 "判定・卒業: 母数未達のため行わない"]
json.dump(out, open(HERE/"t17-t19-breakdown-2026-12-11.json","w"), ensure_ascii=False, indent=1)

# --- 図 ---
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "Noto" in f and "CJK" in f: font_manager.fontManager.addfont(f)
plt.rcParams["font.family"]=["Noto Sans CJK JP","DejaVu Sans"]
fig,axes=plt.subplots(1,2,figsize=(15,7.2),gridspec_kw={"width_ratios":[1.5,1]})
pl=[x for x in rows if abs(x["composition_effect"])+abs(x["within_player_effect"])>=4]
pl=sorted(pl,key=lambda x:x["composition_effect"]+x["within_player_effect"])
y=range(len(pl))
axes[0].barh([i+0.2 for i in y],[x["composition_effect"] for x in pl],height=0.38,color="#7aa6c2",label="編成(誰が出ているか)")
axes[0].barh([i-0.2 for i in y],[x["within_player_effect"] for x in pl],height=0.38,color="#c2504a",label="同選手内(出場中受領率)")
axes[0].set_yticks(list(y)); axes[0].set_yticklabels([x["name"].split()[-1] for x in pl],fontsize=10)
axes[0].axvline(0,color="#333",lw=0.8); axes[0].legend(fontsize=10,loc="lower right")
axes[0].set_xlabel("完了パス/90(実長) への寄与  両名638区間 − Hazekawa不在189区間")
axes[0].set_title(f"差{out['decomposition_by_receiver']['diff_total']:.1f}本/90 = 編成{comp_tot:+.1f} + 同選手内{within_tot:+.1f}\n"
  "入れ替わりはほぼ相殺し、出ている全員が少しずつ受けなくなる",fontsize=12)
sc=["リード","同点","ビハインド"]
for i,(lab,key,c) in enumerate([("不在 オープン","A","#c2504a"),("両名 オープン","B","#3d6e8f")]):
    vals=[out["by_score"][x][key]["xg_open_per90"] for x in sc]
    sp=[out["by_score"][x][key]["xg_setpiece_per90"] for x in sc]
    X=[j+(i-0.5)*0.36 for j in range(3)]
    axes[1].bar(X,vals,width=0.34,color=c,label=lab)
    axes[1].bar(X,sp,width=0.34,bottom=vals,color=c,alpha=0.35,hatch="//",
                label="セットプレー分" if i==0 else None)
    for j,x in enumerate(sc):
        d=out["by_score"][x][key]
        axes[1].text(X[j],vals[j]+sp[j]+0.07,f"{d['bins']}区間\n{d['shots_open']}+{d['shots_setpiece']}本",
                     ha="center",fontsize=9)
axes[1].set_xticks(range(3)); axes[1].set_xticklabels(sc)
axes[1].set_ylabel("xG/90 (実長)"); axes[1].legend(fontsize=10); axes[1].set_ylim(0,3.4)
axes[1].set_title("xGはスコアで向きが変わる\n同点の逆転はオープンプレーでも残る\nリード時の差の約4割はセットプレー",fontsize=12)
fig.suptitle("T-17 内訳 (Q-006 2026-12-11夜)  母数未達・判定なし  不在189区間(183.2分) 対 両名638区間(654.8分)",fontsize=13)
fig.tight_layout(rect=[0,0,1,0.94]); fig.savefig(HERE/"t17-t19-breakdown-2026-12-11.png",dpi=170)
print(json.dumps({k:out[k] for k in ("summary","decomposition_attempts_x_completion",
  "decomposition_possession_x_density","standardization","tied_A_xg_concentration",
  "leave_one_match_out")},ensure_ascii=False,indent=1))
print("receiver",out["decomposition_by_receiver"]["diff_total"],round(comp_tot,1),round(within_tot,1),
      out["decomposition_by_receiver"]["composition_gross_positive"],
      out["decomposition_by_receiver"]["composition_gross_negative"],
      out["decomposition_by_receiver"]["common_players_all_lower_in_A"])
