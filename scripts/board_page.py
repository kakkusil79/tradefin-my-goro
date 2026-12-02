"""3일차 실습 D — 바이어 리스크 보드 첫 화면(v1)을 만든다.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
토큰: workbench/day3/outputs/design.md 2절 → 아래 TOKENS에 그대로 옮김
결과: workbench/day3/outputs/buyer_board.html (파일 하나, 같은 입력이면 같은 결과)

실행: uv run python scripts/board_page.py
"""

import html
import json
import math
import sys
from pathlib import Path

import pandas as pd

from design_contrast import COLORS as DESIGN_COLORS
from design_contrast import contrast

# ---------------------------------------------------------------------------
# 토큰 — design.md 2절과 같은 값만 쓴다. 바꿀 때는 design.md를 먼저 고친다.
# ---------------------------------------------------------------------------
TOKENS = {
    # 2-1 색 6개
    "color-bg": "#F6F7F9",
    "color-surface": "#FFFFFF",
    "color-border": "#DDE1E7",
    "color-text": "#1A1D23",
    "color-muted": "#5B6270",
    "color-accent": "#1F4E79",
    # 2-2 등급 색 4개 + 그 위 글자
    "grade-s": "#1E7A46",
    "grade-a": "#5E7A12",
    "grade-b": "#A35200",
    "grade-c": "#B42318",
    "color-on-color": "#FFFFFF",
    # 2-3 글꼴
    "font-sans": "'Noto Sans KR', sans-serif",
    # 2-4 글자 크기 6단계
    "fs-xs": "12px",
    "fs-sm": "14px",
    "fs-md": "16px",
    "fs-lg": "20px",
    "fs-xl": "28px",
    "fs-2xl": "40px",
    # 2-5 간격(4의 배수)
    "sp-1": "4px",
    "sp-2": "8px",
    "sp-3": "12px",
    "sp-4": "16px",
    "sp-6": "24px",
    "sp-8": "32px",
    "sp-12": "48px",
    # 2-6 모서리 · 그림자 · 선 · 폭
    "radius-sm": "4px",
    "radius-md": "8px",
    "shadow": "none",
    "line": "1px solid var(--color-border)",
    "focus": "2px solid var(--color-accent)",
    "page-max": "1280px",
}

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "labs" / "day3" / "lab-d" / "buyer_board.csv"
OUT_PATH = ROOT / "workbench" / "day3" / "outputs" / "buyer_board.html"

AS_OF = "2026-09-30"
BASE_LINE = 17  # 처음 위험 선(%)

COUNTRY_KO = {
    "ARE": "아랍에미리트",
    "BRA": "브라질",
    "CHN": "중국",
    "DEU": "독일",
    "EGY": "이집트",
    "GBR": "영국",
    "IDN": "인도네시아",
    "IND": "인도",
    "JPN": "일본",
    "MEX": "멕시코",
    "MYS": "말레이시아",
    "NGA": "나이지리아",
    "NLD": "네덜란드",
    "POL": "폴란드",
    "SAU": "사우디아라비아",
    "THA": "태국",
    "TUR": "튀르키예",
    "TWN": "대만",
    "USA": "미국",
    "VNM": "베트남",
}

GRADES = ["S", "A", "B", "C"]


# ---------------------------------------------------------------------------
# 계산
# ---------------------------------------------------------------------------
def grade_at(pd_value: float, line: float) -> str:
    """위험 선 line(0–1) 기준 등급. C부터 검사한다."""
    if pd_value >= line:
        return "C"
    if pd_value >= line / 2:
        return "B"
    if pd_value >= line / 4:
        return "A"
    return "S"


def money(v: float) -> str:
    return f"${int(round(v)):,}"


def pct1(frac: float) -> str:
    """0–1 값을 % 소수 첫째 자리로(반올림은 JS Math.round와 같게)."""
    return f"{math.floor(frac * 1000 + 0.5) / 10:.1f}%"


def signed_count(n: int) -> str:
    return f"+{n}곳" if n >= 0 else f"−{abs(n)}곳"


