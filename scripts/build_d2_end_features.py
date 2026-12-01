"""2일차 마무리 특성표 — 정제 바이어 + 미납 · 누적연체 + 30일 뉴스 점수.

기준일 REF = 2026-08-31, 뉴스 창 (2026-08-01, 2026-08-31]  (8/1 제외, 8/31 포함)

입력
  workbench/day2/outputs/d2_buyers_clean.csv   실습 A 결과(150행, buyer_id … fx_chg_30d_lag30, late_30d)
  data/checkpoints/d2_start.xlsx
    - buyer_features_raw  ref_date == 2026-08-31 행만 → cum_dpd_days, overdue_amount, overdue_ccy
    - fx_at_ref           ref_date == 2026-08-31 → 통화별 KRW 환율 (JPY는 100엔 단위)
  data/checkpoints/d2_news.csv                 뉴스 원문(날짜 · buyer_id)
  workbench/day2/outputs/news_scored.jsonl     뉴스 점수(news_sent_0_10)

계산
  overdue_usd        = overdue_amount × (krw_close / 단위) ÷ USD krw_close      (단위: JPY100 → 100, 그 외 1)
  news_cnt_30d       = 창 안 뉴스 건수
  news_sent_0_10_30d = 창 안 점수 평균           (뉴스 없음 → 5)
  news_sent_min_30d  = 창 안 점수 최솟값         (뉴스 없음 → 5, 중립값으로 채움)
  news_risk_30d      = 10 − news_sent_0_10_30d
  no_news_flag       = 창 안 뉴스가 0건이면 1

출력: workbench/day2/outputs/d2_end_features.csv (32열, buyer_id 첫 열 · late_30d 끝 열)
실행: uv run python scripts/build_d2_end_features.py
"""

import json
from pathlib import Path

import pandas as pd

REF = pd.Timestamp("2026-08-31")
WIN_START = pd.Timestamp("2026-08-01")  # 창 시작(제외)
NEUTRAL = 5

CLEAN = Path("workbench/day2/outputs/d2_buyers_clean.csv")
START = Path("data/checkpoints/d2_start.xlsx")
NEWS = Path("data/checkpoints/d2_news.csv")
SCORED = Path("workbench/day2/outputs/news_scored.jsonl")
OUT = Path("workbench/day2/outputs/d2_end_features.csv")

NEW_COLS = ["overdue_usd", "cum_dpd_days", "news_cnt_30d", "news_sent_0_10_30d",
            "news_sent_min_30d", "news_risk_30d", "no_news_flag"]


def fx_per_unit_krw() -> dict:
    """기준일 통화 1단위당 원화. JPY100(100엔당 원화)은 100으로 나눠 JPY 1엔당으로."""
    fx = pd.read_excel(START, sheet_name="fx_at_ref")
    fx = fx[pd.to_datetime(fx["ref_date"]) == REF]
    rate = {}
    for _, r in fx.iterrows():
        if r["ccy"] == "JPY100":
            assert r["unit"] == "KRW per 100 JPY", r["unit"]
            rate["JPY"] = r["krw_close"] / 100
        else:
            assert r["unit"] == f"KRW per 1 {r['ccy']}", r["unit"]
            rate[r["ccy"]] = r["krw_close"]
    return rate


def overdue_features() -> pd.DataFrame:
    bf = pd.read_excel(START, sheet_name="buyer_features_raw")
    bf = bf[pd.to_datetime(bf["ref_date"]) == REF].copy()
    assert len(bf) == 150 and bf["buyer_id"].is_unique, "buyer_features_raw 08-31 행이 150개 · 고유가 아님"

    rate = fx_per_unit_krw()
    unknown = set(bf["overdue_ccy"]) - set(rate)
    assert not unknown, f"환율 없는 통화: {unknown}"
    bf["overdue_usd"] = (bf["overdue_amount"] * bf["overdue_ccy"].map(rate) / rate["USD"]).round(2)
    return bf[["buyer_id", "overdue_usd", "cum_dpd_days"]]


def news_features() -> pd.DataFrame:
    news = pd.read_csv(NEWS, encoding="utf-8-sig", parse_dates=["date"])
    win = news[(news["date"] > WIN_START) & (news["date"] <= REF)]

    # 검사: 창 안에 9월 기사 0건 (기준일 뒤 정보가 섞이지 않았는지)
    sept = win[win["date"].dt.month == 9]
    assert len(sept) == 0, f"9월 기사 {len(sept)}건이 창에 섞임"
    assert win["date"].min() > WIN_START and win["date"].max() <= REF

    scores = pd.DataFrame([json.loads(l) for l in SCORED.read_text(encoding="utf-8").splitlines()])
    unscored = set(win["news_id"]) - set(scores["news_id"])
    assert not unscored, f"창 안인데 점수 없는 뉴스: {sorted(unscored)}"

    win = win.merge(scores[["news_id", "news_sent_0_10"]], on="news_id", how="left", validate="1:1")
    g = win.groupby("buyer_id")["news_sent_0_10"].agg(
        news_cnt_30d="count", news_sent_0_10_30d="mean", news_sent_min_30d="min").reset_index()
    print(f"창 (2026-08-01, 2026-08-31]: 뉴스 {len(win)}건 · 바이어 {len(g)}곳 · "
          f"날짜 {win['date'].min():%Y-%m-%d}~{win['date'].max():%Y-%m-%d} · 9월 기사 {len(sept)}건")
    return g


def main() -> None:
    clean = pd.read_csv(CLEAN)
    base_cols = [c for c in clean.columns if c != "late_30d"]
    assert base_cols[0] == "buyer_id" and base_cols[-1] == "fx_chg_30d_lag30"

    df = (clean.merge(overdue_features(), on="buyer_id", how="left", validate="1:1")
               .merge(news_features(), on="buyer_id", how="left", validate="1:1"))

    df["no_news_flag"] = df["news_cnt_30d"].isna().astype(int)
    df["news_cnt_30d"] = df["news_cnt_30d"].fillna(0).astype(int)
    df["news_sent_0_10_30d"] = df["news_sent_0_10_30d"].fillna(NEUTRAL).round(4)
    df["news_sent_min_30d"] = df["news_sent_min_30d"].fillna(NEUTRAL).astype(int)
    df["news_risk_30d"] = (10 - df["news_sent_0_10_30d"]).round(4)

    df = df[base_cols + NEW_COLS + ["late_30d"]]

    # 검사
    assert len(df) == 150, f"행 수 {len(df)} ≠ 150"
    assert df["buyer_id"].is_unique, "buyer_id 중복"
    assert df.shape[1] == 32, f"열 수 {df.shape[1]} ≠ 32"
    assert df.columns[0] == "buyer_id" and df.columns[-1] == "late_30d"
    assert df[NEW_COLS].notna().all().all(), f"새 열에 빈 값: {df[NEW_COLS].isna().sum().to_dict()}"
    assert ((df["no_news_flag"] == 1) == (df["news_cnt_30d"] == 0)).all()

    df.to_csv(OUT, index=False, encoding="utf-8")
    print(f"저장: {OUT} · {df.shape[0]}행 × {df.shape[1]}열 · buyer_id 고유 · 검사 통과")
    print(f"no_news_flag=1: {df['no_news_flag'].sum()}곳 · overdue_usd>0: {(df['overdue_usd'] > 0).sum()}곳 "
          f"(합계 {df['overdue_usd'].sum():,.2f} USD)")


if __name__ == "__main__":
    main()
