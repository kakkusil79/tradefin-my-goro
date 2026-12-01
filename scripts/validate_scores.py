"""news_scored.jsonl 검사 — prompts/news_score_v1.md 규칙 위반 행을 찾는다.

검사 항목
  1. 줄 수가 기대값(기본 100)과 같은가, news_id 중복이 없는가
  2. 키가 7개(news_id · buyer_id · date · news_sent_0_10 · label · evidence · confidence)인가
  3. news_sent_0_10이 0–10 정수인가 (bool · 실수 · 문자열은 위반)
  4. label이 점수 대역과 맞는가 (0–2 severe, 3–4 high, 5 watch, 6–10 low)
  5. evidence가 원문 headline 또는 body_short 안에 글자 그대로 있는가
  6. news_id가 원문에 있고 buyer_id · date가 원문과 같은가
  7. confidence가 0.0–1.0 숫자인가

실행: uv run python scripts/validate_scores.py
      [--scored 경로] [--news 경로] [--expected 100]
위반이 있으면 행별로 출력하고 종료 코드 1, 없으면 0.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

KEYS = {"news_id", "buyer_id", "date", "news_sent_0_10", "label", "evidence", "confidence"}


def band(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def load_news(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {row["news_id"]: row for row in csv.DictReader(f)}


def validate(scored: Path, news_path: Path, expected: int) -> list[str]:
    news = load_news(news_path)
    errors: list[str] = []
    seen: set[str] = set()

    lines = scored.read_text(encoding="utf-8").splitlines()
    if len(lines) != expected:
        errors.append(f"[파일] 줄 수 {len(lines)} ≠ 기대 {expected}")

    for i, line in enumerate(lines, start=1):
        tag = f"[{i}행]"
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"{tag} JSON 아님: {e}")
            continue

        nid = r.get("news_id", "?")
        tag = f"[{i}행 {nid}]"

        if set(r) != KEYS:
            errors.append(f"{tag} 키 불일치: 빠짐 {sorted(KEYS - set(r))} · 남음 {sorted(set(r) - KEYS)}")

        if nid in seen:
            errors.append(f"{tag} news_id 중복")
        seen.add(nid)

        s = r.get("news_sent_0_10")
        score_ok = isinstance(s, int) and not isinstance(s, bool) and 0 <= s <= 10
        if not score_ok:
            errors.append(f"{tag} 점수가 0–10 정수가 아님: {s!r}")
        elif r.get("label") != band(s):
            errors.append(f"{tag} label '{r.get('label')}' ≠ 점수 {s}의 대역 '{band(s)}'")

        c = r.get("confidence")
        if not (isinstance(c, (int, float)) and not isinstance(c, bool) and 0.0 <= c <= 1.0):
            errors.append(f"{tag} confidence가 0.0–1.0 숫자가 아님: {c!r}")

        src = news.get(nid)
        if src is None:
            errors.append(f"{tag} 원문에 없는 news_id")
            continue
        if r.get("buyer_id") != src["buyer_id"]:
            errors.append(f"{tag} buyer_id '{r.get('buyer_id')}' ≠ 원문 '{src['buyer_id']}'")
        if r.get("date") != src["date"]:
            errors.append(f"{tag} date '{r.get('date')}' ≠ 원문 '{src['date']}'")

        ev = r.get("evidence")
        if not isinstance(ev, str) or not ev.strip():
            errors.append(f"{tag} evidence 비어 있음")
        elif ev not in src["headline"] and ev not in src["body_short"]:
            errors.append(f"{tag} evidence가 원문에 그대로 없음: {ev!r}")

    return errors


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scored", type=Path, default=Path("workbench/day2/outputs/news_scored.jsonl"))
    p.add_argument("--news", type=Path, default=Path("data/checkpoints/d2_news.csv"))
    p.add_argument("--expected", type=int, default=100)
    a = p.parse_args()

    errors = validate(a.scored, a.news, a.expected)
    if errors:
        print(f"위반 {len(errors)}건")
        for e in errors:
            print("  " + e)
        return 1
    print(f"통과: {a.expected}줄 · 점수 · label 대역 · evidence 원문 일치 · buyer_id/date 모두 이상 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main())
