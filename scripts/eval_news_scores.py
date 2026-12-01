"""news_scored.jsonl을 정답(d2_news_answer.csv)과 비교한다.

지표 (n = 정답과 news_id가 겹치는 행 수)
  MAE        = Σ |pred − true| / n
  ±2 이내    = #(|pred − true| ≤ 2) / n
  라벨 일치  = #(label == label_true) / n

차이 큰 순 정렬: |차이| 내림차순 → 라벨 불일치 먼저 → confidence 높은 순(자신 있게 틀린 것 먼저) → news_id.

실행: uv run python scripts/eval_news_scores.py [--scored 경로] [--answer 경로] [--news 경로]
"""

import argparse
import csv
import json
from pathlib import Path


def read_csv(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["news_id"]: r for r in csv.DictReader(f)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--scored", type=Path, default=Path("workbench/day2/outputs/news_scored.jsonl"))
    p.add_argument("--answer", type=Path, default=Path("data/checkpoints/d2_news_answer.csv"))
    p.add_argument("--news", type=Path, default=Path("data/checkpoints/d2_news.csv"))
    a = p.parse_args()

    pred = {}
    for line in a.scored.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        pred[r["news_id"]] = r
    ans = read_csv(a.answer)
    news = read_csv(a.news)

    missing = [nid for nid in ans if nid not in pred]
    rows = []
    for nid, t in ans.items():
        if nid not in pred:
            continue
        pr = pred[nid]
        true = int(t["news_sent_0_10_true"])
        rows.append({
            "news_id": nid,
            "pred": pr["news_sent_0_10"],
            "true": true,
            "diff": pr["news_sent_0_10"] - true,
            "label": pr["label"],
            "label_true": t["label_true"],
            "confidence": pr["confidence"],
            "evidence": pr["evidence"],
            "headline": news[nid]["headline"],
            "body_short": news[nid]["body_short"],
            "note_ko": t["note_ko"],
        })

    n = len(rows)
    abs_sum = sum(abs(r["diff"]) for r in rows)
    within2 = sum(abs(r["diff"]) <= 2 for r in rows)
    label_ok = sum(r["label"] == r["label_true"] for r in rows)

    print(f"정답 {len(ans)}건 · 채점과 겹침 n={n} · 채점에 없음 {missing}")
    print(f"MAE        = {abs_sum} / {n} = {abs_sum / n:.2f}")
    print(f"±2 이내    = {within2} / {n} = {within2 / n:.1%}")
    print(f"라벨 일치  = {label_ok} / {n} = {label_ok / n:.1%}")
    print()

    rows.sort(key=lambda r: (-abs(r["diff"]), r["label"] == r["label_true"], -r["confidence"], r["news_id"]))
    print("| news_id | 내 점수 | 정답 | 차이 | 내 label | 정답 label | confidence |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        mark = "" if r["label"] == r["label_true"] else " ✗"
        print(f"| {r['news_id']} | {r['pred']} | {r['true']} | {r['diff']:+d} | {r['label']}{mark} | "
              f"{r['label_true']} | {r['confidence']} |")
    print()
    for r in rows[:2]:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
