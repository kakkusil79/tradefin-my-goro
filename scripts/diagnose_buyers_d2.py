"""2일차: d2_start.xlsx buyers 시트 진단 (읽기 전용 — 원본을 수정하지 않는다).

실행: uv run python scripts/diagnose_buyers_d2.py
결과는 화면에 출력만 한다. 정리된 표는 workbench/day2/outputs/buyers_diagnosis.md.
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/checkpoints/d2_start.xlsx"
BUCKETS = ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN = ["current_assets", "current_liabilities", "total_liabilities", "equity",
       "accounts_receivable", "revenue", "operating_income"]


def to_num(v):
    """'CNY 317,000' · ' 195900 ' · '47.0k' 같은 원천 표기를 숫자로 바꾼다(진단용)."""
    if isinstance(v, str):
        s = v.strip().lower()
        mult = 1000 if s.endswith("k") else 1
        s = re.sub(r"[^0-9.\-]", "", s)
        return float(s) * mult
    return float(v)


def main():
    df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
    print(f"shape: {df.shape}\n")

    # 1) 열별 타입 · 결측 · 고유값 수
    rows = []
    for c in df.columns:
        s = df[c]
        types = s.dropna().map(lambda v: type(v).__name__).value_counts().to_dict()
        rows.append({"column": c, "types": types, "null": int(s.isna().sum()),
                     "nunique": s.nunique()})
    print(pd.DataFrame(rows).to_string(index=False), "\n")

    # 2) 표기 종류
    for c in ["region", "payment_method", "oecd_crc", "currency"]:
        print(f"[{c}]", df[c].map(repr).value_counts().to_dict())
    print("country→region 1:1 위반:",
          int((df.groupby("country_code")["region"].nunique() > 1).sum()))

    # 3) 금액 열의 문자 값
    for c in ["ar_balance"] + BUCKETS:
        m = df[c].map(lambda v: isinstance(v, str))
        if m.any():
            print(f"\n[{c}] 문자 {int(m.sum())}건")
            print(df.loc[m, ["buyer_id", "currency", c]].to_string(index=False))

    # 4) 검산: ar_balance ≟ 연령 구간 합계
    n = df.copy()
    for c in ["ar_balance"] + BUCKETS:
        n[c] = n[c].map(to_num)
    n["bucket_sum"] = n[BUCKETS].sum(axis=1)
    bad = n[(n["bucket_sum"] - n["ar_balance"]).abs() > 0.5]
    print(f"\n잔액 ≠ 구간 합계: {len(bad)}건")
    print(bad[["buyer_id", "currency", "ar_balance", "bucket_sum"]].to_string(index=False))

    # 5) 구조적 결측 확인
    inv0 = df["invoices_12m"] == 0
    print("\navg_days_late_12m 결측 == invoices_12m 0:",
          bool((df["avg_days_late_12m"].isna() == inv0).all()))

    # 6) 극단 연체 · 자본잠식 · 라벨
    long_ = df[df["max_dpd"] > 90]
    print("\nmax_dpd > 90:")
    print(long_[["buyer_id", "max_dpd", "avg_days_late_12m", "ar_91p", "late_30d"]].to_string(index=False))
    eq = pd.to_numeric(df["equity"])
    print("\n자본잠식(equity ≤ 0):", df.loc[eq <= 0, "buyer_id"].tolist())
    print("late_30d 분포:", df["late_30d"].value_counts().to_dict())

    # 7) 재무 결측 패턴
    k = df[FIN].isna().sum(axis=1)
    print(f"\n재무 7항목: 모두 있음 {(k == 0).sum()} / 모두 없음 {(k == 7).sum()} / 일부 없음 {((k > 0) & (k < 7)).sum()}")


if __name__ == "__main__":
    main()
