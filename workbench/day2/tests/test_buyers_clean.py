"""2일차: d2_buyers_clean.csv 검증 테스트.

실행: uv run pytest workbench/day2/tests -q
(먼저 uv run python scripts/clean_buyers.py 로 결과 파일을 만든다)
"""
from pathlib import Path

import pandas as pd
import pytest

CLEAN = Path("workbench/day2/outputs/d2_buyers_clean.csv")


@pytest.fixture(scope="module")
def df():
    assert CLEAN.exists(), f"{CLEAN} 없음 — scripts/clean_buyers.py 를 먼저 실행"
    return pd.read_csv(CLEAN, encoding="utf-8-sig")


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df["buyer_id"].notna().all()
    assert df["buyer_id"].is_unique
    assert df.columns[0] == "buyer_id"


def test_currency_four_kinds(df):
    assert set(df["ccy_clean"]) == {"USD", "EUR", "JPY", "CNY"}


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amount_non_negative(df, col):
    assert pd.api.types.is_numeric_dtype(df[col]), f"{col}이 숫자형이 아님"
    assert df[col].notna().all()
    assert (df[col] >= 0).all(), df.loc[df[col] < 0, ["buyer_id", col]]


def test_b072_unit_flag(df):
    row = df.set_index("buyer_id").loc["B072"]
    assert row["unit_flag"] == 1
    assert row["amt_num"] == pytest.approx(8320)  # 8,320,000 ÷ 1,000
    # 단위 의심은 B072 한 건뿐이어야 한다(규칙 4, 2026-12-01 진단)
    assert df.loc[df["unit_flag"] == 1, "buyer_id"].tolist() == ["B072"]
