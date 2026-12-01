# 뉴스 점수 평가 — news_score_v1 vs 정답 20건

- 채점: `workbench/day2/outputs/news_scored.jsonl` (100건, `prompts/news_score_v1.md` 규칙으로 Claude가 직접 읽고 채점)
- 정답: `data/checkpoints/d2_news_answer.csv` (20건) · 원문: `data/checkpoints/d2_news.csv`
- 계산 코드: `scripts/eval_news_scores.py` — 실행 `uv run python scripts/eval_news_scores.py`
- 정답 20건이 모두 채점 파일에 있어 n = 20

## 지표

| 지표 | 계산식 | 값 |
|---|---|---|
| MAE[^mae] | Σ\|내 점수 − 정답\| / n = 9 / 20 | **0.45** |
| ±2 이내 비율 | #(\|차이\| ≤ 2) / n = 20 / 20 | **100.0%** |
| 라벨 일치율 | #(label = label_true) / n = 19 / 20 | **95.0%** |

## 행별 비교

| news_id | 내 점수 | 정답 | 차이 | 내 label | 정답 label | confidence |
|---|---|---|---|---|---|---|
| N01339 | 4 | 5 | -1 | high ✗ | watch | 0.55 |
| N01321 | 7 | 8 | -1 | low | low | 0.9 |
| N01361 | 7 | 8 | -1 | low | low | 0.85 |
| N01381 | 10 | 9 | +1 | low | low | 0.85 |
| N01347 | 9 | 10 | -1 | low | low | 0.8 |
| N01356 | 7 | 8 | -1 | low | low | 0.8 |
| N01360 | 8 | 9 | -1 | low | low | 0.7 |
| N01314 | 4 | 3 | +1 | high | high | 0.6 |
| N01371 | 4 | 3 | +1 | high | high | 0.6 |
| N01311 | 0 | 0 | +0 | severe | severe | 0.9 |
| N01354 | 0 | 0 | +0 | severe | severe | 0.85 |
| N01383 | 7 | 7 | +0 | low | low | 0.85 |
| N01374 | 2 | 2 | +0 | severe | severe | 0.8 |
| N01351 | 9 | 9 | +0 | low | low | 0.75 |
| N01334 | 5 | 5 | +0 | watch | watch | 0.7 |
| N01295 | 7 | 7 | +0 | low | low | 0.6 |
| N01343 | 5 | 5 | +0 | watch | watch | 0.6 |
| N01357 | 7 | 7 | +0 | low | low | 0.6 |
| N01312 | 7 | 7 | +0 | low | low | 0.55 |
| N01327 | 7 | 7 | +0 | low | low | 0.55 |

## 차이가 가장 큰 2건

가장 큰 |차이|는 1점이고, 같은 1점짜리가 9건 있습니다. 그래서 정렬 기준을 정해 두 건을 골랐습니다. ① 라벨이 틀린 행을 먼저, ② 그다음은 confidence가 높은 행(자신 있게 틀린 행)을 먼저 둡니다.

| news_id | 원문 (headline / body_short) | 내 점수 → 정답 | 이유 (한 줄) |
|---|---|---|---|
| N01339 | "Nilora Water & Wastewater Authority warns margins will narrow on higher input costs" / "Management expects operating margin to fall by about 19 points this year." | 4 (high) → 5 (watch) | 하락 폭 "19 points"가 커서 3–4로 올렸지만, 규칙의 앵커는 '원가 상승·실적 둔화 **전망**'이면 크기와 상관없이 5입니다. 실제로 벌어진 일(감원·대금 지연)이 아니라 전망이라는 점을 놓쳤고, 그 바람에 유일한 라벨 불일치가 나왔습니다. |
| N01321 | "Kalora Machinery LLC to exhibit at international water technology fair" / "The company will present its latest monitoring solutions." | 7 → 8 | 위험 신호가 없는 일상 소식에 6–8의 가운데인 7을 일괄로 줬습니다. 정답은 전시회·대리점 계약·연구 협력 같은 영업 확장 소식을 8로 매겼습니다(N01361 · N01356도 같은 −1). |

## 관찰

- **0–2(severe)는 3건 모두 정확합니다.** 파산 보호 신청 2건(N01354, N01311)과 임금 체불 1건(N01374)입니다. 지급 위험을 판단하는 데 가장 중요한 구간에서는 틀리지 않았습니다.
- **틀린 9건은 모두 1점 차이**이고 두 가지 경향이 있습니다.
  - 중립·긍정 소식을 정답보다 1점 낮게 줬습니다: N01321 · N01361 · N01356 · N01360 · N01347.
  - 감원·고객 이탈은 1점 높게 줬습니다: N01371 · N01314. 6% 감원과 매출 5% 고객 이탈이라 규모가 작다고 보고 4를 줬지만, 정답은 신호의 종류(감원, 주요 고객 이탈)만 보고 3을 줬습니다.
- **v2에서 고칠 만한 점** (아직 반영하지 않음)
  - "전망"과 "원가"는 크기와 상관없이 5로 둡니다.
  - 3–4 구간은 규모가 아니라 사건의 종류로 정합니다.
  - 영업 확장 소식(전시회, 계약)은 8로 매깁니다.

[^mae]: **MAE(Mean Absolute Error, 평균 절대 오차)**: 예측과 정답의 차이를 부호 없이 더한 뒤 건수로 나눈 값입니다. 0.45는 "평균 0.45점 빗나갔다"는 뜻입니다.
