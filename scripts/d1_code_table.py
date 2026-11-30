"""1일차: payment_terms_raw 표기 → 표준 결제조건 코드 7종 매핑표 (원본은 읽기만 한다).

실행: uv run python scripts/d1_code_table.py
결과: workbench/day1/outputs/d1_code_table.csv (utf-8-sig)

규칙은 위에서부터 차례로 본다. 처음 맞는 규칙 하나로 정한다.
판단이 애매하면 '검토 필요'로 두고 추측하지 않는다.
"""

import csv
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path("data/day1/d1_buyers_raw.xlsx")
OUT = Path("workbench/day1/outputs/d1_code_table.csv")
REVIEW = "검토 필요"

# (정규식 — 공백 정리 · 소문자 표기에 적용, 표준 코드, 판단 근거, 확신)
RULES = [
    # 1) 분할 조건: 비율이 30/70이 아니면 표준 코드가 없으므로 검토
    (r"^10% t/t advance \+ 90% o/a 90 days$", REVIEW,
     "'10% advance + 90% O/A' — 선수 10%·외상 90%라 30/70 분할과 비율이 다르고 7종 중 맞는 코드 없음", "낮음"),
    (r"30% t/t advance.*70%", "TT_SPLIT_30_70",
     "'30% T/T advance' + '70% … after B/L' — 선수 30%·잔금 70% 명시", "높음"),
    (r"^t/t 30[/:]70$", "TT_SPLIT_30_70",
     "'30/70'(또는 '30:70') — 비율은 맞으나 어느 쪽이 선수금인지·잔금 기한은 미기재(관행상 30% 선수)", "낮음"),
    # 2) 선수금
    (r"^100% t/t before shipment$", "TT_ADV", "'100%' + 'before shipment' — 선적 전 전액 송금", "높음"),
    (r"^t/t in advance$", "TT_ADV", "'in advance' — 선수 송금", "높음"),
    # 3) 신용장
    (r"^(confirmed |irrevocable )?l/?c at sight$", "LC_SIGHT", "'L/C'(또는 'LC') + 'at sight' — 일람불 신용장", "높음"),
    (r"^신용장 일람불$", "LC_SIGHT", "'신용장' + '일람불'", "높음"),
    (r"^usance l/c \d+ days$", "LC_USANCE", "'usance' + 'L/C' — 기한부 신용장", "높음"),
    (r"^l/c \d+ days$", "LC_USANCE", "'L/C' + 'N days' — 일람불이 아닌 기간 지정 신용장(usance 단어는 없음)", "높음"),
    # 4) 추심
    (r"^d/p( at sight| sight)?$|^dp sight$", "DP", "'D/P'(또는 'DP') — 지급인도", "높음"),
    (r"^documents against acceptance \d+ days$", "DA", "'Documents against acceptance' — 인수인도", "높음"),
    (r"^d/?a ?\d+( days)?( after b/l)?$", "DA", "'D/A'(또는 'DA') + 기간 — 인수인도", "높음"),
    # 5) 외상(사후송금)
    (r"^o/?a ?\d+( days)?$|^\d+ days o/a$", "OA", "'O/A'(또는 'OA') + 기간 — 사후송금(open account)", "높음"),
    (r"open (account|acct)", "OA", "'open account'(또는 'open acct') — 사후송금", "높음"),
    (r"^net 30 days after receipt of invoice$", "OA", "'Net 30 days after receipt of invoice' — 송장 받은 뒤 30일 내 지급(외상)", "높음"),
    (r"^net \d+$", "OA", "'Net N' — 송장 후 N일 내 지급하는 외상 관행 표기(기산점 미기재)", "높음"),
    (r"^t/t \d+ ?days after b/l$", "OA",
     "'T/T' + 'N days after B/L' — 선적 후 N일에 송금하는 사후송금(T/T는 송금 수단일 뿐)", "높음"),
    (r"^t/t \d+ ?days$", "OA",
     "'T/T' + 'N days' — 기간이 있어 선수금은 아님. 다만 기산점(B/L·송장)이 없음", "낮음"),
    # 6) 시점 없는 T/T
    (r"^t/?t$", REVIEW, "'TT'만 있음 — 송금 수단만 적혀 선수금(TT_ADV)인지 사후송금(OA)인지 알 수 없음", "낮음"),
]


def load_terms() -> pd.Series:
    try:
        open(SRC, "rb").close()
        path = SRC
    except PermissionError:  # Excel이 열어 두면 임시 사본에서 읽는다
        path = Path(tempfile.mkdtemp()) / SRC.name
        shutil.copy2(SRC, path)
    return pd.read_excel(path, sheet_name="buyers", dtype=object)["payment_terms_raw"]


def classify(raw: str) -> tuple[str, str, str]:
    norm = re.sub(r"\s+", " ", raw.strip().lower())
    for pat, code, why, conf in RULES:
        if re.search(pat, norm):
            if raw != raw.strip():
                why += " (앞뒤 공백 있음 — 뜻에는 영향 없음)"
            return code, why, conf
    return REVIEW, "규칙에 맞는 단어 없음", "낮음"


def main() -> None:
    terms = load_terms()
    counts = terms.value_counts()
    rows = []
    for raw, n in counts.items():
        code, why, conf = classify(raw)
        rows.append({"원래 표기": raw, "표준 코드": code, "판단 근거(어느 단어로)": why, "확신(높음/낮음)": conf, "_n": n})
    order = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA", REVIEW]
    df = pd.DataFrame(rows)
    df["_o"] = df["표준 코드"].map(order.index)
    df = df.sort_values(["_o", "원래 표기"], key=lambda s: s.str.strip().str.lower() if s.dtype == object else s)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    # 앞뒤 공백이 있는 원래 표기를 그대로 보존하려고 모든 칸을 따옴표로 감싼다
    df.drop(columns=["_n", "_o"]).to_csv(OUT, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)

    print(f"고유 표기 {len(df)}개 / 행 {int(df._n.sum())}개 → {OUT}")
    print(df.groupby("표준 코드", sort=False).agg(표기수=("원래 표기", "size"), 행수=("_n", "sum")).to_string())
    print(df.groupby("확신(높음/낮음)")._n.agg(["size", "sum"]).to_string())
    for r in df.itertuples():
        print(f"{r._2:15s} {r._4} n={r._5:2d} {r._1!r}")


if __name__ == "__main__":
    main()
