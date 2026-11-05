"""AWS 公式アイコンを埋め込んだデプロイメント図（インライン SVG）を組み立てる小さなライブラリ。

使い方:
    import sys; sys.path.insert(0, os.path.expanduser("~/.claude/skills/aws-deployment-diagram/lib"))
    from diagram import Diagram, page

    d = Diagram(1600, 900, aria="...図が示すこと...")
    d.group(20, 20, 1560, 860, "group-aws-cloud", "AWS Cloud")
    d.icon("lambda", 300, 200, "Lambda", "webhook")
    d.arrow([(326, 200), (474, 200)], "PutRecord")
    html = page("タイトル", "リード文", [("1. ランタイム構成", d, "キャプション")])

座標の約束:
- icon / ext の (cx, cy) はアイコンの中心。アイコンは 48x48 なので、矢印は中心から ±26〜28 ずらした点から引く。
- ラベルは既定でアイコンの下（cy+39 から 14px 間隔）。side="right" / "left" で横に出せる。
- アイコンは icons.json のキー（例: "lambda", "s3-bucket", "user"）で指定する。
"""

from __future__ import annotations

import base64
import html as _html
import itertools
import json
import os

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(SKILL_DIR, "icons")
with open(os.path.join(SKILL_DIR, "icons.json"), encoding="utf-8") as _f:
    ICONS = json.load(_f)["icons"]

# AWS アーキテクチャ図の公式ガイドラインに沿ったグループ枠の色と線種
GROUP_STYLE = {
    "group-aws-cloud": ("var(--fg)", False, 0.0),
    "group-region": ("#00A4A6", True, 0.0),
    "group-vpc": ("#8C4FFF", False, 0.03),
    "group-public-subnet": ("#7AA116", False, 0.05),
    "group-private-subnet": ("#00A4A6", False, 0.05),
    "group-account": ("#E7157B", False, 0.0),
    "group-asg": ("#ED7100", True, 0.0),
    "group-corporate-dc": ("#7D8998", False, 0.0),
}

# カテゴリ色（自作の枠や強調線に使う）
COLOR = {
    "compute": "#ED7100",
    "database": "#C925D1",
    "storage": "#7AA116",
    "network": "#8C4FFF",
    "integration": "#E7157B",
    "management": "#E7157B",
    "security": "#DD344C",
    "grey": "#7D8998",
}

_uid = itertools.count(1)


def esc(s: str) -> str:
    return _html.escape(str(s), quote=True)