def signed_money(v: float) -> str:
    return f"+{money(v)}" if v >= 0 else f"−{money(abs(v))}"


def esc(s) -> str:
    return "–" if s is None else html.escape(str(s), quote=True)


def load() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    unknown = sorted(set(df["country_code"]) - set(COUNTRY_KO))
    if unknown:
        sys.exit(f"한글 나라 이름이 없는 코드: {unknown}")
    df["country_ko"] = df["country_code"].map(COUNTRY_KO)
    return df.sort_values(["pd_30d", "buyer_id"], ascending=[False, True]).reset_index(drop=True)


def to_records(df: pd.DataFrame) -> list[dict]:
    def val(x):
        if x is None or (isinstance(x, float) and math.isnan(x)):
            return None
        return x.item() if hasattr(x, "item") else x

    out = []
    for r in df.itertuples(index=False):
        out.append(
            {
                "id": val(r.buyer_id),
                "name": val(r.buyer_name),
                "cc": val(r.country_code),
                "country_ko": val(r.country_ko),
                "region": val(r.region),
                "ar": val(r.open_ar_usd),
                "od": val(r.overdue_usd),
                "pd": val(r.pd_30d),
                "s1": val(r.signal_1),
            }
        )
    return out


def stats(rows: list[dict], line_pct: int) -> dict:
    t = line_pct / 100
    cnt = {g: 0 for g in GRADES}
    ar = {g: 0 for g in GRADES}
    region_c = {}
    for r in rows:
        g = grade_at(r["pd"], t)
        r_g = g
        cnt[g] += 1
        ar[g] += r["ar"]
        if g == "C":
            region_c[r["region"]] = region_c.get(r["region"], 0) + r["ar"]
        r["_g"] = r_g
    return {"cnt": cnt, "ar": ar, "region_c": region_c}


# ---------------------------------------------------------------------------
# 첫 화면(선 17%) 마크업 — 페이지 안 JS의 render 함수와 같은 모양
# ---------------------------------------------------------------------------
def html_bar(st: dict, total_ar: float) -> str:
    segs = []
    for g in GRADES:
        w = st["ar"][g] / total_ar * 100 if total_ar else 0
        title = f"{g} {st['cnt'][g]}곳 · {money(st['ar'][g])}"
        segs.append(f'<div class="gseg g-{g}" style="width:{w:.4f}%" title="{title}">{g}</div>')
    return "".join(segs)


def html_chips(st: dict) -> str:
    out = []
    for g in GRADES:
        out.append(
            f'<div class="gitem"><span class="chip g-{g}">{g}</span>'
            f'<span class="gnums"><span class="n">{st["cnt"][g]}곳</span>'
            f'<span class="n muted">{money(st["ar"][g])}</span></span></div>'
        )
    return "".join(out)


def html_delta(st: dict, base: dict) -> str:
    dn = st["cnt"]["C"] - base["cnt"]["C"]
    dv = st["ar"]["C"] - base["ar"]["C"]
    return f"처음 {BASE_LINE}%보다 C등급 {signed_count(dn)} · {signed_money(dv)}"


def html_top_rows(top: list[dict]) -> str:
    out = []
    for r in top:
        out.append(
            "<tr>"
            f"<td>{esc(r['name'])}</td>"
            f"<td>{esc(r['country_ko'])}</td>"
            f'<td><span class="chip g-{r["_g"]}">{r["_g"]}</span></td>'
            f'<td class="num">{pct1(r["pd"])}</td>'
            f'<td class="num">{money(r["ar"])}</td>'
            f'<td class="num">{money(r["od"])}</td>'
            f"<td>{esc(r['s1'])}</td>"
            "</tr>"
        )
    return "".join(out)


