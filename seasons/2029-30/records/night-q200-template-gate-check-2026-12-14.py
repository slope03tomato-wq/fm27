#!/usr/bin/env python3
"""Q-200 template gate mechanical check (2026-12-14).
Checks the 11 main-body unresolved reports against template-gates.md /
unresolved-item-template.md (both 2026-12-13). Read-only: never edits reports.
Output: night-q200-template-gate-check-2026-12-14.json
"""
import json, re
from pathlib import Path

BASE = Path(__file__).parent
REPORTS_DIR = BASE / "unresolved-reports-2026-12-10"
# Main body 11 (unresolved-items-2026-12-09.md table, 11 rows).
# On-hold 4 excluded: T-01/U-01, T-02/U-02, T-04/U-04, T-16/U-16
# (on-hold-sheet-2026-12-12.md).
TARGETS = [
    ("F-05", "U-05.md"), ("T-12", "U-12.md"), ("T-09", "U-09.md"),
    ("T-11", "U-11.md"), ("T-21", "T-21.md"), ("T-17", "U-17.md"),
    ("T-18", "U-18.md"), ("T-19", "U-19.md"), ("T-22", "T-22.md"),
    ("F-13", "U-13.md"), ("F-14", "U-14.md"),
]
HYP8 = ["主張", "理由", "対象", "母数", "支持条件", "反証条件", "代替説明", "次の判断"]
OLD4 = ["予測", "測定方法", "現在の支持度", "反証条件"]  # pre-gate format actually used

