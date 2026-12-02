"""한빛식당(가상) 점심 기록 정제 — 실습 C 「4. 정제 규칙」

규칙 표: workbench/day3/outputs/lunch_rules.md (이 코드는 그 표를 그대로 옮긴 것)
원본 labs/day3/lab-c/hanbit_lunch_log.csv 는 읽기만 한다.
결과: workbench/day3/outputs/lunch_clean.csv · lunch_clean_log.md
실행: uv run python scripts/lunch_clean.py
"""

import math
import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT_DIR = ROOT / "workbench/day3/outputs"
OUT_CSV = OUT_DIR / "lunch_clean.csv"
OUT_LOG = OUT_DIR / "lunch_clean_log.md"

# R6에서 '수기 집계' 줄을 어떻게 할지 — 수강생의 결정: "뺀다" (다른 값: "×10 보정")
HANDWRITTEN_DECISION = "뺀다"

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
ENG_WEEKDAY = {"Mon": "월", "Tue": "화", "Wed": "수", "Thu": "목", "Fri": "금"}
WEATHER_MAP = {
    "맑": "맑음", "sunny": "맑음",
    "구름많음": "흐림", "cloudy": "흐림",
    "rain": "비", "우천": "비", "소나기": "비", "흐리고 비": "비",
    "snow": "눈",
    "": "모름",
}
MENU_MAP = {"돈까스": "돈가스", "카레라이스": "카레", "제육": "제육볶음",
            "치킨마요덮밥": "치킨마요", "김치 찌개": "김치찌개"}
EVENT_MAP = {"외부손님": "외부 손님 방문", "전사교육": "전사 교육"}

PAT_STD = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PAT_YMD = re.compile(r"^(\d{4})[/.\-](\d{1,2})[/.\-](\d{1,2})$")
PAT_KOR = re.compile(r"^(\d{1,2})월\s*(\d{1,2})일$")


def r1_date(s: str) -> str:
    mt = PAT_YMD.match(s)
    if mt:
        return date(*map(int, mt.groups())).isoformat()
    mt = PAT_KOR.match(s)
    if mt:
        m, d = map(int, mt.groups())
        return date(2025 if m >= 10 else 2026, m, d).isoformat()
    raise ValueError(f"날짜를 해석할 수 없음: {s!r}")


def norm_weekday(s: str) -> str:
    if s in ENG_WEEKDAY:
        return ENG_WEEKDAY[s]
    if s.endswith("요일"):
        return s[0]
    return s