def html_top_cards(top: list[dict]) -> str:
    out = []
    for r in top:
        out.append(
            '<article class="bcard">'
            f'<div class="bhead"><span class="bname">{esc(r["name"])}</span>'
            f'<span class="chip g-{r["_g"]}">{r["_g"]}</span></div>'
            f'<div class="bmeta">{esc(r["country_ko"])}</div>'
            '<div class="bnums">'
            f'<div><span class="blabel">위험 점수</span><span class="n">{pct1(r["pd"])}</span></div>'
            f'<div><span class="blabel">채권</span><span class="n">{money(r["ar"])}</span></div>'
            f'<div><span class="blabel">연체</span><span class="n">{money(r["od"])}</span></div>'
            "</div>"
            f'<div class="bsig">{esc(r["s1"])}</div>'
            "</article>"
        )
    return "".join(out)


def html_regions(region_order: list[str], region_total: dict, st: dict) -> str:
    mx = max(region_total.values())
    out = []
    for reg in region_order:
        tot = region_total[reg]
        c = st["region_c"].get(reg, 0)
        w = tot / mx * 100 if mx else 0
        cw = c / tot * 100 if tot else 0
        out.append(
            '<div class="rrow">'
            f'<div class="rname">{esc(reg)}</div>'
            f'<div class="rtrack"><div class="rtotal" style="width:{w:.4f}%">'
            f'<div class="rc" style="width:{cw:.4f}%"></div></div></div>'
            f'<div class="rval"><span class="n">{money(tot)}</span>'
            f'<span class="n rcval">C {money(c)}</span></div>'
            "</div>"
        )
    return "".join(out)