def _data_uri(filename: str) -> str:
    path = os.path.join(ICON_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"アイコン {filename} がありません。AWS Architecture Icons のパッケージをダウンロードして "
            f"`python3 {os.path.join(SKILL_DIR, 'setup_icons.py')} <zip かディレクトリ>` を実行してください"
        )
    with open(path, "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode("ascii")


class Diagram:
    def __init__(self, width: int, height: int, aria: str):
        self.w, self.h, self.aria = width, height, aria
        self.prefix = f"d{next(_uid)}"
        self.parts: list[str] = []
        self.used: dict[str, str] = {}  # def id -> filename
        self.markers: dict[str, str] = {}  # color -> marker id

    # ---- アイコンの実体（defs に1回だけ入れて <use> で参照する）
    def _ref(self, filename: str) -> str:
        did = f"{self.prefix}-{filename.replace('.', '-')}"
        self.used[did] = filename
        return did

    def _place(self, key: str, x: float, y: float, size: int) -> str:
        if key not in ICONS:
            raise KeyError(f"icons.json に '{key}' がありません。SKILL.md の「アイコンを足す」を参照")
        spec = ICONS[key]
        t = f'transform="translate({x},{y}) scale({size / 48})"'
        if "file" in spec:
            return f'<use href="#{self._ref(spec["file"])}" {t}/>'
        return (f'<use class="lt" href="#{self._ref(spec["light"])}" {t}/>'
                f'<use class="dk" href="#{self._ref(spec["dark"])}" {t}/>')

    def _labels(self, cx, cy, lines, side):
        out = []
        if side == "below":
            y = cy + 39
            for t, cls in lines:
                out.append(f'<text x="{cx}" y="{y}" text-anchor="middle" class="{cls}">{esc(t)}</text>')
                y += 14
        else:
            y = cy + 4 - 7 * (len(lines) - 1)
            x, anchor = (cx + 32, "start") if side == "right" else (cx - 32, "end")
            for t, cls in lines:
                out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}">{esc(t)}</text>')
                y += 14
        return out

    # ---- 公開 API
    def icon(self, key, cx, cy, label=None, sub=None, sub2=None, side="below", size=48):
        """icons.json のアイコンを中心 (cx, cy) に置く。label 省略時は icons.json の label。"""
        label = ICONS[key]["label"] if label is None else label
        lines = [(label, "lbl")] + [(s, "sub") for s in (sub, sub2) if s]
        self.parts.append(self._place(key, cx - size / 2, cy - size / 2, size))
        self.parts += self._labels(cx, cy, lines, side)

    def ext(self, cx, cy, label, sub=None, sub2=None, fill="#232F3E", text="", side="below", glyph=None):
        """AWS 以外の外部サービス（Slack、GitHub、SaaS など）。角丸の四角に短い文字か glyph（48x48 座標の SVG 断片）。

        他社のロゴは描かない。サービス名の頭文字や記号で表す。
        glyph の中の文字は fill 属性ではなく style="fill:..." で色を付ける（ページの CSS が fill 属性より優先されるため）。
        """
        g = glyph or (f'<text x="24" y="31" text-anchor="middle" font-size="18" font-weight="700" '
                      f'style="fill:#fff">{esc(text)}</text>')
        self.parts.append(f'<g transform="translate({cx-24},{cy-24})"><rect width="48" height="48" rx="6" fill="{fill}"/>{g}</g>')
        lines = [(label, "lbl")] + [(s, "sub") for s in (sub, sub2) if s]
        self.parts += self._labels(cx, cy, lines, side)

    def group(self, x, y, w, h, kind, title, sub=None, color=None, dashed=None):
        """グループ枠。kind は icons.json の group-* キー、または None（灰色の破線枠、アイコンなし）。"""
        if kind:
            c, d, op = GROUP_STYLE[kind]
        else:
            c, d, op = COLOR["grey"], True, 0.0
        c = color or c
        d = d if dashed is None else dashed
        dash = ' stroke-dasharray="6 4"' if d else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:{c};fill-opacity:{op};stroke:{c}" stroke-width="1.5"{dash}/>')
        tx = x + 10
        if kind:
            self.parts.append(self._place(kind, x, y, 26))  # 32px アイコン（viewBox 40）を 26px で角に置く
            tx = x + 34
        self.parts.append(f'<text x="{tx}" y="{y+18}" class="gtitle" style="fill:{c}">{esc(title)}</text>')
        if sub:
            self.parts.append(f'<text x="{x+w-10}" y="{y+18}" text-anchor="end" class="sub">{esc(sub)}</text>')

    def arrow(self, pts, label=None, lx=None, ly=None, anchor="middle", dashed=False, color=None, head=True, both=False):
        """折れ線の矢印。label の位置を省略すると最初の区間の中点の少し上。head=False で線だけ（母線など）。"""
        d = " ".join(f"{x},{y}" for x, y in pts)
        attrs = ' stroke-dasharray="5 4"' if dashed else ""
        mid = self._marker(color or "currentColor")
        if head:
            attrs += f' marker-end="url(#{mid})"'
        if both:
            attrs += f' marker-start="url(#{mid})"'
        style = f' style="stroke:{color}"' if color else ""
        self.parts.append(f'<polyline points="{d}" fill="none" stroke="currentColor" stroke-width="1.6"{attrs}{style}/>')
        if label:
            if lx is None:
                (x1, y1), (x2, y2) = pts[0], pts[1]
                lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 6
            self.parts.append(f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" class="elbl">{esc(label)}</text>')

    def _marker(self, color: str) -> str:
        if color not in self.markers:
            self.markers[color] = f"{self.prefix}-ah{len(self.markers)}"
        return self.markers[color]

    def text(self, x, y, s, cls="sub", anchor="start", color=None):
        style = f' style="fill:{color}"' if color else ""
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}"{style}>{esc(s)}</text>')

    def band(self, y, h, title, sub=None, x=20, w=None):
        """図 2 のような横帯（レーン）の背景と見出し。"""
        w = w or self.w - 40
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="currentColor" fill-opacity="0.035"/>')
        self.parts.append(f'<text x="{x+20}" y="{y+28}" class="gtitle">{esc(title)}</text>')
        if sub:
            self.parts.append(f'<text x="{x+20}" y="{y+44}" class="sub">{esc(sub)}</text>')

    def raw(self, s: str):
        self.parts.append(s)

    def svg(self) -> str:
        # 矢印の頭は色ごとに marker を作る（currentColor は参照元ではなく svg の色になる）
        defs = [f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                for c, mid in self.markers.items()]
        for did, fn in self.used.items():
            # サービス/リソースは viewBox 48 or 64、グループは 40。どれも 48 の箱に収める
            defs.append(f'<image id="{did}" width="48" height="48" href="{_data_uri(fn)}"/>')
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.aria)}" '
                f'xmlns="http://www.w3.org/2000/svg"><defs>{"".join(defs)}</defs>\n' + "\n".join(self.parts) + "\n</svg>")


