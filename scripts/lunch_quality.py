"""한빛식당(가상) 점심 기록 데이터 진단 — 실습 C 「3. 데이터 진단」

원본 labs/day3/lab-c/hanbit_lunch_log.csv 는 읽기만 하고,
진단 결과를 workbench/day3/outputs/lunch_quality.md 에 쓴다.
실행: uv run python scripts/lunch_quality.py
"""

import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT = ROOT / "workbench/day3/outputs/lunch_quality.md"

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
STD_WEEKDAY = {"월", "화", "수", "목", "금"}
ENG_WEEKDAY = {"Mon": "월", "Tue": "화", "Wed": "수", "Thu": "목", "Fri": "금"}
STD_WEATHER = {"맑음", "흐림", "비", "눈"}
MENU_VARIANTS = ["돈까스", "카레라이스", "제육", "치킨마요덮밥", "김치 찌개"]
EVENT_VARIANTS = ["외부손님", "전사교육"]

PAT_STD = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAT_SLASH = re.compile(r"^(\d{4})/(\d{1,2})/(\d{1,2})$")
PAT_DOT = re.compile(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})$")
PAT_KOR = re.compile(r"^(\d{1,2})월\s*(\d{1,2})일$")


def date_kind(s: str) -> str:
    if PAT_STD.match(s):
        return "YYYY-MM-DD"
    if PAT_SLASH.match(s):
        return "YYYY/MM/DD"
    if PAT_DOT.match(s):
        return "YYYY.M.D"
    if PAT_KOR.match(s):
        return "M월 D일(연도 없음)"
    return "알 수 없음"


def parse_date(s: str):
    """진단용 임시 해석. 연도가 없으면 10–12월 → 2025년, 1–9월 → 2026년."""
    if PAT_STD.match(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))
    for pat in (PAT_SLASH, PAT_DOT):
        mt = pat.match(s)
        if mt:
            return date(*map(int, mt.groups()))
    mt = PAT_KOR.match(s)
    if mt:
        m, d = map(int, mt.groups())
        return date(2025 if m >= 10 else 2026, m, d)
    return None


def norm_weekday(s: str):
    if s in ENG_WEEKDAY:
        return ENG_WEEKDAY[s]
    if s.endswith("요일"):
        return s[0]
    return s


def to_num(s: str):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def examples(series: pd.Series, n: int = 2) -> str:
    vals = list(dict.fromkeys(series.tolist()))[:n]
    return " · ".join(f"`{v}`" if v != "" else "(빈칸)" for v in vals) if vals else "—"


def row_examples(rows: pd.DataFrame, cols, n: int = 2) -> str:
    out = []
    for _, r in rows.head(n).iterrows():
        out.append("`" + ",".join(r[c] for c in cols) + "`")
    return " · ".join(out) if out else "—"


