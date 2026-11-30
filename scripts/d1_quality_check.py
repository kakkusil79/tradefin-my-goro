"""1일차: d1_buyers_raw.xlsx 품질 진단 (읽기 전용 — 값을 고치지 않는다).

실행: uv run python scripts/d1_quality_check.py
결과 보고서: workbench/day1/outputs/d1_quality_report.md 의 숫자는 이 스크립트 출력에서 나왔다.
"""

import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path("data/day1/d1_buyers_raw.xlsx")


def load() -> pd.DataFrame:
    """원본을 dtype=object로 읽는다. Excel이 파일을 잠그면 임시 사본에서 읽는다(원본은 건드리지 않음)."""
    try:
        path = SRC
        open(path, "rb").close()
    except PermissionError:
        path = Path(tempfile.mkdtemp()) / SRC.name
        shutil.copy2(SRC, path)
    df = pd.read_excel(path, sheet_name="buyers", dtype=object)
    df.index = df.index + 2  # 엑셀 행 번호(1행 = 머리글)
    return df


def is_text_number(v) -> bool:
    """숫자여야 할 칸에 들어간 글자(str)인가."""
    return isinstance(v, str)


DATE_PATTERNS = [
    ("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$"),
    ("YYYY.M.D", r"^\d{4}\.\d{1,2}\.\d{1,2}$"),
    ("DD/MM/YYYY", r"^\d{2}/\d{2}/\d{4}$"),
    ("Mon D YYYY", r"^[A-Z][a-z]{2} \d{1,2} \d{4}$"),
]


def date_kind(v) -> str:
    for name, pat in DATE_PATTERNS:
        if re.match(pat, str(v)):
            return name
    return "기타"


def main() -> None:
    df = load()
    print("행 × 열:", df.shape)

    print("\n## 1. 열별 유형 · 결측 · 고유값")
    for c in df.columns:
        types = dict(Counter(type(v).__name__ for v in df[c]))
        print(f"{c:24s} 결측={int(df[c].isna().sum()):3d} 고유={df[c].nunique():3d} 유형={types}")

    print("\n## 2. 중복")
    print("완전 중복 행:", df[df.duplicated(keep=False)][["buyer_id", "buyer_name"]].to_dict("index"))
    dup_id = df[df.buyer_id.duplicated(keep=False)].sort_values("buyer_id")
    print("buyer_id 중복:", dup_id[["buyer_id", "buyer_name"]].to_dict("index"))
    print("buyer_id 고유 수:", df.buyer_id.nunique())

    print("\n## 3. 숫자 열 안의 글자")
    for c in ["ar_balance", "max_dpd_days", "overdue_amount"]:
        m = df[c].map(is_text_number)
        print(c, int(m.sum()), df.loc[m, ["buyer_id", c]].values.tolist())
    print("ar_balance 소수(float):", df.loc[df.ar_balance.map(lambda v: isinstance(v, float) and v == v), ["buyer_id", "ar_balance"]].values.tolist())
    print("overdue_amount 소수(float):", df.loc[df.overdue_amount.map(lambda v: isinstance(v, float) and v == v), ["buyer_id", "overdue_amount"]].values.tolist())
    print("oecd_crc '-' 수:", int((df.oecd_crc == "-").sum()), "국가:", sorted(df.loc[df.oecd_crc == "-", "country_code"].unique()))

    print("\n## 4. 날짜 형식")
    kinds = df.since_date.map(date_kind)
    print(Counter(kinds))
    for k in Counter(kinds):
        print(k, df.since_date[kinds == k].head(3).tolist())
    sl = df.since_date[kinds == "DD/MM/YYYY"]
    print("슬래시: 앞자리>12:", sum(int(v[:2]) > 12 for v in sl), "가운데>12:", sum(int(v[3:5]) > 12 for v in sl),
          "둘 다 ≤12(일/월 모호):", sum(int(v[:2]) <= 12 and int(v[3:5]) <= 12 for v in sl))

    print("\n## 5. 표기 흔들림")
    print("country → country_code:")
    print(df.groupby("country").country_code.unique().to_string())
    print("ar_currency:", Counter(df.ar_currency))
    pt = df.payment_terms_raw
    print("payment_terms_raw 고유:", pt.nunique(), "앞뒤 공백:", int((pt != pt.str.strip()).sum()),
          "공백·대소문자 정리 후 고유:", pt.str.strip().str.lower().nunique())
    print(Counter(pt).most_common())

    print("\n## 6. 범위 · 교차 점검")
    num = {c: pd.to_numeric(df[c], errors="coerce") for c in
           ["ar_balance", "overdue_amount", "max_dpd_days", "pay_score", "debt_to_equity_fy2025", "op_margin_fy2025"]}
    for c, s in num.items():
        print(f"{c}: n={s.count()} min={s.min()} median={s.median()} max={s.max()} 음수={int((s < 0).sum())}")
    print("ar_balance 통화별:", df.assign(ar=num["ar_balance"]).groupby("ar_currency").ar.agg(["count", "median", "max"]).to_dict("index"))
    print("overdue > ar_balance:", int((num["overdue_amount"] > num["ar_balance"]).sum()))
    print("pay_score < 50:", df.loc[num["pay_score"] < 50, ["buyer_id", "pay_score", "max_dpd_days"]].values.tolist())
    print("D/E 음수(자본잠식):", df.loc[num["debt_to_equity_fy2025"] < 0, ["buyer_id", "debt_to_equity_fy2025"]].values.tolist())
    print("industry 결측:", df.loc[df.industry.isna(), ["buyer_id", "segment", "buyer_type"]].values.tolist())
    print("segment × buyer_type:\n", pd.crosstab(df.segment, df.buyer_type))
    nr = df.fin_summary_text.str.contains("not received")
    print("재무제표 미수령:", int(nr.sum()), "/ 일부 항목 미공개:", int(df.fin_summary_text.str.contains("not disclosed").sum()))


if __name__ == "__main__":
    main()