def section(text, n):
    m = re.search(rf"^## {n}\. .*$", text, re.M)
    if not m:
        return None
    nxt = re.search(r"^## \d\. ", text[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    return text[m.start():end]

def has(pat, s):
    return bool(s and re.search(pat, s))

results = []
for rid, fname in TARGETS:
    text = (REPORTS_DIR / fname).read_text(encoding="utf-8")
    head = text.split("## 1.")[0]  # header + (possible) management block
    mgmt = re.search(r"## 分析管理欄.*?(?=^## 1\.)", text, re.S | re.M)
    mgmt_txt = mgmt.group(0) if mgmt else ""
    secs = {n: section(text, n) for n in range(1, 7)}
    sec_pos = []
    for n in range(1, 7):
        m = re.search(rf"^## {n}\. ", text, re.M)
        sec_pos.append(m.start() if m else -1)
    s1, s3, s5 = secs[1] or "", secs[3] or "", secs[5] or ""
    # hypothesis blocks in section 3
    blocks = re.split(r"^#### 仮説", s3, flags=re.M)[1:]
    hyp_stats = []
    for b in blocks:
        title = b.strip().splitlines()[0][:60] if b.strip() else ""
        hyp_stats.append({
            "title": title,
            "hyp8_present": [k for k in HYP8 if k in b],
            "hyp8_count": sum(1 for k in HYP8 if k in b),
            "old4_count": sum(1 for k in OLD4 if k in b),
        })
    r = {
        "id": rid, "file": fname,
        # A: management block (common gate, 7 fields) -- searched ONLY in mgmt block
        "A_mgmt_exists": bool(mgmt),
        "A1_mode": has(r"モード", mgmt_txt),
        "A2_viewpoint_id": has(r"観点ID|VP-0\d", mgmt_txt),
        "A3_gamemodel_id": has(r"ゲームモデル原則ID|原則ID", mgmt_txt),
        "A4_coverage": has(r"カバー範囲", mgmt_txt),
        "A5_ref_status_version": has(r"参照成果物", mgmt_txt) and has(r"status|version|版", mgmt_txt),
        "A6_mirror_field": has(r"鏡像", mgmt_txt),
        "A7_denominator_flow_field": has(r"分母の流れ", mgmt_txt),
        # B: header fields (template header, before section 1)
        "B_header": {k: has(rf"\*\*{k}\*\*", head) for k in ["分類", "区分", "状態", "重要度", "出所", "運用"]},
        # C: sections 1-6 present (any substantive text). Thin (<200 chars) flagged separately.
        "C_sections": {str(n): (secs[n] is not None and len(secs[n].strip()) > 30) for n in range(1, 7)},
        "C_section_chars": {str(n): (len(secs[n]) if secs[n] else 0) for n in range(1, 7)},
        "C_thin_sections": [str(n) for n in range(1, 7) if secs[n] and len(secs[n]) < 200],
        # D: section 1 specifics
        "D1_denominator_flow_in_s1": has(r"分母の流れ", s1),
        "D1b_denominator_numbers_in_s1": bool(re.search(r"\d+\s*(局面|回|本|件)", s1)),
        "D2_independent_obs_in_s1": has(r"独立な観測|VP-02", s1),
        "D2b_match_opp_player_counts_in_s1": has(r"試合数|相手数|選手数", s1),
        "D3_exclusion_before_after_in_s1": has(r"除外前", s1) and has(r"除外後", s1),
        # E: section 3 hypotheses
        "E_hyp_block_count": len(blocks),
        "E_hyp_table_only": (len(blocks) == 0 and "|" in s3),
        "E_hyp8_full_count": sum(1 for h in hyp_stats if h["hyp8_count"] == 8),
        "E_old4_full_count": sum(1 for h in hyp_stats if h["old4_count"] == 4),
        "E_hyp_details": hyp_stats,
        # F: section 5 graduation
        "F1_new_sample_only_in_s5": has(r"新規分|発見.*含まない|発見標本.*(使わない|含まない|判定に使わない)", s5),
        "F1b_new_sample_in_s1": has(r"新規分のみ|新規分だけ|発見標本.*使わない", s1),
        "F2_required_n_in_s5": bool(re.search(r"\d+\s*(局面|回|本|件|分|試合)", s5)),
        "F3_if_not_reached_in_s5": has(r"届かない|未達|保留|持ち越し|閉じ", s5),
        # G: order + judgement-impossible conditions
        "G1_sections_ascending": sec_pos == sorted(sec_pos) and all(p >= 0 for p in sec_pos),
        "G2_judgement_impossible_phrase": has(r"判定不能|判定できない|判定できず", text),
        "G2b_inseparable_phrase": has(r"分離不能|分離できない|未分離", text),
        "G2c_will_not_judge_phrase": has(r"判定しない|判定は.*(しない|保留|シーズン終わり|新規分のみ)", text),
        # Extra substance checks (not strict label gates)
        "X_s1_starts_9matches": has(r"9試合", s1),
        "X_s1_flow_substance": bool(re.search(r"\d+\s*(局面|回|本|件)", s1)) and has(r"うち|除外|内訳|対照", s1),
        "X_hyp_denominator_word": sum(1 for b in blocks if ("分母" in b or "母数" in b)),
        "X_s5_future_reaggregation": has(r"追加後|次の\d+試合|溜まった時点|到達した時点|超えた時点|シーズン終わり", s5),
        "X_s6_cannot": has(r"根拠に(変えない|使わない|しない)|根拠として使わない|変えない|使わない", secs[6] or ""),
        "X_s6_next_trigger": has(r"次に|到達|溜ま|シーズン|超え", secs[6] or ""),
        "X_s4_inseparable_stated": has(r"分離不能|分離できない|未分離", secs[4] or ""),
        # H: status/version anywhere in document
        "H_status_version_anywhere": has(r"status\s*[/:：]|version\s*[/:：]|status／version", text),
        "H_vp_anywhere": has(r"VP-0\d", text),
        "H_mirror_in_body": has(r"鏡像", text),
    }
    results.append(r)

out = {"targets": [t[0] for t in TARGETS], "excluded_on_hold": ["T-01", "T-02", "T-04", "T-16"], "results": results}
(BASE / "night-q200-template-gate-check-2026-12-14.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for r in results:
    print(r["id"], "mgmt=", r["A_mgmt_exists"], "hdr_missing=", [k for k, v in r["B_header"].items() if not v],
          "secs=", r["C_sections"], "hyp_blocks=", r["E_hyp_block_count"], "hyp8full=", r["E_hyp8_full_count"],
          "old4full=", r["E_old4_full_count"], "D1=", r["D1_denominator_flow_in_s1"], "D2=", r["D2_independent_obs_in_s1"],
          "F1s5=", r["F1_new_sample_only_in_s5"], "judgeImpossible=", r["G2_judgement_impossible_phrase"],
          "statusVer=", r["H_status_version_anywhere"], "order=", r["G1_sections_ascending"])
print("done", len(results))