def main():
    df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df = df.apply(lambda c: c.str.strip())
    n_rows = len(df)
    cols = list(df.columns)

    df["_date"] = df["날짜"].map(parse_date)
    df["_kind"] = df["날짜"].map(date_kind)
    holiday = df["비고"] == "휴무"
    work = df[~holiday]

    # 1. 기본
    d_min, d_max = min(d for d in df["_date"] if d), max(d for d in df["_date"] if d)
    n_unparsed = int(df["_date"].isna().sum())

    issues = []  # (종류, 줄 수, 예시)

    # 날짜 형식
    bad_date = df[df["_kind"] != "YYYY-MM-DD"]
    issues.append(("날짜 형식 섞임", len(bad_date), examples(bad_date["날짜"])))
    date_kind_counts = df["_kind"].value_counts()

    # 요일 표기
    bad_wd = df[~df["요일"].isin(STD_WEEKDAY)]
    issues.append(("요일 표기 섞임(월–금 한 글자가 아님)", len(bad_wd), examples(bad_wd["요일"])))
    actual_wd = df["_date"].map(lambda d: WEEKDAYS[d.weekday()] if d else "")
    wd_mismatch = df[df["요일"].map(norm_weekday) != actual_wd]
    issues.append((
        "요일이 실제 날짜와 다름",
        len(wd_mismatch),
        " · ".join(
            f"`{r['날짜']},{r['요일']}`(실제 {actual_wd[i]})" for i, r in wd_mismatch.head(2).iterrows()
        ) or "—",
    ))

    # 같은 날짜 두 줄
    dup_mask = df["_date"].duplicated(keep=False) & df["_date"].notna()
    dup_rows = df[dup_mask]
    n_dup_days = dup_rows["_date"].nunique()
    exact_dup_days, recount_days = [], []
    for d, g in dup_rows.groupby("_date"):
        if g["비고"].str.contains("재집계").any():
            recount_days.append(d)
        elif len(g[cols].drop_duplicates()) == 1:
            exact_dup_days.append(d)
    issues.append((
        f"같은 날짜가 두 줄({n_dup_days}일)",
        len(dup_rows),
        row_examples(dup_rows, ["날짜", "식수", "비고"]),
    ))

    # 휴무
    hol = df[holiday]
    issues.append(("휴무 줄", len(hol), examples(hol["날짜"])))

    # 식수 빈칸
    meal_blank = df[df["식수"] == ""]
    issues.append(("식수 빈칸", len(meal_blank), row_examples(meal_blank, ["날짜", "식수", "비고"])))

    # 불가능해 보이는 식수
    def impossible(r):
        a, s = to_num(r["출근예정"]), to_num(r["식수"])
        if a is None or s is None or a == 0:
            return False
        return s > a or s < 0.2 * a

    imp = work[work.apply(impossible, axis=1)]
    issues.append((
        "불가능해 보이는 식수(출근예정보다 많거나 20% 미만)",
        len(imp),
        row_examples(imp, ["날짜", "출근예정", "식수"]),
    ))

    # 날씨
    w_bad = work[(~work["날씨"].isin(STD_WEATHER)) & (work["날씨"] != "")]
    w_blank = work[work["날씨"] == ""]
    issues.append(("날씨 표기 섞임", len(w_bad), examples(w_bad["날씨"])))
    issues.append(("날씨 빈칸(휴무 제외)", len(w_blank), examples(w_blank["날짜"])))

    # 최고기온
    t_c1 = df[df["최고기온"].str.contains("℃")]
    t_c2 = df[df["최고기온"].str.contains("°C")]
    t_blank = work[work["최고기온"] == ""]
    issues.append(("최고기온에 `℃` 붙음", len(t_c1), examples(t_c1["최고기온"])))
    issues.append(("최고기온에 `°C` 붙음", len(t_c2), examples(t_c2["최고기온"])))
    issues.append(("최고기온 빈칸(휴무 제외)", len(t_blank), examples(t_blank["날짜"])))

    # 메뉴 · 행사
    m_bad = df[df["메인메뉴"].isin(MENU_VARIANTS)]
    e_bad = df[df["행사"].isin(EVENT_VARIANTS)]
    issues.append(("메뉴 이름 섞임", len(m_bad), examples(m_bad["메인메뉴"])))
    issues.append(("행사 이름 섞임", len(e_bad), examples(e_bad["행사"])))

    # 출근예정 빈칸
    a_blank = df[df["출근예정"] == ""]
    issues.append(("출근예정 빈칸", len(a_blank), examples(a_blank["날짜"])))

    # 3. 비고
    memo_counts = df.loc[df["비고"] != "", "비고"].value_counts()

    # 4. 사람이 정할 줄
    decide = imp.copy()
    decide["_why"] = decide.apply(
        lambda r: "비고 '수기 집계' — R6에서 뺄지, ×10으로 고칠지 결정"
        if r["비고"] == "수기 집계"
        else ("식수가 출근예정보다 많음" if to_num(r["식수"]) > to_num(r["출근예정"]) else "식수가 출근예정의 20% 미만"),
        axis=1,
    )

    # ---- 보고서 쓰기 ----
    L = []
    L.append("# 한빛식당(가상) 점심 기록 데이터 진단")
    L.append("")
    L.append(f"- 원본: `labs/day3/lab-c/hanbit_lunch_log.csv`(읽기만 함, 수정 없음)")
    L.append("- 만든 코드: `scripts/lunch_quality.py` — 이 보고서의 숫자는 모두 이 코드로 계산했습니다.")
    L.append("")
    L.append("## 1. 줄 수 · 열 · 날짜 범위")
    L.append("")
    L.append(f"- 줄 수(머리줄 제외): **{n_rows}줄**")
    L.append(f"- 열 {len(cols)}개: " + " · ".join(cols))
    L.append(f"- 날짜 범위: **{d_min} – {d_max}** (해석 못 한 날짜 {n_unparsed}줄)")
    L.append("  - 진단용 임시 해석입니다. 연도가 없는 `M월 D일`은 10–12월은 2025년, 1–9월은 2026년으로 보았습니다.")
    L.append("")
    L.append("날짜 형식별 줄 수:")
    L.append("")
    L.append("| 형식 | 줄 수 |")
    L.append("|---|---|")
    for k, v in date_kind_counts.items():
        L.append(f"| {k} | {v} |")
    L.append("")
    L.append("## 2. 엉망인 곳 — 종류별")
    L.append("")
    L.append("| 종류 | 줄 수 | 예시(원본 글자 그대로) |")
    L.append("|---|---|---|")
    for kind, cnt, ex in issues:
        L.append(f"| {kind} | {cnt} | {ex} |")
    L.append("")
    L.append("- '같은 날짜가 두 줄'의 줄 수는 겹치는 줄을 모두 센 값입니다.")
    L.append(f"  - 완전히 같은 줄: {len(exact_dup_days)}일({', '.join(map(str, exact_dup_days))})")
    L.append(f"  - 한 줄에 `재집계`: {len(recount_days)}일({', '.join(map(str, recount_days))})")
    L.append("- '불가능해 보이는 식수', '날씨 빈칸', '최고기온 빈칸'은 휴무 줄(출근예정 0)을 빼고 셌습니다.")
    L.append("- '요일이 실제 날짜와 다름'은 표기만 다른 줄(`월요일` · `Mon`)은 세지 않고, 가리키는 요일이 실제와 다른 줄만 셉니다.")
    L.append("")
    L.append("## 3. 비고 열")
    L.append("")
    L.append("| 비고 | 줄 수 |")
    L.append("|---|---|")
    for k, v in memo_counts.items():
        L.append(f"| {k} | {v} |")
    L.append(f"| (빈칸) | {int((df['비고'] == '').sum())} |")
    L.append("")
    L.append("## 4. 사람이 정해야 할 줄")
    L.append("")
    L.append("| 날짜 | 출근예정 | 식수 | 비고 | 왜 |")
    L.append("|---|---|---|---|---|")
    for _, r in decide.iterrows():
        L.append(f"| {r['날짜']} | {r['출근예정']} | {r['식수']} | {r['비고'] or '(빈칸)'} | {r['_why']} |")
    L.append("")
    L.append("- `수기 집계` 줄은 정제 R6에서 **뺀다** 또는 **×10 보정** 중 하나를 사람이 정합니다.")
    L.append("- 다른 줄은 R6 규칙대로 빠지므로 참고용으로 적었습니다.")
    L.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L), encoding="utf-8")

    print(f"줄 수 {n_rows} · 날짜 범위 {d_min} – {d_max}")
    for kind, cnt, _ in issues:
        print(f"  {kind}: {cnt}")
    print("비고:", dict(memo_counts))
    print("사람이 정할 줄:")
    for _, r in decide.iterrows():
        print(f"  {r['날짜']} 출근예정 {r['출근예정']} 식수 {r['식수']} 비고 '{r['비고']}'")
    print(f"→ {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
