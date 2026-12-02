"""한빛식당(가상) 밥 예보 페이지 — 실습 C 「5. 감 검증」(이후 단계에서 구역을 더한다)

입력: workbench/day3/outputs/lunch_clean.csv · labs/day3/lab-c/nutritionist_memo.md (읽기만)
출력: workbench/day3/outputs/hanbit_lunch.html (손으로 고치지 않는다 — 이 스크립트가 쓴다)
실행: uv run python scripts/lunch_page.py
"""

import html
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "workbench/day3/outputs/lunch_clean.csv"
MEMO = ROOT / "labs/day3/lab-c/nutritionist_memo.md"
OUT = ROOT / "workbench/day3/outputs/hanbit_lunch.html"

THRESHOLD = 2.0  # 100명당 2명 — 사람이 정한 '차이 있음' 선
ACCENT = "#1d6fb8"
WARN = "#c8463d"
GRAY = "#8a8f98"

esc = html.escape


# ---------------------------------------------------------------- 데이터
def load():
    df = pd.read_csv(CLEAN, encoding="utf-8-sig")
    df["행사"] = df["행사"].fillna("")
    df["rate"] = df["식수"] / df["출근예정"] * 100  # 출근 100명당 식수
    return df


def memo_beliefs():
    """메모의 '제가 믿는 다섯 가지' 글을 그대로 가져온다."""
    out = {}
    for line in MEMO.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d)\.\s+\*\*(.+?)\*\*\s*(.*)$", line.strip())
        if m:
            out[int(m.group(1))] = (m.group(2).strip(), m.group(3).strip())
    return out


def verdict(diff):
    """diff > 0 이면 믿음 방향. 2명 이상 → 맞음, 2명 미만 → 반만, 반대로 2명 이상 → 틀림."""
    if diff >= THRESHOLD:
        return "맞음"
    if diff <= -THRESHOLD:
        return "틀림"
    return "반만"


# ---------------------------------------------------------------- 감 검증 계산
def belief_checks(df):
    base = df[(df["행사"] == "") & (df["월급날"] == 0)]  # 행사 없고 월급날 아닌 날
    memo = memo_beliefs()
    cards = []

    def grp(mask):
        s = base.loc[mask, "rate"]
        return float(s.mean()), int(len(s))

    # 믿음 1 — 비 vs 맑음 (비가 많아야 믿음대로)
    a, na = grp(base["날씨"] == "비")
    b, nb = grp(base["날씨"] == "맑음")
    cards.append(dict(no=1, labels=["비 오는 날", "맑은 날"], values=[a, b], ns=[na, nb],
                      diff=a - b, verdict=verdict(a - b)))

    # 믿음 2 — 금 vs 월–목 (금요일이 적어야 믿음대로)
    a, na = grp(base["요일"] == "금")
    b, nb = grp(base["요일"].isin(["월", "화", "수", "목"]))
    cards.append(dict(no=2, labels=["금요일", "월–목"], values=[a, b], ns=[na, nb],
                      diff=b - a, verdict=verdict(b - a)))

    # 믿음 3 — 메뉴별(높은 순). 돈가스 1등이고 2등보다 2명 이상 → 맞음, 1등과 2명 안쪽 → 반만
    menu = base.groupby("메인메뉴")["rate"].agg(["mean", "count"]).sort_values("mean", ascending=False)
    names = menu.index.tolist()
    top, don = names[0], float(menu.loc["돈가스", "mean"])
    if top == "돈가스":
        second = float(menu.iloc[1]["mean"])
        v = "맞음" if don - second >= THRESHOLD else "반만"
        cmp_label, cmp_val = f"2등 {names[1]}", second
    else:
        first = float(menu.iloc[0]["mean"])
        v = "반만" if first - don < THRESHOLD else "틀림"
        cmp_label, cmp_val = f"1등 {top}", first
    cards.append(dict(no=3, labels=["돈가스", cmp_label], values=[don, cmp_val],
                      ns=[int(menu.loc["돈가스", "count"]), int(menu.loc[names[0] if top != "돈가스" else names[1], "count"])],
                      diff=don - cmp_val, verdict=v,
                      rank=[dict(name=n, value=round(float(menu.loc[n, "mean"]), 1),
                                 n=int(menu.loc[n, "count"])) for n in names],
                      don_rank=names.index("돈가스") + 1))

    # 믿음 4 — 31도 이상 vs 25–31도 미만 (더운 날이 적어야 믿음대로)
    t = base["최고기온"]
    a, na = grp(t >= 31)
    b, nb = grp((t >= 25) & (t < 31))
    cards.append(dict(no=4, labels=["31도 이상", "25도 이상 31도 미만"], values=[a, b], ns=[na, nb],
                      diff=b - a, verdict=verdict(b - a), hot_days=na))

    # 믿음 5 — 월 vs 화–목 (월요일이 적어야 믿음대로)
    a, na = grp(base["요일"] == "월")
    b, nb = grp(base["요일"].isin(["화", "수", "목"]))
    cards.append(dict(no=5, labels=["월요일", "화–목"], values=[a, b], ns=[na, nb],
                      diff=b - a, verdict=verdict(b - a)))

    # 메모에 없던 규칙 — 월급날(모두) vs 보통 날
    pay = df.loc[df["월급날"] == 1, "rate"]
    a, na = float(pay.mean()), int(len(pay))
    b, nb = float(base["rate"].mean()), int(len(base))
    d = a - b
    cards.append(dict(no=0, labels=["월급날", "보통 날"], values=[a, b], ns=[na, nb], diff=d,
                      verdict="메모에 없음",
                      finding=("월급날에 덜 온다" if d <= -THRESHOLD else
                               "월급날에 더 온다" if d >= THRESHOLD else "차이가 2명보다 작다")))

    for c in cards:
        if c["no"]:
            c["title"], c["body"] = memo[c["no"]]
    return cards, len(base)


