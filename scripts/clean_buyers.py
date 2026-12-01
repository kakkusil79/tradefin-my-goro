"""2일차: buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1–7칸을 코드로 옮긴 것.

실행: uv run python scripts/clean_buyers.py
입력(읽기만): data/checkpoints/d2_start.xlsx (buyers, fx_at_ref) · data/checkpoints/fx_krw_daily.csv
출력: workbench/day2/outputs/d2_buyers_clean.csv · workbench/day2/outputs/dq_report.md
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = Path("data/checkpoints/d2_start.xlsx")
FX_DAILY = Path("data/checkpoints/fx_krw_daily.csv")
OUT = Path("workbench/day2/outputs")
ASOF = pd.Timestamp("2026-08-31")

BUCKETS = ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN_FLAG_COLS = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
RATIO_COLS = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]
OUT_COLS = [
    "buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd",
    "pct_current", "pct_ar_31p", "pct_91plus", "max_dpd", "avg_days_late",
    "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio", "debt_to_equity",
    "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
    "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d",
]

# 규칙 1. 통화 대응표 (map_ccy 시트는 행이 비어 있어 규칙 문서의 표를 쓴다)
CCY_MAP = {"USD": "USD", "US$": "USD", "usd": "USD",
           "EUR": "EUR", "euro": "EUR",
           "JPY": "JPY", "yen": "JPY",
           "CNY": "CNY", "RMB": "CNY"}
# fx 자료의 통화 코드 / 1통화당 몇 단위인지 (엔화는 100엔 단위)
FX_CODE = {"USD": "USD", "EUR": "EUR", "CNY": "CNY", "JPY": "JPY100"}
FX_PER = {"USD": 1, "EUR": 1, "CNY": 1, "JPY": 100}
FX_DAILY_COL = {"USD": "usd_krw", "EUR": "eur_krw", "CNY": "cny_krw", "JPY": "jpy100_krw"}


def to_num(v):
    """규칙 2: 공백 · 콤마 · 통화 문자 제거, 끝이 k면 ×1,000."""
    if isinstance(v, str):
        s = v.strip().lower()
        mult = 1000 if s.endswith("k") else 1
        s = re.sub(r"[^0-9.\-]", "", s)
        return float(s) * mult
    return float(v)


def safe_div(a, b):
    """분모가 0 또는 빈칸이면 빈칸."""
    a, b = pd.to_numeric(a), pd.to_numeric(b)
    return (a / b).where(b.notna() & (b != 0))


def fx_on_or_before(fx, day, col):
    """그날 관측값이 없으면 직전 관측일 값 (규칙 7)."""
    row = fx[fx["date"] <= day].iloc[-1]
    return row[col], row["date"]


def profile(df, cols):
    """전·후 비교용: 타입 · 결측 · 문자 값 수."""
    rows = []
    for c in cols:
        s = df[c]
        types = s.dropna().map(lambda v: type(v).__name__).value_counts().to_dict()
        n_str = int(s.map(lambda v: isinstance(v, str)).sum())
        rows.append((c, ", ".join(f"{k} {v}" for k, v in types.items()), int(s.isna().sum()), n_str))
    return rows


def md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(lines)


def main():
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
    fx_ref = pd.read_excel(SRC, sheet_name="fx_at_ref")
    fx_ref = fx_ref[pd.to_datetime(fx_ref["ref_date"]) == ASOF].set_index("ccy")
    fx_daily = pd.read_csv(FX_DAILY, encoding="utf-8-sig", parse_dates=["date"]).sort_values("date")
    assert len(raw) == 150, len(raw)
    df = raw.copy()

    # ── 규칙 1. 통화 ──
    unknown = set(df["currency"]) - set(CCY_MAP)
    if unknown:
        raise ValueError(f"대응표에 없는 통화 표기: {unknown}")
    df["ccy_clean"] = df["currency"].map(CCY_MAP)

    # ── 규칙 2. 숫자 변환 ──
    for c in ["ar_balance"] + BUCKETS:
        df[c] = df[c].map(to_num)

    # ── 규칙 7-①. 기준일 환율로 USD 환산 ──
    usd_krw = fx_ref.loc["USD", "krw_close"]
    to_usd = {c: fx_ref.loc[FX_CODE[c], "krw_close"] / FX_PER[c] / usd_krw for c in FX_CODE}
    df["usd_rate"] = df["ccy_clean"].map(to_usd)

    # ── 규칙 4. 단위 의심: USD 잔액 > 한도 × 10 → unit_flag=1, ÷1,000 ──
    bal_usd_before = df["ar_balance"] * df["usd_rate"]
    df["unit_flag"] = (bal_usd_before > df["credit_limit_usd"].astype(float) * 10).astype(int)
    df["amt_num"] = np.where(df["unit_flag"] == 1, df["ar_balance"] / 1000, df["ar_balance"])
    df["ar_balance_usd"] = (df["amt_num"] * df["usd_rate"]).round(2)

    # 연체 구성비: 분모 = 구간 합계(합이 1이 되게), 잔액 0이면 0
    bsum = df[BUCKETS].sum(axis=1)
    df["pct_current"] = safe_div(df["ar_current"], bsum).fillna(0)
    df["pct_ar_31p"] = safe_div(df[["ar_31_60", "ar_61_90", "ar_91p"]].sum(axis=1), bsum).fillna(0)
    df["pct_91plus"] = safe_div(df["ar_91p"], bsum).fillna(0)

    # 결제 행태: 인보이스 0건이면 0 (사전: 지연 건 없으면 0)
    inv = pd.to_numeric(df["invoices_12m"])
    df["avg_days_late"] = pd.to_numeric(df["avg_days_late_12m"]).fillna(0)
    df["late_ratio"] = safe_div(df["late_invoices_12m"], inv).fillna(0)
    df["dispute_ratio"] = safe_div(df["dispute_cnt_12m"], inv).fillna(0)
    last3, prev3 = pd.to_numeric(df["avg_dpd_last3m"]), pd.to_numeric(df["avg_dpd_prev3m"])
    df["dpd_trend"] = (last3 - prev3).fillna(0)  # 두 창 중 하나라도 비면 0(변화 판단 불가)

    # ── 규칙 5. 자본잠식 ──
    fin = df[FIN_FLAG_COLS + ["accounts_receivable", "operating_income"]].apply(pd.to_numeric)
    df["neg_equity"] = (fin["equity"] <= 0).astype(int)

    # ── 규칙 3. 결측: 플래그 → 비율 계산 → 비율 열 중위수 채우기 ──
    df["fin_missing"] = fin[FIN_FLAG_COLS].isna().any(axis=1).astype(int)
    df["current_ratio"] = safe_div(fin["current_assets"], fin["current_liabilities"])
    df["debt_to_equity"] = safe_div(fin["total_liabilities"], fin["equity"]).where(df["neg_equity"] == 0)
    df["dso_buyer"] = safe_div(fin["accounts_receivable"], fin["revenue"]) * 365
    df["op_margin"] = safe_div(fin["operating_income"], fin["revenue"])
    medians, filled = {}, {}
    for c in RATIO_COLS:
        medians[c] = df[c].median()  # 채우기 전 150행에서 값이 있는 행의 중위수
        target = df[c].isna() & ~((c == "debt_to_equity") & (df["neg_equity"] == 1))
        filled[c] = int(target.sum())
        df.loc[target, c] = medians[c]

    # ── 규칙 6. 국가위험 ──
    crc = df["oecd_crc"].map(lambda v: np.nan if (pd.isna(v) or str(v).strip() in {"-", ""}) else int(v))
    df["crc_unclassified"] = crc.isna().astype(int)
    df["country_risk"] = crc.fillna(0).astype(int)

    # ── 규칙 7-②③. 환율 변화 ──
    df["fx_chg_30d"] = df["ccy_clean"].map({c: fx_ref.loc[FX_CODE[c], "chg_30d"] for c in FX_CODE})
    d30, d60 = ASOF - pd.Timedelta(days=30), ASOF - pd.Timedelta(days=60)
    lag, lag_dates = {}, {}
    for c, col in FX_DAILY_COL.items():
        r30, t30 = fx_on_or_before(fx_daily, d30, col)
        r60, t60 = fx_on_or_before(fx_daily, d60, col)
        lag[c] = r30 / r60 - 1
        lag_dates = {"−30일": t30.date(), "−60일": t60.date()}
    df["fx_chg_30d_lag30"] = df["ccy_clean"].map(lag).round(6)

    out = df[OUT_COLS].copy()
    for c in ["max_dpd", "late_30d"]:
        out[c] = pd.to_numeric(out[c]).astype(int)

    # ── 점검 ──
    assert len(out) == 150 and out["buyer_id"].is_unique
    assert list(out.columns) == OUT_COLS and out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d"
    na = out.isna().sum()
    assert set(na[na > 0].index) <= {"debt_to_equity"}, na[na > 0]
    assert na["debt_to_equity"] == out["neg_equity"].sum()

    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "d2_buyers_clean.csv", index=False, encoding="utf-8-sig")

    # ── 전·후 비교 보고서 ──
    before = profile(raw, ["currency", "ar_balance"] + BUCKETS + ["oecd_crc", "avg_days_late_12m"] + FIN_FLAG_COLS)
    after = profile(out, OUT_COLS)
    unit_rows = df.loc[df["unit_flag"] == 1, ["buyer_id", "ccy_clean", "ar_balance", "amt_num", "credit_limit_usd"]]
    str_rows = raw.loc[raw["ar_balance"].map(lambda v: isinstance(v, str)), ["buyer_id", "ar_balance"]]
    str_rows = str_rows.assign(amt_num=df.loc[str_rows.index, "amt_num"])
    mism = df[(df[BUCKETS].sum(axis=1) - df["amt_num"]).abs() > 0.5]

    rep = [
        "# 2일차 · buyers 정제 전·후 비교 (dq_report)", "",
        f"- 입력(읽기만): `{SRC.as_posix()}` buyers · fx_at_ref(ref_date {ASOF.date()}) · `{FX_DAILY.as_posix()}`",
        "- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`",
        f"- 출력: `workbench/day2/outputs/d2_buyers_clean.csv` — {len(out)}행 × {out.shape[1]}열", "",
        "## 1. 정제 전 (원본 주요 열)",
        md_table(["열", "값 타입", "결측", "문자 값"], before), "",
        f"통화 표기 {raw['currency'].nunique()}종: " + ", ".join(f"{k} {v}" for k, v in raw["currency"].value_counts().items()), "",
        "## 2. 정제 후 (결과 열)",
        md_table(["열", "값 타입", "결측", "문자 값"], after), "",
        f"통화 {out['ccy_clean'].nunique()}종: " + ", ".join(f"{k} {v}" for k, v in out["ccy_clean"].value_counts().items()), "",
        "## 3. 규칙별 적용 결과",
        md_table(["규칙", "적용 결과"], [
            ("1 통화", f"9종 → 4종, 대응표 밖 표기 0건"),
            ("2 숫자 변환", f"ar_balance 문자 {len(str_rows)}건 · 구간 열 문자 {int(sum(raw[c].map(lambda v: isinstance(v, str)).sum() for c in BUCKETS))}건 → 숫자"),
            ("3 결측", f"fin_missing=1 {int(out['fin_missing'].sum())}행 · 채운 칸 " + ", ".join(f"{c} {filled[c]}" for c in RATIO_COLS)),
            ("4 단위 의심", f"unit_flag=1 {int(out['unit_flag'].sum())}행"),
            ("5 자본잠식", f"neg_equity=1 {int(out['neg_equity'].sum())}행 ({', '.join(df.loc[df['neg_equity'] == 1, 'buyer_id'])}) → debt_to_equity 빈칸 유지"),
            ("6 국가위험", f"crc_unclassified=1 {int(out['crc_unclassified'].sum())}행 → country_risk=0"),
            ("7 환율", f"USD 환산 기준 {ASOF.date()} · lag 관측일 −30일 {lag_dates['−30일']}, −60일 {lag_dates['−60일']}"),
        ]), "",
        "### 2. 문자 → 숫자 변환 (ar_balance)",
        md_table(["buyer_id", "원값", "amt_num"], [(r.buyer_id, f"`{r.ar_balance}`", f"{r.amt_num:,.2f}") for r in str_rows.itertuples()]), "",
        "### 3. 중위수 (채우기 전 150행 중 값이 있는 행)",
        md_table(["열", "계산식", "중위수", "채운 칸"], [
            ("current_ratio", "유동자산 ÷ 유동부채", f"{medians['current_ratio']:.4f}", filled["current_ratio"]),
            ("debt_to_equity", "총부채 ÷ 자기자본 (자본잠식 제외)", f"{medians['debt_to_equity']:.4f}", filled["debt_to_equity"]),
            ("dso_buyer", "매출채권 ÷ 매출 × 365", f"{medians['dso_buyer']:.2f}", filled["dso_buyer"]),
            ("op_margin", "영업이익 ÷ 매출", f"{medians['op_margin']:.4f}", filled["op_margin"]),
        ]), "",
        "### 4. 단위 의심 행",
        md_table(["buyer_id", "통화", "원 잔액", "÷1,000 후", "한도(USD)"],
                 [(r.buyer_id, r.ccy_clean, f"{r.ar_balance:,.0f}", f"{r.amt_num:,.0f}", f"{int(r.credit_limit_usd):,}") for r in unit_rows.itertuples()]), "",
        "### 7. 환율 (KRW 기준, ref_date 2026-08-31)",
        md_table(["통화", "USD 환산계수", "fx_chg_30d", "fx_chg_30d_lag30"],
                 [(c, f"{to_usd[c]:.6f}", f"{fx_ref.loc[FX_CODE[c], 'chg_30d']:.4f}", f"{lag[c]:.6f}") for c in FX_CODE]), "",
        "## 4. 확인 필요",
        md_table(["buyer_id", "amt_num", "구간 합계", "메모"],
                 [(r.buyer_id, f"{r.amt_num:,.2f}", f"{sum(getattr(r, b) for b in BUCKETS):,.2f}", "잔액 ≠ 구간 합계") for r in mism.itertuples()]), "",
        "## 5. 규칙 문서에 없어 기본값으로 정한 것 (사람 확인 필요)",
        "- `pct_*` 분모 = 연체 구간 합계(합이 1). 잔액 0이면 0.",
        "- `avg_days_late` · `late_ratio` · `dispute_ratio`: 인보이스 0건이면 0.",
        "- `dpd_trend` = avg_dpd_last3m − avg_dpd_prev3m. 둘 중 하나라도 비면 0.",
        "- `debt_to_equity` 빈칸 = 자본잠식 행만(규칙 5). 나머지 열 결측 0.",
    ]
    (OUT / "dq_report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print(f"저장: {OUT / 'd2_buyers_clean.csv'} {out.shape}, {OUT / 'dq_report.md'}")
    print("결측:", na[na > 0].to_dict())


if __name__ == "__main__":
    main()