# ---------------------------------------------------------------------------
# 페이지 틀
# ---------------------------------------------------------------------------
CSS = """
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:var(--color-bg);color:var(--color-text);font-family:var(--font-sans);font-size:var(--fs-md);line-height:1.5;word-break:keep-all;overflow-wrap:anywhere}
.wrap{max-width:var(--page-max);margin:0 auto;padding:var(--sp-12) var(--sp-8)}
.n,.num{white-space:nowrap;font-variant-numeric:tabular-nums}
.muted{color:var(--color-muted)}
h1,h2,p{margin:0}
.top{display:flex;justify-content:space-between;align-items:flex-end;gap:var(--sp-4);flex-wrap:wrap}
h1{font-size:var(--fs-xl);font-weight:700;line-height:1.1;color:var(--color-text)}
.sub{font-size:var(--fs-sm);color:var(--color-muted);margin-top:var(--sp-1)}
.asof{font-size:var(--fs-sm);color:var(--color-muted);white-space:nowrap}
section{margin-top:var(--sp-12)}
.top+section{margin-top:var(--sp-8)}
h2{font-size:var(--fs-lg);font-weight:700;line-height:1.1;color:var(--color-text);margin-bottom:var(--sp-1)}
.note{font-size:var(--fs-sm);color:var(--color-muted);margin-bottom:var(--sp-4)}
.card{background:var(--color-surface);border:var(--line);border-radius:var(--radius-md);padding:var(--sp-6);box-shadow:var(--shadow);min-width:0}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--sp-6)}
.kpi-label{font-size:var(--fs-sm);font-weight:500;color:var(--color-muted)}
.kpi-num{font-size:var(--fs-2xl);font-weight:700;line-height:1.1;text-align:right;margin-top:var(--sp-3);color:var(--color-text)}
.kpi-note{font-size:var(--fs-sm);color:var(--color-muted);text-align:right;margin-top:var(--sp-3)}
.row2{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:var(--sp-6);align-items:start}
.gbar{display:flex;height:var(--sp-8);border-radius:var(--radius-sm);overflow:hidden;background:var(--color-border)}
.gseg{display:flex;align-items:center;justify-content:center;overflow:hidden;min-width:0;color:var(--color-on-color);font-size:var(--fs-xs);font-weight:700}
.g-S{background:var(--grade-s)}.g-A{background:var(--grade-a)}.g-B{background:var(--grade-b)}.g-C{background:var(--grade-c)}
.gchips{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--sp-2);margin-top:var(--sp-4)}
.gitem{display:flex;align-items:flex-start;gap:var(--sp-2);padding:var(--sp-3);border:var(--line);border-radius:var(--radius-sm);min-width:0}
.gnums{display:flex;flex-direction:column;align-items:flex-end;margin-left:auto;font-size:var(--fs-sm)}
.chip{display:inline-block;padding:0 var(--sp-2);border-radius:var(--radius-sm);color:var(--color-on-color);font-size:var(--fs-xs);font-weight:700;line-height:1.5;white-space:nowrap}
.line-head{display:flex;justify-content:space-between;align-items:baseline;gap:var(--sp-2)}
.line-label{font-size:var(--fs-md);font-weight:500;color:var(--color-text)}
.line-val{font-size:var(--fs-xl);font-weight:700;color:var(--color-accent)}
input[type=range]{width:100%;margin:var(--sp-4) 0 var(--sp-1);accent-color:var(--color-accent)}
input[type=range]:focus-visible{outline:var(--focus);outline-offset:var(--sp-1)}
.scale{display:flex;justify-content:space-between;font-size:var(--fs-xs);color:var(--color-muted)}
.delta{margin-top:var(--sp-4);font-size:var(--fs-sm);font-weight:500;color:var(--color-accent)}
.rule{margin-top:var(--sp-2);font-size:var(--fs-xs);color:var(--color-muted)}
.tbl{width:100%;border-collapse:collapse;font-size:var(--fs-sm);color:var(--color-text)}
.tbl th{font-size:var(--fs-xs);font-weight:500;color:var(--color-muted);text-align:left;padding:var(--sp-3);border-bottom:var(--line);white-space:nowrap}
.tbl td{padding:var(--sp-3);border-bottom:var(--line);vertical-align:top}
.tbl tr:last-child td{border-bottom:0}
.tbl .num{text-align:right}
.cards{display:none}
.bcard{background:var(--color-surface);border:var(--line);border-radius:var(--radius-md);padding:var(--sp-4)}
.bcard+.bcard{margin-top:var(--sp-3)}
.bhead{display:flex;justify-content:space-between;align-items:flex-start;gap:var(--sp-2)}
.bname{font-weight:700;color:var(--color-text)}
.bmeta{font-size:var(--fs-sm);color:var(--color-muted)}
.bnums{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--sp-2);margin-top:var(--sp-3);text-align:right}
.bnums .n{display:block;font-weight:700;color:var(--color-text)}
.blabel{display:block;font-size:var(--fs-xs);color:var(--color-muted)}
.bsig{margin-top:var(--sp-3);font-size:var(--fs-sm);color:var(--color-text)}
.rrow{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,4fr) minmax(0,1fr);gap:var(--sp-4);align-items:center;padding:var(--sp-2) 0}
.rname{font-size:var(--fs-sm);font-weight:500;color:var(--color-text)}
.rtrack{height:var(--sp-4)}
.rtotal{height:100%;background:var(--color-border);border-radius:var(--radius-sm);overflow:hidden}
.rc{height:100%;background:var(--grade-c)}
.rval{display:flex;flex-direction:column;align-items:flex-end;font-size:var(--fs-sm);color:var(--color-text)}
.rcval{color:var(--grade-c);font-size:var(--fs-xs);font-weight:700}
footer{margin-top:var(--sp-12);padding-top:var(--sp-4);border-top:var(--line);font-size:var(--fs-xs);color:var(--color-muted)}
@media (max-width:640px){
  .wrap{padding:var(--sp-8) var(--sp-4)}
  section{margin-top:var(--sp-8)}
  .kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--sp-4)}
  .card{padding:var(--sp-4)}
  .kpi-num{font-size:var(--fs-xl)}
  .kpi-num.long{font-size:var(--fs-lg)}
  .row2{grid-template-columns:minmax(0,1fr);gap:var(--sp-4)}
  .gchips{grid-template-columns:repeat(2,minmax(0,1fr))}
  .tbl-wrap{display:none}
  .cards{display:block}
  .rrow{grid-template-columns:minmax(0,1fr) auto;gap:var(--sp-1) var(--sp-4)}
  .rtrack{grid-column:1 / -1;grid-row:2}
}
"""