STYLE = """
:root { color-scheme: light dark; --fg:#16191f; --bg:#ffffff; --muted:#5f6b7a; --card:#f7f8fa; --line:#e3e6ea; }
@media (prefers-color-scheme: dark) { :root { --fg:#e8eaed; --bg:#14171c; --muted:#9aa4b1; --card:#1b1f26; --line:#2b313a; } }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg); font-family:"Noto Sans JP", system-ui, -apple-system, "Segoe UI", sans-serif; line-height:1.6; }
main { max-width:1700px; margin:0 auto; padding:32px 24px 64px; }
h1 { font-size:26px; margin:0 0 6px; }
h2 { font-size:19px; margin:40px 0 8px; }
p.lead { color:var(--muted); margin:0 0 18px; max-width:980px; }
figure { margin:0; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; overflow-x:auto; }
figure svg { width:100%; min-width:1100px; height:auto; display:block; color:var(--fg); }
figcaption { color:var(--muted); font-size:14px; margin-top:10px; }
svg text { font-family:"Noto Sans JP", system-ui, sans-serif; fill:currentColor; }
svg .lbl { font-size:12.5px; font-weight:600; }
svg .sub { font-size:11px; opacity:.72; }
svg .elbl { font-size:11px; opacity:.85; paint-order:stroke; stroke:var(--card); stroke-width:4px; stroke-linejoin:round; }
svg .gtitle { font-size:13px; font-weight:700; }
svg .dk { display:none; }
@media (prefers-color-scheme: dark) { svg .lt { display:none; } svg .dk { display:inline; } }
table { border-collapse:collapse; margin-top:12px; font-size:14px; width:100%; max-width:1100px; }
th, td { text-align:left; padding:7px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
th { color:var(--muted); font-weight:600; }
code { font-size:13px; background:color-mix(in srgb, var(--fg) 8%, transparent); padding:1px 5px; border-radius:4px; }
"""


def table(headers, rows, code_first=True) -> str:
    """HTML の表。code_first=True で 1 列目を <code> にする。"""
    th = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = ""
    for r in rows:
        cells = [f"<code>{esc(r[0])}</code>" if code_first else esc(r[0])] + [esc(c) for c in r[1:]]
        body += "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def page(title: str, lead_html: str, figures, extra_sections=()) -> str:
    """1 枚の HTML ページを返す。

    figures: [(見出し, Diagram, キャプション)]
    extra_sections: [(見出し, HTML 断片)]（スタック一覧の表など）
    lead_html はそのまま HTML として入る（<code> などを使える）。
    """
    body = []
    for h2, d, cap in figures:
        body.append(f"<h2>{esc(h2)}</h2><figure>{d.svg()}<figcaption>{esc(cap)}</figcaption></figure>")
    for h2, frag in extra_sections:
        body.append(f"<h2>{esc(h2)}</h2>{frag}")
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700&display=swap" rel="stylesheet">
<style>{STYLE}</style></head>
<body><main>
<h1>{esc(title)}</h1>
<p class="lead">{lead_html}</p>
{"".join(body)}
<p class="lead" style="margin-top:32px;font-size:12px">AWS のアイコンは AWS Architecture Icons を使用しています。</p>
</main></body></html>
"""