# ---------------------------------------------------------------- HTML 조각
def header_html(df):
    start, end = df["날짜"].min(), df["날짜"].max()
    return f"""
<header class="top">
  <h1>한빛식당 밥 예보</h1>
  <p class="lead">(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {start} – {end} · 만든 사람 총무팀 최 대리(가상)</p>
</header>"""


def fmt(x):
    return f"{x:.1f}"


def beliefs_html(cards, n_base):
    badge_cls = {"맞음": "ok", "반만": "half", "틀림": "bad", "메모에 없음": "half"}
    items = []
    for i, c in enumerate(cards):
        if c["no"]:
            head = f'<p class="no">믿음 {c["no"]}</p><h3>{esc(c["title"])}</h3><p class="quote">{esc(c["body"])}</p>'
        else:
            head = '<p class="no">메모에 없던 규칙</p><h3>월급날에는 몇 명이 올까?</h3><p class="quote">메모에는 없지만 기록에서 함께 확인했습니다. 월급날은 모두 넣었습니다.</p>'
        nums = "".join(
            f'<div class="num"><span class="nl">{esc(l)}</span><span class="nv">{fmt(v)}</span>'
            f'<span class="nn">{n}일</span></div>'
            for l, v, n in zip(c["labels"], c["values"], c["ns"]))
        extra = ""
        if c["no"] == 3:
            extra = f'<p class="note">돈가스는 메뉴 {len(c["rank"])}개 중 {c["don_rank"]}등입니다.</p>'
        if c["no"] == 4:
            extra = f'<p class="note">31도 이상인 날: {c["hot_days"]}일</p>'
        if c["no"] == 0:
            extra = f'<p class="note">{c["finding"]} (100명당 차이 {c["diff"]:+.1f}명)</p>'
        else:
            extra += f'<p class="note">100명당 차이 {abs(c["diff"]):.1f}명 · 2명 이상이면 \'차이 있음\'</p>'
        h = 260 if c["no"] == 3 else 96
        items.append(f"""
  <article class="card">
    <div class="card-top">{head}<span class="badge {badge_cls[c['verdict']]}">{c['verdict']}</span></div>
    <div class="nums">{nums}</div>
    <div class="chart" style="height:{h}px"><canvas id="bc{i}"></canvas></div>
    {extra}
  </article>""")
    return f"""
<section id="beliefs">
  <h2>영양사님 감 검증</h2>
  <p class="sub">출근 인원이 다른 날도 견줄 수 있게 <b>출근 100명당 식수</b>(식수 ÷ 출근예정 × 100)로 비교했습니다.
  행사가 없고 월급날이 아닌 {n_base}일만 썼습니다(월급날 카드만 월급날을 모두 넣었습니다).
  100명당 2명 이상 차이가 나면 '차이 있음'으로 봅니다.</p>
  <div class="grid">{''.join(items)}
  </div>
</section>"""