JS = r"""
(function(){
  var D = JSON.parse(document.getElementById('board-data').textContent);
  var rows = D.rows, BASE = D.base, GR = ['S','A','B','C'];
  function money(v){ return '$' + Math.round(v).toLocaleString('en-US'); }
  function pct1(f){ return (Math.floor(f*1000 + 0.5)/10).toFixed(1) + '%'; }
  function sc(n){ return n >= 0 ? '+' + n + '곳' : '−' + Math.abs(n) + '곳'; }
  function sm(v){ return v >= 0 ? '+' + money(v) : '−' + money(Math.abs(v)); }
  function esc(s){
    if (s === null || s === undefined) return '–';
    return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#x27;');
  }
  function grade(p, t){ if (p >= t) return 'C'; if (p >= t/2) return 'B'; if (p >= t/4) return 'A'; return 'S'; }
  function stats(linePct){
    var t = linePct/100, cnt = {S:0,A:0,B:0,C:0}, ar = {S:0,A:0,B:0,C:0}, rc = {}, g = [];
    for (var i = 0; i < rows.length; i++){
      var r = rows[i], k = grade(r.pd, t);
      g.push(k); cnt[k] += 1; ar[k] += r.ar;
      if (k === 'C') rc[r.region] = (rc[r.region] || 0) + r.ar;
    }
    return {cnt:cnt, ar:ar, rc:rc, g:g};
  }
  var base = stats(BASE);
  var $ = function(id){ return document.getElementById(id); };
  function render(linePct){
    var st = stats(linePct), tot = D.total_ar;
    $('line-val').textContent = linePct + '%';
    $('kpi-c-cnt').textContent = st.cnt.C + '곳';
    $('kpi-c-note').textContent = '위험 선 ' + linePct + '% 이상';
    $('kpi-c-ar').textContent = money(st.ar.C);
    $('kpi-c-share').textContent = '전체의 ' + pct1(tot ? st.ar.C / tot : 0);
    var segs = '', chips = '';
    GR.forEach(function(k){
      var w = tot ? st.ar[k] / tot * 100 : 0;
      segs += '<div class="gseg g-' + k + '" style="width:' + w.toFixed(4) + '%" title="' + k + ' ' + st.cnt[k] + '곳 · ' + money(st.ar[k]) + '">' + k + '</div>';
      chips += '<div class="gitem"><span class="chip g-' + k + '">' + k + '</span><span class="gnums"><span class="n">' + st.cnt[k] + '곳</span><span class="n muted">' + money(st.ar[k]) + '</span></span></div>';
    });
    $('gbar').innerHTML = segs;
    $('gchips').innerHTML = chips;
    $('delta').textContent = '처음 ' + BASE + '%보다 C등급 ' + sc(st.cnt.C - base.cnt.C) + ' · ' + sm(st.ar.C - base.ar.C);
    var tr = '', cards = '';
    for (var i = 0; i < 10 && i < rows.length; i++){
      var r = rows[i], k = st.g[i];
      tr += '<tr><td>' + esc(r.name) + '</td><td>' + esc(r.country_ko) + '</td><td><span class="chip g-' + k + '">' + k + '</span></td>'
        + '<td class="num">' + pct1(r.pd) + '</td><td class="num">' + money(r.ar) + '</td><td class="num">' + money(r.od) + '</td><td>' + esc(r.s1) + '</td></tr>';
      cards += '<article class="bcard"><div class="bhead"><span class="bname">' + esc(r.name) + '</span><span class="chip g-' + k + '">' + k + '</span></div>'
        + '<div class="bmeta">' + esc(r.country_ko) + '</div><div class="bnums">'
        + '<div><span class="blabel">위험 점수</span><span class="n">' + pct1(r.pd) + '</span></div>'
        + '<div><span class="blabel">채권</span><span class="n">' + money(r.ar) + '</span></div>'
        + '<div><span class="blabel">연체</span><span class="n">' + money(r.od) + '</span></div></div>'
        + '<div class="bsig">' + esc(r.s1) + '</div></article>';
    }
    $('top-rows').innerHTML = tr;
    $('top-cards').innerHTML = cards;
    var mx = 0, rg = '';
    D.region_order.forEach(function(name){ mx = Math.max(mx, D.region_total[name]); });
    D.region_order.forEach(function(name){
      var t = D.region_total[name], c = st.rc[name] || 0;
      var w = mx ? t / mx * 100 : 0, cw = t ? c / t * 100 : 0;
      rg += '<div class="rrow"><div class="rname">' + esc(name) + '</div><div class="rtrack"><div class="rtotal" style="width:' + w.toFixed(4) + '%"><div class="rc" style="width:' + cw.toFixed(4) + '%"></div></div></div>'
        + '<div class="rval"><span class="n">' + money(t) + '</span><span class="n rcval">C ' + money(c) + '</span></div></div>';
    });
    $('regions').innerHTML = rg;
  }
  var slider = $('line');
  slider.addEventListener('input', function(){ render(parseInt(slider.value, 10)); });
})();
"""

