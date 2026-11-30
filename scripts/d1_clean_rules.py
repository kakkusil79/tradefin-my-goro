"""1일차: 바이어 원본 → 분석용 표 (메모리에서만 만든다 · 원본 파일에는 쓰지 않는다).

규칙은 workbench/day1/outputs/d1_quality_report.md 의 진단을 그대로 옮긴 것이다.
추측이 필요한 값은 채우지 않고 빈칸(NaN) + '확인필요' 표시로 남긴다.

사용: from d1_clean_rules import build_analysis_table
      df = build_analysis_table()      # 저장소 맨 위 폴더에서 실행
점검: uv run python scripts/d1_clean_rules.py
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path("data/day1/d1_buyers_raw.xlsx")
CODE_TABLE = Path("workbench/day1/outputs/d1_code_table.csv")
REVIEW = "검토 필요"

# 규칙 4: 통화 표기 → 코드 4종. '¥'는 엔/위안 모두 쓰는 기호라 정하지 않는다.
CCY_MAP = {"USD": "USD", "usd": "USD", "US$": "USD", "EUR": "EUR", "€": "EUR", "JPY": "JPY", "CNY": "CNY"}

DATE_FORMATS = [  # 규칙 6: since_date 형식 4종 (슬래시형은 DD/MM — 진단 §2-3 근거)
    (r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"),
    (r"^\d{4}\.\d{1,2}\.\d{1,2}$", "%Y.%m.%d"),
    (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
    (r"^[A-Z][a-z]{2} \d{1,2} \d{4}$", "%b %d %Y"),
]


def _read_raw() -> pd.DataFrame:
    """원본을 글자 그대로 읽는다. Excel이 잠그면 임시 사본에서 읽는다."""
    path = SRC
    try:
        open(path, "rb").close()
    except PermissionError:
        path = Path(tempfile.mkdtemp()) / SRC.name
        shutil.copy2(SRC, path)
    return pd.read_excel(path, sheet_name="buyers", dtype=object)


def parse_dpd(v):
    """규칙 2: 연체일. 숫자 + 단위(일 · days)만 숫자로, '-' · '확인중'은 NaN."""
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    m = re.fullmatch(r"\s*(\d+)\s*(일|days?)?\s*", str(v))
    return float(m.group(1)) if m else np.nan


def parse_amount(v):
    """규칙 5: 금액. 쉼표 · 'USD' 접두 · 'k'(×1,000)만 숫자로. '약 …' 어림수 · 빈칸은 NaN."""
    if isinstance(v, (int, float)):
        return float(v) if not pd.isna(v) else np.nan
    s = str(v).strip().replace(",", "")
    s = re.sub(r"^(USD|US\$)\s*", "", s)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(k)?", s, flags=re.I)
    if not m:
        return np.nan
    return float(m.group(1)) * (1000 if m.group(2) else 1)


def parse_date(v):
    s = str(v).strip()
    for pat, fmt in DATE_FORMATS:
        if re.match(pat, s):
            return pd.to_datetime(s, format=fmt)
    return pd.NaT


def build_analysis_table() -> pd.DataFrame:
    raw = _read_raw()

    # 규칙 1: buyer_id 중복 → 첫 행만 (153 → 150)
    df = raw.drop_duplicates("buyer_id", keep="first").reset_index(drop=True)

    # 규칙 2 · 3: 연체일 · 연체 여부 (연체일 미상은 연체 여부도 NaN → 비율 분모에서 빠짐)
    df["dpd"] = df["max_dpd_days"].map(parse_dpd)
    df["dpd_확인필요"] = df["dpd"].isna()
    df["is_overdue"] = np.where(df["dpd"].isna(), np.nan, (df["dpd"] > 0).astype(float))

    # 규칙 3: 결제방식 — 원래 표기(공백 포함) 그대로 매핑표와 연결
    codes = pd.read_csv(CODE_TABLE, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    m = dict(zip(codes["원래 표기"], codes["표준 코드"]))
    conf = dict(zip(codes["원래 표기"], codes["확신(높음/낮음)"]))
    df["pay_method"] = df["payment_terms_raw"].map(m)
    df["pay_method_확신"] = df["payment_terms_raw"].map(conf)
    missing = df.loc[df["pay_method"].isna(), "payment_terms_raw"].unique()
    if len(missing):
        raise ValueError(f"매핑표에 없는 결제조건 표기: {list(missing)}")

    # 규칙 4: 통화
    df["ccy"] = df["ar_currency"].map(CCY_MAP)
    df["ccy_확인필요"] = df["ccy"].isna()

    # 규칙 5: 금액
    df["ar_balance_num"] = df["ar_balance"].map(parse_amount)
    df["overdue_amount_num"] = df["overdue_amount"].map(parse_amount)

    # 규칙 6: 날짜
    df["since"] = df["since_date"].map(parse_date)

    # oecd_crc: '-'(분류 대상 아님)는 0이 아니므로 숫자 열은 NaN + 표시 열
    df["oecd_crc_num"] = pd.to_numeric(df["oecd_crc"], errors="coerce")
    df["oecd_분류대상아님"] = df["oecd_crc"].eq("-")
    return df


def check(df: pd.DataFrame) -> None:
    print("행 수:", len(df), "/ 고유 buyer_id:", df["buyer_id"].nunique())
    print("연체일 확인필요:", df.loc[df["dpd_확인필요"], ["buyer_id", "max_dpd_days"]].values.tolist())
    print("연체 바이어:", int(df["is_overdue"].sum()), "/ 연체일 아는 바이어:", int(df["is_overdue"].notna().sum()))
    print("결제방식:", df["pay_method"].value_counts().to_dict())
    print("통화 확인필요:", df.loc[df["ccy_확인필요"], ["buyer_id", "ar_currency"]].values.tolist())
    print("금액 NaN(ar_balance):", df.loc[df["ar_balance_num"].isna(), ["buyer_id", "ar_balance"]].values.tolist())
    print("금액 NaN(overdue):", df.loc[df["overdue_amount_num"].isna(), ["buyer_id", "overdue_amount"]].values.tolist())
    print("날짜 변환 실패:", int(df["since"].isna().sum()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    check(build_analysis_table())
