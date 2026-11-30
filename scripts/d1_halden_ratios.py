"""1일차 A-2: Halden(가상) 연차보고서 재무표로 위험 신호 비율을 계산한다.

원본: data/day1/reports/halden_fictional_annual_report.md  [H6] 손익계산서 · [H7] 재무상태표 · [H2] KPI · [H8] 주석
단위: £'000 (주석의 £ million 값은 1,000을 곱해 넣었다)
실행: uv run python scripts/d1_halden_ratios.py
"""

# [H6] 손익계산서 (£'000)
revenue = {2026: 86_420, 2025: 92_950}
cost_of_sales = {2026: 68_790, 2025: 71_570}
gross_profit = {2026: 17_630, 2025: 21_380}
admin_exp = {2026: 12_310, 2025: 11_870}
operating = {2026: -920, 2025: 3_500}
finance_costs = {2026: 1_240, 2025: 980}

# [H7] 재무상태표 (£'000)
inventories = {2026: 19_450, 2025: 19_860}
trade_rec = {2026: 18_700, 2025: 14_940}
cash = {2026: 1_140, 2025: 2_860}
current_assets = {2026: 40_500, 2025: 39_000}
trade_pay = {2026: 16_580, 2025: 12_160}
current_liab = {2026: 28_920, 2025: 16_450}
bank_borrowings = {2026: 8_370, 2025: 9_000}  # 2026은 유동, 2025는 비유동
total_equity = {2026: 21_110, 2025: 22_880}
share_capital = {2026: 2_000, 2025: 2_000}

# [H2] KPI · [H3] · [H8] 주석 (£ million → £'000)
ebitda = {2026: 1_100, 2025: 5_500}
op_cash_flow_2026 = 1_900
wc_contribution_2026 = 4_400
facility_limit_new = 11_000      # 주석 15 (i)
min_ebitda_covenant = 2_500      # 주석 15 (iii)
leverage_covenant = 3.0          # 주석 15
scf_used_2026 = 7_600            # 주석 16
scf_limit_new = 3_000            # 주석 16


def pct(a, b):
    return (a - b) / b * 100


rows = []
for y in (2026, 2025):
    nd = bank_borrowings[y] - cash[y]
    rows += [
        (f"{y} 매출총이익률 %", "gross_profit / revenue × 100", gross_profit[y] / revenue[y] * 100),
        (f"{y} 매출채권 회전일수", "trade_rec / revenue × 365", trade_rec[y] / revenue[y] * 365),
        (f"{y} 매입채무 회전일수", "trade_pay / cost_of_sales × 365", trade_pay[y] / cost_of_sales[y] * 365),
        (f"{y} 유동비율", "current_assets / current_liab", current_assets[y] / current_liab[y]),
        (f"{y} 당좌비율", "(current_assets − inventories) / current_liab",
         (current_assets[y] - inventories[y]) / current_liab[y]),
        (f"{y} 순차입금(리스 제외) £'000", "bank_borrowings − cash", nd),
        (f"{y} 순차입금 / EBITDA (배)", "net_debt / ebitda", nd / ebitda[y]),
    ]

rows += [
    ("매출 증감률 %", "(rev26 − rev25) / rev25 × 100", pct(revenue[2026], revenue[2025])),
    ("관리비 증감률 %", "(adm26 − adm25) / adm25 × 100", pct(admin_exp[2026], admin_exp[2025])),
    ("자본총계 증감률 %", "(eq26 − eq25) / eq25 × 100", pct(total_equity[2026], total_equity[2025])),
    ("자본총계 / 자본금 (배)", "equity26 / share_capital26", total_equity[2026] / share_capital[2026]),
    ("운전자본 효과 제외 영업현금흐름 £'000", "op_cf − wc_contribution", op_cash_flow_2026 - wc_contribution_2026),
    ("2026.6.30 한도 여유 £'000", "facility_limit_new − bank_borrowings26", facility_limit_new - bank_borrowings[2026]),
    ("EBITDA 약정 부족분(FY2026 기준) £'000", "min_ebitda_covenant − ebitda26", min_ebitda_covenant - ebitda[2026]),
    ("공급망금융 새 한도 초과분 £'000", "scf_used26 − scf_limit_new", scf_used_2026 - scf_limit_new),
    ("영업이익 / 이자비용 (배)", "operating26 / finance_costs26", operating[2026] / finance_costs[2026]),
]

print(f"{'항목':<36} {'값':>10}  계산식")
for name, formula, value in rows:
    print(f"{name:<36} {value:>10,.2f}  {formula}")
print(f"(참고) 레버리지 약정 상한: {leverage_covenant}배")