CSS = f"""
*{{box-sizing:border-box}}
body{{margin:0;font-family:'Noto Sans KR',sans-serif;background:#f4f5f7;color:#1f2329;
 word-break:keep-all;overflow-wrap:break-word;line-height:1.55;font-size:16px}}
main{{max-width:1080px;margin:0 auto;padding:24px 16px 48px}}
.top h1{{margin:0;font-size:30px;letter-spacing:-0.5px}}
.top .lead{{margin:6px 0 0;color:#555b65;font-size:15px}}
section{{margin-top:32px}}
h2{{font-size:22px;margin:0 0 6px;padding-left:10px;border-left:4px solid {ACCENT}}}
.sub{{color:#555b65;font-size:15px;margin:0 0 16px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{background:#fff;border:1px solid #e3e5e9;border-radius:12px;padding:16px;min-width:0}}
.card-top{{position:relative;padding-right:76px}}
.no{{margin:0;font-size:14px;color:{ACCENT};font-weight:700}}
.card h3{{margin:2px 0 4px;font-size:18px}}
.quote{{margin:0 0 10px;font-size:14px;color:#555b65}}
.badge{{position:absolute;top:0;right:0;font-size:14px;font-weight:700;padding:3px 10px;border-radius:999px;color:#fff}}
.badge.ok{{background:{ACCENT}}} .badge.half{{background:{GRAY}}} .badge.bad{{background:{WARN}}}
.nums{{display:flex;gap:10px;margin:6px 0}}
.num{{flex:1;background:#f4f5f7;border-radius:8px;padding:8px 10px;min-width:0}}
.nl{{display:block;font-size:14px;color:#555b65}}
.nv{{display:block;font-size:24px;font-weight:700}}
.nn{{font-size:14px;color:#555b65}}
.chart{{position:relative;width:100%}}
.note{{margin:8px 0 0;font-size:14px;color:#555b65}}
@media (max-width:480px){{.top h1{{font-size:26px}} .grid{{grid-template-columns:1fr}}}}
"""


def chart_js():
    return f"""
const D = JSON.parse(document.getElementById('page-data').textContent);
const ACCENT = '{ACCENT}', GRAY = '#c5c9d0';
Chart.defaults.font.family = "'Noto Sans KR', sans-serif";
Chart.defaults.font.size = 14;
D.beliefs.forEach((c, i) => {{
  const ctx = document.getElementById('bc' + i);
  let labels, values, colors;
  if (c.no === 3) {{
    labels = c.rank.map(r => r.name); values = c.rank.map(r => r.value);
    colors = labels.map(n => n === '돈가스' ? ACCENT : GRAY);
  }} else {{
    labels = c.labels; values = c.values.map(v => Math.round(v * 10) / 10);
    colors = [ACCENT, GRAY];
  }}
  const lo = Math.floor(Math.min(...values) / 5) * 5 - 5;
  new Chart(ctx, {{
    type: 'bar',
    data: {{ labels, datasets: [{{ data: values, backgroundColor: colors, borderRadius: 4 }}] }},
    options: {{
      indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
      plugins: {{ legend: {{ display: false }},
        tooltip: {{ callbacks: {{ label: t => '100명당 ' + t.parsed.x + '명' }} }} }},
      scales: {{ x: {{ min: lo, grid: {{ color: '#eceef1' }} }}, y: {{ grid: {{ display: false }} }} }}
    }}
  }});
}});
"""


def page(df, cards, n_base):
    data = {"beliefs": [
        {k: (round(v, 2) if isinstance(v, float) else v) if not isinstance(v, list) else
         [round(x, 2) if isinstance(x, float) else x for x in v]
         for k, v in c.items()} for c in cards]}
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 밥 예보</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
{header_html(df)}
{beliefs_html(cards, n_base)}
</main>
<script type="application/json" id="page-data">{data_json}</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>{chart_js()}</script>
</body>
</html>
"""


def main():
    df = load()
    cards, n_base = belief_checks(df)
    OUT.write_text(page(df, cards, n_base), encoding="utf-8")
    print(f"보통 날(행사 없음 · 월급날 아님): {n_base}일")
    for c in cards:
        name = f"믿음 {c['no']}" if c["no"] else "월급날"
        pairs = " vs ".join(f"{l} {v:.1f}({n}일)" for l, v, n in zip(c["labels"], c["values"], c["ns"]))
        print(f"  {name}: {pairs} → 차이 {c['diff']:+.1f} · {c['verdict']}"
              + (f" · 31도 이상 {c['hot_days']}일" if c["no"] == 4 else "")
              + (f" · 돈가스 {c['don_rank']}등" if c["no"] == 3 else ""))
    print("  메뉴 순위:", [(r["name"], r["value"]) for r in cards[2]["rank"]])
    print("→", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
