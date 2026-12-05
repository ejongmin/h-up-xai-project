# 사용성 점검 준비물 (docs/16). 실행: PYTHONPATH=src .venv/bin/python scripts/usability_kit.py [참가자 수=8]
#   → results/v2/usability/배정표.csv · 기록양식.csv   (익명 — 커밋)
#   → data/usability/정답표.csv                         (기업명·원문 링크 포함 — 커밋하지 않음)
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
import os
VER = os.environ.get("HUP_VERSION", "v2.2").replace(".", "_")     # 사이트 데이터를 만든 판과 같게
n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
load = lambda f, k: json.loads((ROOT / "site" / "data" / f).read_text().split("=", 1)[1].rstrip(";\n").replace("NaN", "null"))
cards, local = load("cards_v2.js", "HUP_DATA")["cards"], load("local_names.js", "HUP_LOCAL")
# 사례 4개: 첫 부실 대상 · 설명 통과 · 요인 2개 이상 · 시연 사례 제외 · 순위 150위 안팎에서
# 업종도, 가장 큰 위험 요인도 서로 다르게 (2026-11-01 검토: 네 사례가 같은 수익성 요인이라 조건 사이 학습 효과가 컸다)
demo = set(load("cards_v2.js", "HUP_DATA")["meta"]["demo"].values())
for c in cards:
    c["rank"] = local[c["id"]]["rank"]
pool = [c for c in cards if c["group"] == "첫 부실 대상" and c["status"] == "통과" and len(c["up"]) >= 2 and c["id"] not in demo]
pick, sec, combos = [], set(), set()
order = sorted(pool, key=lambda c: abs(c["rank"] - 150))
for strict in (True, False):          # 먼저 가장 큰 요인이 다른 사례, 모자라면 상위 두 요인 조합이 다른 사례
    for c in order:
        top1, top2 = c["up"][0]["var"], frozenset(f["var"] for f in c["up"][:2])
        ok = c["sector"] not in sec and (top1 not in {next(iter(k)) for k in combos if len(k) == 1} if strict else top2 not in combos)
        if c not in pick and ok and len(pick) < 4:
            pick.append(c); sec.add(c["sector"]); combos.add(frozenset([top1]) if strict else top2)
assert len(pick) == 4, "조건을 만족하는 사례가 4개 안 된다"
A, B = "순위+원문 (?mode=score)", "도구 전체"
seqs = [((0, 1), A, (2, 3), B), ((0, 1), B, (2, 3), A), ((2, 3), A, (0, 1), B), ((2, 3), B, (0, 1), A)]
rows = []
for p in range(1, n + 1):
    s1, c1, s2, c2 = seqs[(p - 1) % 4]
    for order, (cases, cond) in enumerate(((s1, c1), (s2, c2)), 1):
        for k in cases:
            rows.append({"참가자": f"P{p:02d}", "블록": order, "조건": cond, "사례": f"#{pick[k]['id']}"})
out = ROOT / "results" / VER / "usability"
out.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(out / "배정표.csv", index=False, encoding="utf-8-sig")
cols = ["참가자", "블록", "조건", "사례", "과제1_시간(초)", "과제1_답(위험 요인 2개)", "과제1_정답수(0~2)",
        "과제2_시간(초)", "과제2_답(근거 수치 — 비우면 채점하지 않음)", "과제2_정답수(0~2)", "과제3_시간(초)", "과제3_답(추가 확인 항목)", "과제3_적절(0/1)",
        "도움 요청(무엇을)", "잘못 이해한 부분(관찰 — 참가자의 오해만)", "채점 메모(채점자 판단·모호한 답)", "메모"]
pd.DataFrame([{**r, **{c: "" for c in cols[4:]}} for r in rows])[cols].to_csv(out / "기록양식.csv", index=False, encoding="utf-8-sig")
post = ["참가자", "오해1_순위가 높으면 반드시 부실(예/아니오)", "오해1_이유", "오해2_카드 요인이 부실 원인(예/아니오)", "오해2_이유",
        "이해 쉬움_A(1~5)", "이해 쉬움_B(1~5)", "근거 확인 쉬움_A(1~5)", "근거 확인 쉬움_B(1~5)", "자유 의견"]
