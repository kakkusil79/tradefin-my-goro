# Halden Industrial Supplies Ltd. — 대금 지급 위험 신호 점검 (1일차 A-2)

- 대상 문서: `data/day1/reports/halden_fictional_annual_report.md` (가상 기업 · 교육용, FY2026 = 2025-07-01 ~ 2026-06-30)
- 관점: 수출기업 신용관리 분석가. 이 바이어에게 **60일 O/A**[^oa]로 수출 중이다. **결정은 사람이 한다.** 이 문서는 판단을 돕는 초안이다.
- 비율 계산 코드: `scripts/d1_halden_ratios.py` (`uv run python scripts/d1_halden_ratios.py`). 단위는 £'000(천 파운드)이다.
- 위치 표기 `[H1]`~`[H8]`와 쪽 번호는 보고서 안의 위치다.

---

## 1. 체크리스트 8개 유형 점검

| # | 유형 | 결과 | 심각도 |
|---|---|---|---|
| 1 | 계속기업 불확실성[^gc] | 감사인과 이사회가 모두 '중요한 불확실성'을 밝혔다 | 상 |
| 2 | 유동성 부족 | 현금이 줄고 유동비율이 낮아졌으며, 최소 여유자금이 £0.9m까지 내려간다. 공급망금융 한도도 줄었다 | 상 |
| 3 | 차입 약정 위반[^cov] | 2026년 3월 레버리지 약정을 위반했고 면제[^waiver]를 받았다. 12월 EBITDA 약정도 맞추기 어려워 보인다 | 상 |
| 4 | 차입 만기 | 회전신용한도[^rcf]가 2027-03-31에 만기다. 연장 조건이 미합의라 전액이 유동부채다 | 상 |
| 5 | 매출 감소 · 영업손실 | 매출이 7.0% 줄고 영업손실로 돌아섰다 | 중 |
| 6 | 자본잠식[^impair] | **명시되지 않음.** 자본총계 £21.1m(자본금의 10.6배)로 자본잠식은 아니다. 다만 자본이 7.7% 줄었다 | 하 |
| 7 | 결제조건 변경 | 공급사 결제기간을 60일에서 90일로 늘렸고 L/C[^lc]를 O/A로 바꿨다. 매출채권 회전일수도 늘었다 | 상 |
| 8 | 구조조정 | **명시되지 않음.** "decisive action on costs"라는 표현만 있고 인원·사업 정리 같은 구조조정은 적혀 있지 않다 | 하 |

---

## 2. 위험 신호 표

| # | 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|---|---|
| S1 | 감사인이 계속기업 관련 중요한 불확실성을 강조했다 | "these events or conditions, along with the other matters set out in note 2, indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] p.14 | 상 |
| S2 | 이사회도 같은 불확실성을 인정했다. 하방 시나리오에서는 약정을 지키지 못한다 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] 주석 2, p.21 | 상 |
| S3 | 기본 시나리오에서도 여유자금이 매우 적다 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] 주석 2, p.21 | 상 |
| S4 | 레버리지 약정을 위반했다 | "At the 31 March 2026 quarterly test date the Company did not meet its leverage covenant." | [H3] p.5 | 상 |
| S5 | 면제 조건이 무겁다(한도 축소 · 금리 인상 · 배당 금지) | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA;" | [H8] 주석 15, p.30 | 상 |
| S6 | 최소 EBITDA 약정을 맞추기 어려워 보인다 | "the leverage covenant is replaced by a minimum EBITDA covenant of £2.5 million for the twelve months to 31 December 2026" | [H8] 주석 15, p.30 | 상 |
| S7 | 차입 만기가 다가오는데 연장 조건이 미합의다 | "The facility expires on 31 March 2027. Discussions on a renewal have commenced, but no terms had been agreed at the date of approval of these financial statements." | [H8] 주석 15, p.30 | 상 |
| S8 | 공급망금융[^scf] 한도가 크게 줄었다. 공급사들은 조기지급을 전제로 결제기간 연장에 동의했었다 | "the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026. Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] 주석 16, p.31 | 상 |
| S9 | 아시아 공급사 결제조건을 바꿨다(60일에서 90일로, L/C에서 O/A로) | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases." | [H3] p.5 | 상 |
| S10 | 매입채무 회전일수[^days]가 늘었다(공급사 돈으로 버티는 구조) | "Creditor days increased to 88 (2025: 62)." | [H3] p.5 | 중 |
| S11 | 매출채권이 늘고 연체가 커졌다 | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] 주석 13, p.28 | 중 |
| S12 | 매출이 줄고 영업손실로 돌아섰다 | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" / "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] p.3 | 중 |
| S13 | 고객 집중도가 높아졌다 | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] p.7 | 중 |
| S14 | 은행이 전 자산에 담보권을 갖고 있어, 부도 시 무담보 거래채권자인 우리는 후순위가 된다 | "secured by a fixed and floating charge over all of the Company's assets." | [H8] 주석 15, p.30 | 중 |
| S15 | 현금이 줄었다 | Cash and cash equivalents "1,140" (2025: "2,860") | [H7] p.19 | 중 |