TEMPLATE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{
__ROOT__
}
__CSS__
</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <div>
    <h1>바이어 리스크 한눈에</h1>
    <p class="sub">(가상) 한빛정밀(주) 바이어 150곳 · 합성 데이터</p>
  </div>
  <p class="asof">기준일 __ASOF__</p>
</header>

<section aria-label="핵심 숫자">
  <div class="kpis">
    <div class="card">
      <div class="kpi-label">위험 바이어</div>
      <div class="kpi-num n" id="kpi-c-cnt">__C_CNT__</div>
      <div class="kpi-note" id="kpi-c-note">위험 선 __BASE__% 이상</div>
    </div>
    <div class="card">
      <div class="kpi-label">C등급 채권</div>
      <div class="kpi-num long n" id="kpi-c-ar">__C_AR__</div>
      <div class="kpi-note" id="kpi-c-share">전체의 __C_SHARE__</div>
    </div>
    <div class="card">
      <div class="kpi-label">전체 채권</div>
      <div class="kpi-num long n">__TOTAL_AR__</div>
      <div class="kpi-note">__N__곳</div>
    </div>
    <div class="card">
      <div class="kpi-label">연체 금액</div>
      <div class="kpi-num long n">__OD__</div>
      <div class="kpi-note">연체가 있는 곳 __OD_N__곳</div>
    </div>
  </div>
</section>

<section class="row2">
  <div class="card">
    <h2>신호등 등급 분포</h2>
    <p class="note">막대 길이는 채권 금액 비율입니다. 칸마다 곳 수와 채권을 적었습니다.</p>
    <div class="gbar" id="gbar" role="img" aria-label="등급별 채권 비율">__BAR__</div>
    <div class="gchips" id="gchips">__CHIPS__</div>
  </div>
  <div class="card">
    <div class="line-head">
      <label class="line-label" for="line">위험 선</label>
      <span class="line-val n" id="line-val">__BASE__%</span>
    </div>
    <input type="range" id="line" min="5" max="30" step="1" value="__BASE__" aria-describedby="delta">
    <div class="scale"><span>5%</span><span>30%</span></div>
    <p class="delta" id="delta" aria-live="polite">__DELTA__</p>
    <p class="rule">위험 점수가 선 이상이면 C, 선의 절반 이상이면 B, 4분의 1 이상이면 A, 나머지는 S입니다.</p>
  </div>
</section>

<section>
  <h2>위험 상위 10 — 이번 주 전화할 곳</h2>
  <p class="note">위험 점수가 높은 순입니다. 등급은 지금 위험 선 기준입니다.</p>
  <div class="card tbl-wrap">
    <table class="tbl">
      <thead><tr><th>바이어</th><th>나라</th><th>등급</th><th class="num">위험 점수</th><th class="num">채권</th><th class="num">연체</th><th>위험 신호</th></tr></thead>
      <tbody id="top-rows">__TOP_ROWS__</tbody>
    </table>
  </div>
  <div class="cards" id="top-cards">__TOP_CARDS__</div>
</section>

<section>
  <h2>지역별 채권</h2>
  <p class="note">막대 길이는 지역의 채권 합이고, 빨간 부분은 지금 C등급인 바이어의 채권입니다.</p>
  <div class="card" id="regions">__REGIONS__</div>