pd.DataFrame([{c: (f"P{p:02d}" if c == "참가자" else "") for c in post} for p in range(1, n + 1)])[post].to_csv(
    out / "사후문항.csv", index=False, encoding="utf-8-sig")
pd.DataFrame([{"항목": k, "값": ""} for k in ("점검 날짜", "진행자", "화면 커밋 (git rev-parse --short HEAD)", "연습(P00) 진행 여부·고친 점")]).to_csv(
    out / "점검정보.csv", index=False, encoding="utf-8-sig")
# 과제 1 인정 표현 (점검 전 고정, docs/16 §5-1): 같은 재무 개념이면 인정. 답 하나는 정답 요인 하나에만, 정답 요인 하나도 한 번만 센다.
ACCEPT = {
    "영업이익": (("총자산영업이익률", "영업이익률", "영업손실", "2년연속영업손실"), "영업손실·영업적자·영업이익이 적다·본업에서 이익이 안 난다"),
    "순이익": (("ROA", "순이익률"), "순손실·적자·당기순이익이 적다"),
    "자본 구성": (("자기자본비율", "부채비율"), "부채가 많다·자본이 적다·부채비율이 높다"),
    "자본잠식": (("자본잠식", "완전자본잠식", "자본잠식률"), "자본잠식·자본총계가 자본금보다 적다 ('자본이 적다'만으로는 불인정)"),
    "영업현금흐름": (("영업현금흐름_매출", "영업현금흐름_부채", "이익의현금전환"), "영업현금흐름이 마이너스·영업으로 현금이 안 들어온다"),
    "규모": (("로그자산",), "회사(자산) 규모가 작다"),
    "활동성": (("총자산회전율", "매출채권회전율", "재고자산회전율"), "자산(채권·재고)에 비해 매출이 적다"),
    "유동성·이자": (("유동비율", "이자보상배율"), "단기 지급 여력이 부족하다·이자를 감당하기 어렵다"),
    "성장": (("매출증가율", "자산증가율", "Δ영업이익률", "ΔROA", "Δ부채비율", "Δ유동비율", "Δ총자산회전율", "Δ영업현금흐름_매출"), "전년 대비 나빠졌다(해당 지표를 지목할 때)"),
}
accept = lambda v: next((f"{g}: {ex}" for g, (vs, ex) in ACCEPT.items() if v in vs), "변수 이름 그대로")
raw = pd.read_csv(ROOT / "data" / f"processed_{VER}" / "dataset.csv", dtype={"corp_code": str},
                  usecols=["corp_code", "bsns_year", "_assets", "_revenue"]).set_index(["corp_code", "bsns_year"])
key = []
for c in pick:
    x = local[c["id"]]
    amt = raw.loc[(x["corp_code"], x["bsns_year"])]
    key.append({"사례": f"#{c['id']}", "기업": local[c["id"]]["name"], "원문": local[c["id"]]["url"], "FY": c["fy"], "업종": c["sector"],
                "순위": f"{x['rank']}/{c['n_group']}",
                "과제1 정답 (모델이 위험을 높였다고 본 요인 — 이 중 2개면 정답)": " | ".join(f"{f['var']}: {f['text']}" for f in c["up"]),
                "과제1 인정 표현 (같은 개념이면 정답 — 점검 전 고정)": " | ".join(f"{f['var']} ← {accept(f['var'])}" for f in c["up"]),
                "과제2 정답 (비율 — 반올림 허용)": " | ".join(f"{f['var']} {x['values'].get(f['var'], '')}" for f in c["up"]),
                "과제2 원본 금액 (원문에서 찾은 금액으로 답해도 정답)": f"자산총계 {amt['_assets']:,.0f}원 · 매출액 {amt['_revenue']:,.0f}원 (그 밖의 금액은 원문 대조)",
                "과제3 적절한 답 예시": " | ".join(c["checks"] + c["notes"]),
                "실제 결과 (분석용 — 참가자에게 보이지 않음)": x["outcome"]})
(ROOT / "data" / "usability").mkdir(parents=True, exist_ok=True)
pd.DataFrame(key).to_csv(ROOT / "data" / "usability" / "정답표.csv", index=False, encoding="utf-8-sig")
print("사례:", [(c["id"], c["sector"], c["rank"], c["up"][0]["var"]) for c in pick])
print(pd.DataFrame(rows).head(8).to_string(index=False))
