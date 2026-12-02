"""3일차 실습 D — design.md 색 토큰의 대비(WCAG 2.x)를 계산한다.

실행: uv run python scripts/design_contrast.py
"""

COLORS = {
    "bg": "#F6F7F9",
    "surface": "#FFFFFF",
    "border": "#DDE1E7",
    "text": "#1A1D23",
    "muted": "#5B6270",
    "accent": "#1F4E79",
    "grade-s": "#1E7A46",
    "grade-a": "#5E7A12",
    "grade-b": "#A35200",
    "grade-c": "#B42318",
    "on-color": "#FFFFFF",
}

PAIRS = [
    ("본문 글자", "text", "surface"),
    ("본문 글자", "text", "bg"),
    ("보조 글자", "muted", "surface"),
    ("보조 글자", "muted", "bg"),
    ("강조 글자(링크 · 슬라이더 값)", "accent", "surface"),
    ("강조 바탕 위 흰 글자(단추)", "on-color", "accent"),
    ("등급 라벨 S(흰 글자 / S 바탕)", "on-color", "grade-s"),
    ("등급 라벨 A(흰 글자 / A 바탕)", "on-color", "grade-a"),
    ("등급 라벨 B(흰 글자 / B 바탕)", "on-color", "grade-b"),
    ("등급 라벨 C(흰 글자 / C 바탕)", "on-color", "grade-c"),
    ("등급 글자 S / 카드 면", "grade-s", "surface"),
    ("등급 글자 A / 카드 면", "grade-a", "surface"),
    ("등급 글자 B / 카드 면", "grade-b", "surface"),
    ("등급 글자 C / 카드 면", "grade-c", "surface"),
]


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


if __name__ == "__main__":
    print("| 짝 | 글자 | 바탕 | 대비 | 4.5 이상 |")
    print("|---|---|---|---:|---|")
    worst = None
    for name, fg, bg in PAIRS:
        r = contrast(COLORS[fg], COLORS[bg])
        worst = r if worst is None else min(worst, r)
        ok = "예" if r >= 4.5 else "아니오"
        print(f"| {name} | `{fg}` {COLORS[fg]} | `{bg}` {COLORS[bg]} | {r:.2f} : 1 | {ok} |")
    print(f"\n가장 낮은 값: {worst:.2f} : 1")