</section>

<footer>(가상) 합성 데이터 · 기준일 __ASOF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>

</div>
<script type="application/json" id="board-data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""


def check_contrast() -> float:
    for k, v in DESIGN_COLORS.items():
        if TOKENS[f"color-{k}" if f"color-{k}" in TOKENS else k] != v:
            sys.exit(f"TOKENS와 design_contrast.py 색이 다름: {k}")
    t = TOKENS
    pairs = [
        (t["color-text"], t["color-surface"]),
        (t["color-text"], t["color-bg"]),
        (t["color-muted"], t["color-surface"]),
        (t["color-muted"], t["color-bg"]),
        (t["color-accent"], t["color-surface"]),
        (t["grade-c"], t["color-surface"]),
    ] + [(t["color-on-color"], t[f"grade-{g.lower()}"]) for g in GRADES]
    worst = min(contrast(a, b) for a, b in pairs)
    if worst < 4.5:
        sys.exit(f"대비 4.5 미만: {worst:.2f}")
    return worst


def main() -> None:
    df = load()

    # grade 열과 17% 규칙 일치 확인
    regraded = df["pd_30d"].map(lambda p: grade_at(p, BASE_LINE / 100))
    match = int((regraded == df["grade"]).sum())
    print(f"grade 열 일치(17% 규칙): {match}/{len(df)}")
    if match != len(df):
        sys.exit("grade 열과 17% 규칙이 다른 줄이 있습니다.")

    rows = to_records(df)
    st = stats(rows, BASE_LINE)
    total_ar = float(df["open_ar_usd"].sum())
    od_sum = float(df["overdue_usd"].sum())
    od_n = int((df["overdue_usd"] > 0).sum())
    region_total = {k: int(v) for k, v in df.groupby("region")["open_ar_usd"].sum().items()}
    region_order = sorted(region_total, key=lambda k: (-region_total[k], k))

    print("등급별 곳 수:", " · ".join(f"{g} {st['cnt'][g]}" for g in GRADES))
    print("등급별 채권:", " · ".join(f"{g} {money(st['ar'][g])}" for g in GRADES))
    print(f"C등급 채권 {money(st['ar']['C'])} / 전체 채권 {money(total_ar)} ({pct1(st['ar']['C'] / total_ar)})")
    print(f"연체 금액 {money(od_sum)} · 연체가 있는 곳 {od_n}곳")
    print("지역별 채권(큰 순):", " · ".join(f"{k} {money(region_total[k])}" for k in region_order))
    print(f"대비 최솟값(페이지에 쓰는 짝): {check_contrast():.2f} : 1")

    top = rows[:10]
    data = {
        "base": BASE_LINE,
        "total_ar": int(total_ar),
        "region_order": region_order,
        "region_total": region_total,
        "rows": [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows],
    }
    data_json = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")

    root_vars = "\n".join(f"  --{k}:{v};" for k, v in TOKENS.items())
    page = TEMPLATE
    for key, value in {
        "__ROOT__": root_vars,
        "__CSS__": CSS.strip(),
        "__JS__": JS.strip(),
        "__ASOF__": AS_OF,
        "__BASE__": str(BASE_LINE),
        "__N__": str(len(df)),
        "__C_CNT__": f"{st['cnt']['C']}곳",
        "__C_AR__": money(st["ar"]["C"]),
        "__C_SHARE__": pct1(st["ar"]["C"] / total_ar),
        "__TOTAL_AR__": money(total_ar),
        "__OD__": money(od_sum),
        "__OD_N__": str(od_n),
        "__BAR__": html_bar(st, total_ar),
        "__CHIPS__": html_chips(st),
        "__DELTA__": html_delta(st, st),
        "__TOP_ROWS__": html_top_rows(top),
        "__TOP_CARDS__": html_top_cards(top),
        "__REGIONS__": html_regions(region_order, region_total, st),
        "__DATA__": data_json,
    }.items():
        page = page.replace(key, value)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(page, encoding="utf-8", newline="\n")
    print(f"썼습니다: {OUT_PATH.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