def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def main():
    df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    cols = list(df.columns)
    df = df.apply(lambda c: c.str.strip())
    n_start = len(df)
    log = []  # (규칙, 할 일, 고친/뺀 줄 수, 남은 줄 수)

    # R1 날짜 → YYYY-MM-DD
    new_date = df["날짜"].map(r1_date)
    n = int((df["날짜"] != new_date).sum())
    df["날짜"] = new_date
    log.append(("R1", "날짜를 YYYY-MM-DD로", f"{n}줄 고침", len(df)))

    # R2 요일 다시 계산 (실제와 달랐던 줄만 셈)
    actual = df["날짜"].map(lambda s: WEEKDAYS[date.fromisoformat(s).weekday()])
    n = int((df["요일"].map(norm_weekday) != actual).sum())
    df["요일"] = actual
    log.append(("R2", "요일을 날짜에서 다시 계산", f"{n}줄 고침(실제 요일과 달랐던 줄)", len(df)))

    # R3 휴무 줄 빼기
    m = df["비고"] == "휴무"
    df = df[~m]
    log.append(("R3", "휴무 줄 빼기", f"{int(m.sum())}줄 뺌", len(df)))

    # R4 같은 날짜 두 줄 → 재집계 줄, 없으면 나중 줄
    df = df.reset_index(drop=True)
    df["_order"] = range(len(df))
    df["_recount"] = df["비고"].str.contains("재집계").astype(int)
    keep = df.sort_values(["날짜", "_recount", "_order"]).groupby("날짜").tail(1).index
    n = len(df) - len(keep)
    df = df.loc[sorted(keep)].drop(columns=["_recount"])
    log.append(("R4", "같은 날짜 두 줄 → 재집계 줄(없으면 나중 줄)", f"{n}줄 뺌", len(df)))

    # R5 식수 빈칸 빼기
    m = df["식수"] == ""
    df = df[~m]
    log.append(("R5", "식수 빈칸 줄 빼기", f"{int(m.sum())}줄 뺌", len(df)))

    # R10 출근예정 빈칸 → 같은 요일 바로 앞 기록 4개(출근예정 있는 줄)의 median, 반올림
    df = df.sort_values(["날짜", "_order"]).reset_index(drop=True)
    filled = []
    for i in df.index[df["출근예정"] == ""]:
        prev = df[(df["요일"] == df.at[i, "요일"]) & (df["날짜"] < df.at[i, "날짜"])
                  & (df["출근예정"] != "")].tail(4)
        val = round_half_up(prev["출근예정"].astype(float).median())
        filled.append((df.at[i, "날짜"], prev["출근예정"].tolist(), val))
    for d, _, val in filled:
        df.loc[df["날짜"] == d, "출근예정"] = str(val)
    log.append(("R10", "출근예정 빈칸 → 같은 요일 앞 4개 median", f"{len(filled)}줄 채움", len(df)))

    # R6 불가능한 식수 / 수기 집계
    att = df["출근예정"].astype(float)
    meal = df["식수"].astype(float)
    hand = df["비고"] == "수기 집계"
    bad = (meal > att) | (meal < 0.2 * att)
    removed_rows = df[bad | hand]
    if HANDWRITTEN_DECISION == "뺀다":
        drop = bad | hand
        n_fix = 0
    elif HANDWRITTEN_DECISION == "×10 보정":
        df.loc[hand, "식수"] = (meal[hand] * 10).astype(int).astype(str)
        drop = bad & ~hand
        n_fix = int(hand.sum())
    else:
        raise ValueError("'수기 집계' 줄 결정이 없음 — 수강생에게 묻는다")
    df = df[~drop]
    log.append(("R6", f"불가능한 식수 빼기 · '수기 집계' {HANDWRITTEN_DECISION}",
                f"{int(drop.sum())}줄 뺌" + (f" · {n_fix}줄 ×10" if n_fix else ""), len(df)))

    # R7 날씨 넷으로
    new = df["날씨"].map(lambda s: WEATHER_MAP.get(s, s))
    n = int((df["날씨"] != new).sum())
    df["날씨"] = new
    log.append(("R7", "날씨를 맑음 · 흐림 · 비 · 눈(빈칸 → 모름)", f"{n}줄 고침", len(df)))

    # R8 최고기온 단위 떼기
    new = df["최고기온"].str.replace("℃", "", regex=False).str.replace("°C", "", regex=False) \
        .str.replace(r"\s+", "", regex=True)
    n = int((df["최고기온"] != new).sum())
    df["최고기온"] = new
    log.append(("R8", "최고기온에서 ℃ · °C · 공백 떼기", f"{n}줄 고침", len(df)))

    # R9 이름 통일 (메뉴 + 행사 따로 세어 더함)
    new_menu = df["메인메뉴"].map(lambda s: MENU_MAP.get(s, s))
    new_event = df["행사"].map(lambda s: EVENT_MAP.get(s, s))
    n_menu = int((df["메인메뉴"] != new_menu).sum())
    n_event = int((df["행사"] != new_event).sum())
    df["메인메뉴"], df["행사"] = new_menu, new_event
    log.append(("R9", "메뉴 · 행사 이름 통일",
                f"{n_menu + n_event}줄 고침(메뉴 {n_menu} + 행사 {n_event})", len(df)))

    # 마무리
    df["월급날"] = (df["월급날"] == "Y").astype(int)
    df["출근예정"] = df["출근예정"].astype(int)
    df["식수"] = df["식수"].astype(int)
    df = df.sort_values("날짜")[cols].reset_index(drop=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    # 로그
    L = ["# 한빛식당(가상) 점심 기록 정제 로그", "",
         "- 코드: `scripts/lunch_clean.py` · 규칙: `lunch_rules.md`",
         f"- 처음 {n_start}줄 → 남은 **{len(df)}줄** "
         f"({df['날짜'].min()} – {df['날짜'].max()})",
         "- 세는 법: 그 규칙을 적용할 때 남아 있는 줄에서 셉니다.", "",
         "| 순서 | 규칙 | 할 일 | 고친(뺀) 줄 수 | 남은 줄 수 |", "|---|---|---|---|---|"]
    for k, (r, what, cnt, left) in enumerate(log, 1):
        L.append(f"| {k} | {r} | {what} | {cnt} | {left} |")
    L += ["", "## R10으로 채운 출근예정", "",
          "| 날짜 | 앞 4개(같은 요일) | 채운 값 |", "|---|---|---|"]
    for d, prev, val in filled:
        L.append(f"| {d} | {' · '.join(prev)} | {val} |")
    L += ["", "## R6에서 뺀 줄", "",
          "| 날짜 | 출근예정 | 식수 | 비고 |", "|---|---|---|---|"]
    for _, r in removed_rows.iterrows():
        L.append(f"| {r['날짜']} | {r['출근예정']} | {r['식수']} | {r['비고'] or '(빈칸)'} |")
    L += ["", f"'수기 집계' 줄 처리: **{HANDWRITTEN_DECISION}**(수강생의 결정)", ""]
    OUT_LOG.write_text("\n".join(L), encoding="utf-8")

    print(f"처음 {n_start}줄 → 남은 {len(df)}줄")
    for r, what, cnt, left in log:
        print(f"  {r}: {cnt} (남은 {left})")
    print("R10 채움:", filled)
    print("결과:", OUT_CSV.relative_to(ROOT), "·", OUT_LOG.relative_to(ROOT))


if __name__ == "__main__":
    main()
