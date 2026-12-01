# 2일차 · buyers 정제 전·후 비교 (dq_report)

- 입력(읽기만): `data/checkpoints/d2_start.xlsx` buyers · fx_at_ref(ref_date 2026-08-31) · `data/checkpoints/fx_krw_daily.csv`
- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`
- 출력: `workbench/day2/outputs/d2_buyers_clean.csv` — 150행 × 25열

## 1. 정제 전 (원본 주요 열)
| 열 | 값 타입 | 결측 | 문자 값 |
|---|---|---|---|
| currency | str 150 | 0 | 150 |
| ar_balance | int 140, str 9, float 1 | 0 | 9 |
| ar_current | int 148, str 2 | 0 | 2 |
| ar_1_30 | int 148, str 2 | 0 | 2 |
| ar_31_60 | int 149, float 1 | 0 | 0 |
| ar_61_90 | int 150 | 0 | 0 |
| ar_91p | int 150 | 0 | 0 |
| oecd_crc | int 93, str 57 | 0 | 57 |
| avg_days_late_12m | int 92, float 47 | 11 | 0 |
| current_assets | int 132 | 18 | 0 |
| current_liabilities | int 111 | 39 | 0 |
| total_liabilities | int 132 | 18 | 0 |
| equity | int 116 | 34 | 0 |
| revenue | int 132 | 18 | 0 |

통화 표기 9종: USD 81, EUR 18, US$ 15, usd 14, JPY 8, CNY 5, euro 5, RMB 2, yen 2

## 2. 정제 후 (결과 열)
| 열 | 값 타입 | 결측 | 문자 값 |
|---|---|---|---|
| buyer_id | str 150 | 0 | 150 |
| payment_method | str 150 | 0 | 150 |
| ccy_clean | str 150 | 0 | 150 |
| amt_num | float 150 | 0 | 0 |
| ar_balance_usd | float 150 | 0 | 0 |
| pct_current | float 150 | 0 | 0 |
| pct_ar_31p | float 150 | 0 | 0 |
| pct_91plus | float 150 | 0 | 0 |
| max_dpd | int 150 | 0 | 0 |
| avg_days_late | float 150 | 0 | 0 |
| late_ratio | float 150 | 0 | 0 |
| dpd_trend | float 150 | 0 | 0 |
| dispute_ratio | float 150 | 0 | 0 |
| current_ratio | float 150 | 0 | 0 |
| debt_to_equity | float 148 | 2 | 0 |
| dso_buyer | float 150 | 0 | 0 |
| op_margin | float 150 | 0 | 0 |
| fin_missing | int 150 | 0 | 0 |
| neg_equity | int 150 | 0 | 0 |
| country_risk | int 150 | 0 | 0 |
| crc_unclassified | int 150 | 0 | 0 |
| unit_flag | int 150 | 0 | 0 |
| fx_chg_30d | float 150 | 0 | 0 |
| fx_chg_30d_lag30 | float 150 | 0 | 0 |
| late_30d | int 150 | 0 | 0 |

통화 4종: USD 110, EUR 23, JPY 10, CNY 7

## 3. 규칙별 적용 결과
| 규칙 | 적용 결과 |
|---|---|
| 1 통화 | 9종 → 4종, 대응표 밖 표기 0건 |
| 2 숫자 변환 | ar_balance 문자 9건 · 구간 열 문자 4건 → 숫자 |
| 3 결측 | fin_missing=1 47행 · 채운 칸 current_ratio 39, debt_to_equity 34, dso_buyer 39, op_margin 37 |
| 4 단위 의심 | unit_flag=1 1행 |
| 5 자본잠식 | neg_equity=1 2행 (B013, B048) → debt_to_equity 빈칸 유지 |
| 6 국가위험 | crc_unclassified=1 57행 → country_risk=0 |
| 7 환율 | USD 환산 기준 2026-08-31 · lag 관측일 −30일 2026-07-31, −60일 2026-07-02 |

### 2. 문자 → 숫자 변환 (ar_balance)
| buyer_id | 원값 | amt_num |
|---|---|---|
| B005 | ` 195900 ` | 195,900.00 |
| B009 | `CNY 317,000` | 317,000.00 |
| B015 | `7,680` | 7,680.00 |
| B034 | `200,520` | 200,520.00 |
| B043 | `155,200 CNY` | 155,200.00 |
| B083 | `2,200` | 2,200.00 |
| B086 | `EUR 143,620` | 143,620.00 |
| B114 | ` 1458000 ` | 1,458,000.00 |
| B141 | `47.0k` | 47,000.00 |

### 3. 중위수 (채우기 전 150행 중 값이 있는 행)
| 열 | 계산식 | 중위수 | 채운 칸 |
|---|---|---|---|
| current_ratio | 유동자산 ÷ 유동부채 | 1.4218 | 39 |
| debt_to_equity | 총부채 ÷ 자기자본 (자본잠식 제외) | 1.4579 | 34 |
| dso_buyer | 매출채권 ÷ 매출 × 365 | 66.44 | 39 |
| op_margin | 영업이익 ÷ 매출 | 0.0654 | 37 |

### 4. 단위 의심 행
| buyer_id | 통화 | 원 잔액 | ÷1,000 후 | 한도(USD) |
|---|---|---|---|---|
| B072 | EUR | 8,320,000 | 8,320 | 10,000 |

### 7. 환율 (KRW 기준, ref_date 2026-08-31)
| 통화 | USD 환산계수 | fx_chg_30d | fx_chg_30d_lag30 |
|---|---|---|---|
| USD | 1.000000 | -0.0477 | -0.065824 |
| EUR | 1.161703 | -0.0396 | -0.060031 |
| CNY | 0.148818 | -0.0433 | -0.060602 |
| JPY | 0.006260 | -0.0512 | -0.055602 |

## 4. 확인 필요
| buyer_id | amt_num | 구간 합계 | 메모 |
|---|---|---|---|
| B141 | 47,000.00 | 47,030.00 | 잔액 ≠ 구간 합계 |

## 5. 규칙 문서에 없어 기본값으로 정한 것 (사람 확인 필요)
- `pct_*` 분모 = 연체 구간 합계(합이 1). 잔액 0이면 0.
- `avg_days_late` · `late_ratio` · `dispute_ratio`: 인보이스 0건이면 0.
- `dpd_trend` = avg_dpd_last3m − avg_dpd_prev3m. 둘 중 하나라도 비면 0.
- `debt_to_equity` 빈칸 = 자본잠식 행만(규칙 5). 나머지 열 결측 0.