### 계산으로 확인한 숫자 (`scripts/d1_halden_ratios.py`)

| 지표 | 계산식 (£'000) | FY2026 | FY2025 | 관련 신호 |
|---|---|---:|---:|---|
| 유동비율[^cr] | 유동자산 40,500 ÷ 유동부채 28,920 | 1.40 | 2.37 | S15 |
| 당좌비율[^qr] | (40,500 − 재고 19,450) ÷ 28,920 | 0.73 | 1.16 | S15 |
| 순차입금(리스 제외) | 은행차입 8,370 − 현금 1,140 | 7,230 | 6,140 | S4 |
| 순차입금 ÷ EBITDA[^ebitda] | 7,230 ÷ 1,100 | 6.57배 | 1.12배 | S4 (약정 상한 3.0배) |
| EBITDA 약정 부족분 | 최소 2,500 − FY2026 EBITDA 1,100 | 1,400 | — | S6 |
| 한도 여유(2026-06-30) | 새 한도 11,000 − 차입 8,370 | 2,630 | — | S3, S5 |
| 공급망금융 새 한도 초과분 | 이용액 7,600 − 새 한도 3,000 | 4,600 | — | S8 |
| 운전자본 효과를 뺀 영업현금흐름 | 영업현금흐름 1,900 − 운전자본 기여 4,400 | −2,500 | — | S9, S10 |
| 영업이익 ÷ 이자비용 | −920 ÷ 1,240 | −0.74배 | 3.57배 | S12 |
| 매출채권 회전일수 | 매출채권 18,700 ÷ 매출 86,420 × 365 | 79.0일 | 58.7일 | S11 |
| 매입채무 회전일수 | 매입채무 16,580 ÷ 매출원가 68,790 × 365 | 88.0일 | 62.0일 | S10 |
| 매출 증감률 | (86,420 − 92,950) ÷ 92,950 | −7.03% | — | S12 |
| 관리비 증감률 | (12,310 − 11,870) ÷ 11,870 | +3.71% | — | S12 |

계산 해석 시 주의할 점:
- EBITDA 약정(S6)은 **2026-12-31까지 12개월** 기준이다. 위 부족분은 FY2026(6월 결산) 수치로 어림한 것이다. 7~12월 실적은 보고서에 없어 **확인 필요**하다.
- 2025년 영업이익 ÷ 이자비용 3.57배(3,500 ÷ 980)는 스크립트 밖에서 같은 식으로 계산했다.
- 공급망금융 초과분 4,600(S8)이 실제로 얼마나 일찍 갚아야 하는 돈이 되는지, 즉 공급사들이 결제기간을 다시 줄이는지는 **확인 필요**하다. 주석 2의 현금흐름 예측은 "current supplier payment terms are maintained"를 전제한다([H8] 주석 2, p.21). 그런데 주석 16의 한도 축소는 이 전제와 부딪친다.
- 비용을 줄였다고 했지만("We have taken decisive action on costs", [H1] p.3) 관리비는 3.7% 늘었다. 다만 실행 시점이 회계연도 말이었을 수 있어 **확인 필요**하다.

---

## 3. 안심 요소 표

| # | 안심 요소 | 원문 인용 | 위치 | 한계 |
|---|---|---|---|---|
| R1 | 모회사가 £4.0m 유상증자를 했고 현금을 받았다 | "On 5 September 2026, Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each. The proceeds were received on that date" | [H8] 주석 24, p.34 | 이사회는 이 돈을 반영하고도 불확실성이 있다고 밝혔다(주석 2) |
| R2 | 감사의견은 변형되지 않았다(적정) | "Our opinion is not modified in respect of this matter." | [H5] p.14 | 계속기업 '강조'는 그대로 남아 있다 |
| R3 | 은행이 약정 위반을 면제해 줬다(지원 의사) | "On 12 May 2026 the bank waived the breach in respect of the 31 March and 30 June 2026 test dates." | [H8] 주석 15, p.30 | 한도 축소와 금리 인상이 조건이었고 연장은 미합의다 |
| R4 | 자본총계가 플러스이고 자본잠식이 아니다 | Total equity "21,110" (2025: "22,880") | [H7] p.19 | 자본이 7.7% 줄었다 |
| R5 | 자기 매출채권의 91%를 신용보험[^tci]으로 보전하고, 대손이 작다 | "91% of gross trade receivables (2025: 89%) were covered by trade credit insurance" / "impairment losses recognised on trade receivables were £0.1 million" | [H8] 주석 13, p.28 | Halden이 **받을 돈**에 대한 보험이라, 우리가 Halden에게 받을 돈은 보호하지 않는다 |
| R6 | 최대 고객의 구매가 20% 늘었다 | "whose purchases from us grew by 20% during the year." | [H1] p.3 | 고객 집중(S13)과 결제기간 장기화(90일)가 함께 늘었다 |
| R7 | 영업현금흐름이 플러스다 | "Net cash generated from operating activities was £1.9 million" | [H3] p.5 | £4.4m이 운전자본 효과라, 이를 빼면 −£2.5m이다 |

---

## 4. 세 줄 요약

1. Halden은 **감사인과 이사회가 모두 계속기업 불확실성을 밝힌 바이어**다. 2026-12-31 EBITDA 약정과 2027-03-31 차입 만기 연장, 이 두 관문을 넘어야 한다.
2. 우리 결제에 가장 직접적인 신호는 **결제조건 변경(S8 · S9)**이다. 아시아 공급사 대금을 90일 O/A로 늦췄는데 이를 받쳐 주던 공급망금융 한도가 £10m에서 £3m으로 줄어, 공급사 대금 지급이 먼저 압박받을 수 있다.
3. 모회사 증자 £4.0m, 적정 감사의견, 은행 면제는 완충 요소다. 다만 60일 O/A를 그대로 이어 갈지, 신용보험·L/C·한도 축소 같은 보전 조치를 둘지는 **담당자가 판단할 사항**이다. 2026년 12월 약정 결과와 2027년 3월 연장 여부를 추적 지표로 둘 것을 제안한다.

---

## 용어 각주

[^oa]: **O/A(Open Account, 사후송금)**: 물건을 먼저 보내고 정해진 기간(여기서는 60일) 뒤에 대금을 받는 외상 거래다. 은행 보증이 없어 바이어가 못 내면 수출자가 손실을 진다.
[^lc]: **L/C(Letter of Credit, 신용장)**: 바이어 쪽 은행이 서류 조건이 맞으면 대금 지급을 약속하는 증서다. O/A보다 수출자에게 안전하다.
[^gc]: **계속기업(Going concern) 불확실성**: 회사가 앞으로 12개월 이상 정상 영업을 계속할 수 있을지 의심스럽다는 뜻이다. 감사보고서에 이 문단이 붙으면 대표적인 부실 경고 신호로 본다.
[^cov]: **차입 약정(Covenant, 재무약정)**: 은행이 대출 조건으로 요구하는 재무 기준이다(예: 순차입금 ÷ EBITDA 3.0배 이하). 지키지 못하면 은행이 대출 회수나 조건 변경을 요구할 수 있다.
[^waiver]: **면제(Waiver)**: 약정 위반을 은행이 이번에는 문제 삼지 않기로 하는 것이다. 보통 한도 축소·금리 인상 같은 대가가 붙는다.
[^rcf]: **회전신용한도(RCF, Revolving Credit Facility)**: 정해진 한도 안에서 빌리고 갚기를 반복할 수 있는 기업용 마이너스 통장 같은 대출이다.
[^scf]: **공급망금융(Supplier finance / 역팩토링)**: 바이어(Halden)가 확인한 송장을 공급사가 은행에서 먼저 현금으로 받고, 바이어는 원래 만기에 은행에 갚는 구조다. 한도가 줄면 공급사가 조기 현금화를 못 해 결제기간 단축을 요구할 수 있다.
[^days]: **매출채권 · 매입채무 회전일수(Debtor / Creditor days)**: 받을 돈을 받는 데(또는 줄 돈을 주는 데) 평균 며칠 걸리는지를 나타낸다. 매입채무 일수가 늘면 공급사에 늦게 지급하고 있다는 뜻이다.
[^impair]: **자본잠식**: 손실이 쌓여 자본총계가 자본금보다 작아진 상태다. 자본총계가 마이너스면 완전자본잠식이다.
[^cr]: **유동비율**: 1년 안에 현금화할 자산 ÷ 1년 안에 갚을 부채다. 1보다 작으면 단기 지급능력이 부족하다고 본다.
[^qr]: **당좌비율**: 유동자산에서 팔기 전까지 현금이 안 되는 재고를 뺀 값 ÷ 유동부채다. 유동비율보다 보수적인 지표다.
[^ebitda]: **EBITDA**: 이자·세금·감가상각 전 이익이다. 영업으로 버는 현금 창출력을 대략 보여 준다.
[^tci]: **무역신용보험(Trade credit insurance)**: 거래처가 대금을 못 내면 보험사가 일부를 보상하는 보험이다. 우리 회사도 Halden 앞 수출채권에 들 수 있다(예: 한국무역보험공사 단기수출보험). 가입 가능 여부와 한도는 **확인 필요**하다.
