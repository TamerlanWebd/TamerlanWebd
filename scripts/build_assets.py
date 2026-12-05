"""Generates every SVG in assets/ for the profile README: EN + RU, dark + light.

All text is converted to outlines, so the images look identical on any machine.
Fonts are read from C:/Windows/Fonts (Bahnschrift, Cascadia Mono, Yu Gothic).

    py -3.13 scripts/build_assets.py
"""
from __future__ import annotations

import random
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONTS = Path("C:/Windows/Fonts")

# one blue that keeps ~4.2:1 contrast on GitHub's light and ~4.6:1 on its dark background
ACCENT = "#2f74ff"
THEMES = {
    "dark": {"bg": "#0a0b10", "ink": "#eef1f6", "muted": "#7d8590", "line": "#262a33", "rain": 0.16, "grain": 0.07},
    "light": {"bg": "#ffffff", "ink": "#0f1115", "muted": "#6e7781", "line": "#d0d7de", "rain": 0.13, "grain": 0},
}

NAME = "JUTARU"
KANJI = "寿太流"  # ateji: ju (longevity) · ta (great) · ru (flow, a school of craft)
KANA = "ジュタル"


def _ntos(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Font:
    def __init__(self, font: TTFont) -> None:
        self.f = font
        self.upm = font["head"].unitsPerEm
        self.cmap = font.getBestCmap()
        self.gs = font.getGlyphSet()
        self.vert: dict[str, str] = {}
        if "GSUB" in font:
            table = font["GSUB"].table
            for rec in table.FeatureList.FeatureRecord:
                if rec.FeatureTag != "vert":
                    continue
                for idx in rec.Feature.LookupListIndex:
                    for sub in table.LookupList.Lookup[idx].SubTable:
                        mapping = getattr(sub, "mapping", None)
                        if mapping:
                            self.vert.update(mapping)

    def glyph(self, ch: str) -> str:
        return self.cmap.get(ord(ch), ".notdef")

    def width(self, text: str, size: float, tracking: float = 0) -> float:
        s = size / self.upm
        return sum(self.gs[self.glyph(c)].width * s + tracking for c in text) - (tracking if text else 0)

    def _draw(self, name: str, matrix: tuple) -> str:
        pen = SVGPathPen(self.gs, ntos=_ntos)
        self.gs[name].draw(TransformPen(pen, matrix))
        return pen.getCommands()

    def path(self, text: str, size: float, x: float, y: float, tracking: float = 0) -> str:
        s = size / self.upm
        cx, out = x, []
        for c in text:
            name = self.glyph(c)
            out.append(self._draw(name, (s, 0, 0, -s, cx, y)))
            cx += self.gs[name].width * s + tracking
        return "".join(out)

    def centered(self, ch: str, size: float, cx: float, cy: float, max_w: float | None = None) -> str:
        """One glyph with its ink box centred on (cx, cy); squeezed horizontally to max_w if given."""
        name = self.glyph(ch)
        bp = BoundsPen(self.gs)
        self.gs[name].draw(bp)
        x0, y0, x1, y1 = bp.bounds
        s = size / self.upm
        sx = s if max_w is None else min(s, max_w / (x1 - x0))
        return self._draw(name, (sx, 0, 0, -s, cx - (x0 + x1) / 2 * sx, cy + (y0 + y1) / 2 * s))

    def vertical(self, text: str, size: float, x: float, y_top: float) -> list[str]:
        """Top-to-bottom CJK text, one path per character; x is the left edge of the column."""
        s = size / self.upm
        ascent = self.f["OS/2"].sTypoAscender
        out = []
        for i, c in enumerate(text):
            name = self.vert.get(self.glyph(c), self.glyph(c))
            out.append(self._draw(name, (s, 0, 0, -s, x, y_top + i * size + ascent * s * 0.88)))
        return out


def _variable(path: Path, **axes: float) -> Font:
    return Font(instantiateVariableFont(TTFont(path), axes))


DISPLAY = _variable(FONTS / "bahnschrift.ttf", wght=700, wdth=75)
MONO = _variable(FONTS / "CascadiaMono.ttf", wght=400)
JP = Font(TTCollection(str(FONTS / "YuGothB.ttc")).fonts[0])

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
KATAKANA = "アカサタナハマヤラワジュルンヲヌホケムセキミシテノリレソコ"


def svg(w: int, h: int, body: str, style: str = "", label: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
        f"<style>{style}</style>{body}</svg>\n"
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")


def arrow(x: float, y: float, size: float, color: str, width: float = 2.2) -> str:
    """North-east arrow, (x, y) = bottom-left corner. Mitred head, butt-ended shaft: no caps poke past the tip."""
    tip_x, tip_y = x + size, y - size
    head = size * 0.62
    return (
        f'<g fill="none" stroke="{color}" stroke-width="{width}">'
        f'<path d="M{x} {y}L{tip_x - width * 0.5:.2f} {tip_y + width * 0.5:.2f}" stroke-linecap="butt"/>'
        f'<path d="M{tip_x - head:.2f} {tip_y}H{tip_x}V{tip_y + head:.2f}" stroke-linejoin="miter" stroke-linecap="butt"/>'
        f"</g>"
    )


def pct(t: float, period: float) -> str:
    return f"{min(t / period * 100, 100):.2f}%"


# ---------------------------------------------------------------- banner

BANNER_TEXT = {
    "en": {
        "phrases": ["fullstack developer", "frontend · backend · infra", "idea → production, end to end"],
        "left": "// TAMERLAN · KAZAKHSTAN",
    },
    "ru": {
        "phrases": ["fullstack-разработчик", "фронт · бэк · инфраструктура", "от идеи до прода — целиком"],
        "left": "// ТАМЕРЛАН · КАЗАХСТАН",
    },
}


def banner(lang: str, theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 440
    t = BANNER_TEXT[lang]
    rnd = random.Random(7)
    style: list[str] = []

    # katakana rain in the background
    col_size, col_len = 22, 16
    defs = []
    for k in range(4):
        chars = "".join(rnd.choice(KATAKANA) for _ in range(col_len))
        defs.append(f'<path id="col{k}" d="{"".join(JP.vertical(chars, col_size, 0, 0))}"/>')
    style.append(
        f"@keyframes fall{{from{{transform:translateY(-{col_size * col_len}px)}}to{{transform:translateY({h}px)}}}}"
        ".rn{animation:fall linear infinite}"
    )
    rain = []
    for i, x in enumerate(range(24, w - 40, 52)):
        dur = rnd.uniform(9, 17)
        rain.append(
            f'<use xlink:href="#col{i % 4}" href="#col{i % 4}" x="{x}" class="rn" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:-{rnd.uniform(0, dur):.1f}s"/>'
        )

    # title: every letter decodes out of scrambling katakana, then a blue light sweeps through
    period = 9.0
    title_size, title_x, title_y = 250, 64, 318
    slots, cx = [], title_x
    for ch in NAME:
        lw = DISPLAY.width(ch, title_size)
        slots.append((ch, cx, lw))
        cx += lw + 6
    title_w = cx - 6 - title_x
    whole = "".join(DISPLAY.path(ch, title_size, x, title_y) for ch, x, _ in slots)

    frame = 0.07
    letters, scramble = [], []
    for i, (ch, x, lw) in enumerate(slots):
        start = 0.15 + i * 0.09
        n = 4 + i
        for j in range(n):
            a, b = start + j * frame, start + (j + 1) * frame
            cls = f"s{i}_{j}"
            style.append(
                f"@keyframes {cls}{{0%{{opacity:0}}{pct(a, period)}{{opacity:1}}{pct(b, period)}{{opacity:0}}100%{{opacity:0}}}}"
                f".{cls}{{opacity:0;animation:{cls} {period}s step-end infinite}}"
            )
            glyph = JP.centered(rnd.choice(KATAKANA), 190, x + lw / 2, title_y - 88, max_w=lw * 1.05)
            scramble.append(f'<path class="{cls}" d="{glyph}"/>')
        land = start + n * frame
        cls = f"f{i}"
        style.append(
            f"@keyframes {cls}{{0%{{opacity:0}}{pct(land, period)}{{opacity:1}}100%{{opacity:1}}}}"
            f".{cls}{{animation:{cls} {period}s step-end infinite}}"
        )
        letters.append(f'<path class="{cls}" d="{DISPLAY.path(ch, title_size, x, title_y)}"/>')
    style.append(
        "@keyframes sweep{0%,15%{transform:translateX(-260px)}30%,100%"
        f"{{transform:translateX({title_x + title_w + 80:.0f}px)}}}}"
        f".sw{{animation:sweep {period}s cubic-bezier(.55,0,.35,1) infinite}}"
    )

    # underline: draws once, then a spark runs along it
    style.append(
        "@keyframes bar{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        ".bar{transform-origin:70px 0;animation:bar 1s 1.1s cubic-bezier(.6,0,.1,1) backwards}"
        f"@keyframes spark{{from{{transform:translateX(0)}}to{{transform:translateX({title_w - 96:.0f}px)}}}}"
        ".spark{animation:spark 2.4s 2.2s cubic-bezier(.5,0,.5,1) infinite alternate backwards}"
    )

    # right column: 寿太流 with ジュタル as furigana, then a hanko seal
    jp_size = 86
    jp_x = w - 70 - jp_size - 26
    kanji = JP.vertical(KANJI, jp_size, jp_x, 54)
    kana = JP.vertical(KANA, 20, jp_x + jp_size + 8, 66)
    for i in range(len(KANJI)):
        style.append(f".k{i}{{animation:drop .7s {1.0 + i * 0.16:.2f}s cubic-bezier(.2,.8,.2,1.2) backwards}}")
    style.append(
        "@keyframes drop{from{opacity:0;transform:translateY(-34px)}}"
        "@keyframes fade{from{opacity:0}}.kana{animation:fade 1s 1.7s backwards}"
    )
    seal, seal_x = 66, jp_x + (jp_size - 66) / 2
    seal_y = 54 + jp_size * len(KANJI) + 16
    style.append(
        ".seal{transform-box:fill-box;transform-origin:center;transform:rotate(-5deg);"
        "animation:stamp .55s 2s cubic-bezier(.3,1.6,.5,1) backwards}"
        "@keyframes stamp{from{opacity:0;transform:scale(2.4) rotate(-18deg)}}"
        ".ring{transform-box:fill-box;transform-origin:center;opacity:0;animation:ring 2.6s 2.5s ease-out infinite}"
        "@keyframes ring{0%{opacity:.9;transform:rotate(-5deg) scale(1)}100%{opacity:0;transform:rotate(-5deg) scale(1.9)}}"
    )

    # typing line: one group per phrase, each owns a third of a 12 s cycle
    t_period, n_ph = 12, len(t["phrases"])
    type_size, type_x, type_y = 26, 104, 392
    char_w = MONO.width("M", type_size)
    phrases = []
    for i, p in enumerate(t["phrases"]):
        pw = char_w * len(p)
        a, b = i * 100 / n_ph, (i + 1) * 100 / n_ph
        span = b - a
        style.append(
            f"@keyframes v{i}{{0%{{opacity:0}}{a:.2f}%{{opacity:1}}{b - 0.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
            f".v{i}{{opacity:{1 if i == 0 else 0};animation:v{i} {t_period}s steps(1) infinite}}"
            f"@keyframes c{i}{{0%,{a:.2f}%{{transform:none;animation-timing-function:steps({len(p)})}}"
            f"{a + span * 0.38:.2f}%{{transform:translateX({pw:.1f}px)}}"
            f"{a + span * 0.8:.2f}%{{transform:translateX({pw:.1f}px);animation-timing-function:steps({len(p)})}}"
            f"{b - 0.5:.2f}%,100%{{transform:none}}}}"
            f".c{i}{{animation:c{i} {t_period}s infinite}}"
        )
        if i == 0:
            style.append(f"@media (prefers-reduced-motion: reduce){{.c0{{transform:translateX({pw:.1f}px)}}}}")
        # the text is revealed by a clip rect that slides in step by step; the cursor rides on its edge
        phrases.append(
            f'<clipPath id="tc{i}"><rect class="c{i}" x="{type_x - pw - 2:.1f}" y="{type_y - 30}" width="{pw + 2:.1f}" height="40"/></clipPath>'
            f'<g class="v{i}"><path clip-path="url(#tc{i})" fill="{c["ink"]}" d="{MONO.path(p, type_size, type_x, type_y)}"/>'
            f'<g class="c{i}"><rect class="cur" x="{type_x + 2}" y="{type_y - 22}" width="13" height="27" fill="{ACCENT}"/></g></g>'
        )
    style.append(
        "@keyframes blink{50%{opacity:0}}.cur{animation:blink 1s steps(1) infinite}"
        "@keyframes pulse{50%{opacity:.2}}.dot{animation:pulse 1.6s ease-in-out infinite}"
        f"@keyframes scan{{from{{transform:translateY(-60px)}}to{{transform:translateY({h + 20}px)}}}}"
        ".scan{animation:scan 5s linear infinite}"
    )

    meta_left = MONO.path(t["left"], 16, 70, 66, 1.5)
    handle = "UTC+5 · @JUTARU-DEV"
    hw = MONO.width(handle, 16, 1.5)
    meta_right = MONO.path(handle, 16, jp_x - 44 - hw, 66, 1.5)
    grain_def = (
        f'<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
        f'<feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 {c["grain"]} 0"/></filter>'
        if c["grain"] else ""
    )
    grain_layer = f'<rect width="{w}" height="{h}" filter="url(#grain)"/>' if c["grain"] else ""
    kanji_paths = "".join(f'<path class="k{i}" d="{d}"/>' for i, d in enumerate(kanji))
    monogram = DISPLAY.centered("J", 44, seal_x + seal / 2 - 11, seal_y + seal / 2) + DISPLAY.centered(
        "T", 44, seal_x + seal / 2 + 11, seal_y + seal / 2
    )

    body = f"""
<defs>
  {''.join(defs)}
  <clipPath id="titleClip"><path d="{whole}"/></clipPath>
  <clipPath id="titleBox"><rect x="0" y="40" width="{title_x + title_w + 30:.0f}" height="{title_y - 30}"/></clipPath>
  <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset="1" stop-color="{ACCENT}" stop-opacity=".12"/></linearGradient>
  <linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset=".5" stop-color="{ACCENT}"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient>
  <linearGradient id="fadeV" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".25" stop-color="#fff"/><stop offset=".75" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <mask id="rainMask"><rect width="{w}" height="{h}" fill="url(#fadeV)"/></mask>
  {grain_def}
</defs>
<rect width="{w}" height="{h}" fill="{c['bg']}"/>
<g mask="url(#rainMask)" fill="{ACCENT}" opacity="{c['rain']}">{''.join(rain)}</g>
<rect class="scan" x="0" y="0" width="{w}" height="60" fill="url(#sg)"/>
<path fill="{c['muted']}" d="{meta_left}"/>
<circle class="dot" cx="{jp_x - 26}" cy="60" r="5" fill="{ACCENT}"/>
<path fill="{c['muted']}" d="{meta_right}"/>
<g clip-path="url(#titleBox)">
  <g fill="{ACCENT}">{''.join(scramble)}</g>
  <g fill="{c['ink']}">{''.join(letters)}</g>
</g>
<g clip-path="url(#titleClip)"><rect class="sw" x="0" y="60" width="220" height="280" fill="url(#beam)" transform="skewX(-18)"/></g>
<rect class="bar" x="70" y="{title_y + 14}" width="{title_w - 6:.0f}" height="6" fill="{ACCENT}"/>
<rect class="spark" x="70" y="{title_y + 14}" width="90" height="6" fill="#ffffff" opacity=".75"/>
<g fill="{ACCENT}">{kanji_paths}</g>
<path class="kana" fill="{c['muted']}" d="{''.join(kana)}"/>
<rect class="ring" x="{seal_x:.1f}" y="{seal_y}" width="{seal}" height="{seal}" fill="none" stroke="{ACCENT}" stroke-width="2"/>
<g class="seal">
  <rect x="{seal_x:.1f}" y="{seal_y}" width="{seal}" height="{seal}" fill="{ACCENT}"/>
  <path fill="#ffffff" d="{monogram}"/>
</g>
<path fill="{ACCENT}" d="{MONO.path('>', type_size, 70, type_y)}"/>
{''.join(phrases)}
{grain_layer}
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{c['line']}"/>
"""
    return svg(w, h, body, "".join(style) + REDUCED, f"Jutaru — {t['phrases'][0]}")


# ---------------------------------------------------------------- section headers

# one kanji per section, stamped like a seal
SECTIONS = {
    "about": ("我", {"en": "ABOUT", "ru": "ОБО МНЕ"}),  # self
    "projects": ("作", {"en": "PROJECTS", "ru": "ПРОЕКТЫ"}),  # make, create
    "stack": ("技", {"en": "STACK", "ru": "СТЕК"}),  # craft, technique
    "activity": ("動", {"en": "ACTIVITY", "ru": "АКТИВНОСТЬ"}),  # motion
    "contact": ("縁", {"en": "CONTACT", "ru": "СВЯЗЬ"}),  # bond, connection
}


def section(idx: int, kanji: str, title: str, theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 110
    num = MONO.path(f"{idx:02d}", 22, 0, 72)
    tx = MONO.width("00", 22) + 22
    tsize = 58
    tpath = DISPLAY.path(title, tsize, tx, 78, 2)
    line_x = tx + DISPLAY.width(title, tsize, 2) + 28
    seal = 64
    seal_x, seal_y = w - seal - 30, (h - seal) / 2
    line_end = seal_x - 30
    span = line_end - line_x
    style = (
        "@keyframes draw{from{transform:scaleX(0)}}"
        f".ln{{transform-origin:{line_x:.0f}px 0;animation:draw 1.1s .15s cubic-bezier(.6,0,.1,1) backwards}}"
        f"@keyframes run{{from{{transform:translateX(0)}}to{{transform:translateX({span - 40:.0f}px)}}}}"
        ".run{animation:run 2.8s 1.2s cubic-bezier(.6,0,.4,1) infinite alternate backwards}"
        ".seal{transform-box:fill-box;transform-origin:center;transform:rotate(-5deg);"
        "animation:stamp .5s .9s cubic-bezier(.3,1.6,.5,1) backwards}"
        "@keyframes stamp{from{opacity:0;transform:scale(2.3) rotate(-20deg)}}"
        ".ring{transform-box:fill-box;transform-origin:center;opacity:0;animation:ring 3s 1.4s ease-out infinite}"
        "@keyframes ring{0%{opacity:.8;transform:rotate(-5deg) scale(1)}100%{opacity:0;transform:rotate(-5deg) scale(1.7)}}"
        "@keyframes rise{from{opacity:0;transform:translateY(16px)}}"
        ".tt{animation:rise .6s cubic-bezier(.2,.8,.2,1) backwards}"
        + REDUCED
    )
    body = (
        f'<path class="tt" fill="{ACCENT}" d="{num}"/>'
        f'<path class="tt" style="animation-delay:.08s" fill="{c["ink"]}" d="{tpath}"/>'
        f'<rect class="ln" x="{line_x:.0f}" y="54" width="{span:.0f}" height="2" fill="{c["line"]}"/>'
        f'<rect class="run" x="{line_x:.0f}" y="53" width="40" height="4" fill="{ACCENT}"/>'
        f'<rect class="ring" x="{seal_x}" y="{seal_y}" width="{seal}" height="{seal}" fill="none" stroke="{ACCENT}" stroke-width="2"/>'
        f'<g class="seal"><rect x="{seal_x}" y="{seal_y}" width="{seal}" height="{seal}" fill="{ACCENT}"/>'
        f'<path fill="#ffffff" d="{JP.centered(kanji, 42, seal_x + seal / 2, seal_y + seal / 2)}"/></g>'
    )
    return svg(w, h, body, style, title)


# ---------------------------------------------------------------- buttons

def pill(label: str, active: bool, theme: str, w: int = 72) -> str:
    c = THEMES[theme]
    h, size = 40, 15
    lw = MONO.width(label, size, 2)
    fg = "#ffffff" if active else c["ink"]
    body = (
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="{ACCENT if active else c["bg"]}" '
        f'stroke="{ACCENT if active else c["line"]}" stroke-width="2"/>'
        f'<path fill="{fg}" d="{MONO.path(label, size, (w - lw) / 2, 26, 2)}"/>'
    )
    return svg(w, h, body, "", label)


# 20×20 line icons, drawn in the accent colour
ICONS = {
    "TELEGRAM": "M2 9.6L18.6 3.2L15.6 17.2L10.4 12.8L7.4 11.4Z M18.6 3.2L10.4 12.8L9.6 16.8L12.4 14.6",
    "EMAIL": "M1.5 4.5H18.5V16.5H1.5Z M1.5 5L10 11.5L18.5 5",
}


def button(label: str, theme: str) -> str:
    """Contact button: icon, label, arrow; a light slides along the bottom edge."""
    c = THEMES[theme]
    size, h = 16, 48
    lw = MONO.width(label, size, 2)
    icon_x, text_x = 20, 52
    w = int(text_x + lw + 54)
    style = (
        f"@keyframes glide{{0%{{transform:translateX(-60px)}}100%{{transform:translateX({w}px)}}}}"
        ".gl{animation:glide 2.6s cubic-bezier(.6,0,.4,1) infinite}"
        "@keyframes nudge{0%,60%,100%{transform:none}75%{transform:translate(4px,-4px)}}"
        ".arw{animation:nudge 2.6s ease-in-out infinite}"
        "@keyframes bob{0%,100%{transform:none}50%{transform:translateY(-2px)}}"
        ".ic{animation:bob 2.6s ease-in-out infinite}" + REDUCED
    )
    body = (
        f'<clipPath id="edge"><rect x="0" y="{h - 3}" width="{w}" height="3"/></clipPath>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="2"/>'
        f'<g clip-path="url(#edge)"><rect class="gl" x="0" y="{h - 3}" width="60" height="3" fill="{ACCENT}"/></g>'
        f'<g class="ic"><path transform="translate({icon_x} 14)" d="{ICONS[label]}" fill="none" stroke="{ACCENT}" '
        f'stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></g>'
        f'<path fill="{c["ink"]}" d="{MONO.path(label, size, text_x, 30, 2)}"/>'
        f'<g class="arw">{arrow(w - 34, 31, 13, ACCENT, 2.2)}</g>'
    )
    return svg(w, h, body, style, label)


# ---------------------------------------------------------------- projects

PROJECTS = {
    "envsonar": {
        "name": "ENVSONAR",
        "lines": {
            "en": ("Finds env vars your code reads but .env.example forgot.", "Knows .NET config, pydantic, Prisma, compose and SDKs."),
            "ru": ("Находит переменные, которые код читает, а .env.example забыл.", "Понимает конфиг .NET, pydantic, Prisma, compose и SDK."),
        },
        "tags": {"en": "NODE.JS · CLI · 0 DEPENDENCIES · MIT", "ru": "NODE.JS · CLI · 0 ЗАВИСИМОСТЕЙ · MIT"},
    },
}


def project_card(key: str, lang: str, theme: str) -> str:
    """Project card: name, two lines, tags; a sonar sweeps on the right and lights up the keys it finds."""
    c = THEMES[theme]
    p = PROJECTS[key]
    w, h = 1200, 200
    pad = 40
    name_size = 56
    name_w = DISPLAY.width(p["name"], name_size, 3)
    l1, l2 = p["lines"][lang]
    # sonar
    cx, cy, r = w - 140, h / 2, 72
    period = 4.0
    blips = [(-60, 0.55), (35, 0.8), (150, 0.4), (230, 0.7)]  # (degrees clockwise from 12 o'clock, radius share)
    style = (
        f"@keyframes sweep{{to{{transform:rotate(360deg)}}}}"
        f".sw{{transform-origin:{cx}px {cy}px;animation:sweep {period}s linear infinite}}"
        f"@keyframes ping{{0%{{opacity:.7;transform:scale(.08)}}100%{{opacity:0;transform:scale(1)}}}}"
        f".pg{{transform-origin:{cx}px {cy}px;animation:ping {period / 2}s ease-out infinite}}"
        "@keyframes blip{0%{opacity:1;transform:scale(1.6)}12%{transform:scale(1)}70%,100%{opacity:0}}"
        ".bl{transform-box:fill-box;transform-origin:center;opacity:0;animation:blip " + f"{period}s linear infinite}}"
        f"@keyframes glide{{0%{{transform:translateX(-160px)}}100%{{transform:translateX({w}px)}}}}"
        ".gl{animation:glide 3.4s cubic-bezier(.6,0,.4,1) infinite}"
        "@keyframes nudge{0%,60%,100%{transform:none}75%{transform:translate(5px,-5px)}}"
        ".arw{animation:nudge 2.6s ease-in-out infinite}"
        "@keyframes rise{from{opacity:0;transform:translateY(14px)}}"
        ".tt{animation:rise .6s cubic-bezier(.2,.8,.2,1) backwards}" + REDUCED
    )
    import math
    def polar(deg: float, rad: float) -> tuple[float, float]:
        a = math.radians(deg)
        return cx + rad * math.sin(a), cy - rad * math.cos(a)
    tail_x, tail_y = polar(-50, r)
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{rr:.0f}" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>' for rr in (r / 3, r * 2 / 3, r))
    cross = (
        f'<path d="M{cx - r} {cy}H{cx + r}M{cx} {cy - r}V{cy + r}" stroke="{c["line"]}" stroke-width="1"/>'
    )
    dots = "".join(
        f'<circle class="bl" style="animation-delay:{(deg % 360) / 360 * period - period:.2f}s" '
        f'cx="{polar(deg, share * r)[0]:.1f}" cy="{polar(deg, share * r)[1]:.1f}" r="4.5" fill="{ACCENT}"/>'
        for deg, share in blips
    )
    sonar = (
        f'<linearGradient id="trail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{ACCENT}" stop-opacity=".28"/></linearGradient>'
        + rings + cross
        + f'<circle class="pg" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ACCENT}" stroke-width="2"/>'
        + f'<g class="sw"><path d="M{cx} {cy}L{tail_x:.1f} {tail_y:.1f}A{r} {r} 0 0 1 {cx} {cy - r}Z" fill="url(#trail)"/>'
        + f'<path d="M{cx} {cy}V{cy - r}" stroke="{ACCENT}" stroke-width="2.5"/></g>'
        + dots
        + f'<circle cx="{cx}" cy="{cy}" r="4" fill="{ACCENT}"/>'
    )
    body = (
        f'<clipPath id="edge"><rect x="0" y="{h - 3}" width="{w}" height="3"/></clipPath>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="2"/>'
        f'<g clip-path="url(#edge)"><rect class="gl" x="0" y="{h - 3}" width="160" height="3" fill="{ACCENT}"/></g>'
        f'<path class="tt" fill="{c["ink"]}" d="{DISPLAY.path(p["name"], name_size, pad, 74, 3)}"/>'
        f'<g class="arw">{arrow(pad + name_w + 20, 70, 18, ACCENT, 2.6)}</g>'
        f'<path class="tt" style="animation-delay:.08s" fill="{c["ink"]}" d="{MONO.path(l1, 18, pad, 114)}"/>'
        f'<path class="tt" style="animation-delay:.14s" fill="{c["muted"]}" d="{MONO.path(l2, 18, pad, 142)}"/>'
        f'<path class="tt" style="animation-delay:.2s" fill="{ACCENT}" d="{MONO.path(p["tags"][lang], 13, pad, 176, 2)}"/>'
        + sonar
    )
    return svg(w, h, body, style, f'{p["name"]}: {l1}')


# ---------------------------------------------------------------- footer

def footer(lang: str, theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 130
    text = {"en": "JUTARU · BUILT IN KAZAKHSTAN", "ru": "JUTARU · СДЕЛАНО В КАЗАХСТАНЕ"}[lang]
    tw = MONO.width(text, 16, 2)
    kw = JP.width(KANJI, 30, 10)
    style = (
        "@keyframes run{from{transform:translateX(-160px)}to{transform:translateX(1200px)}}"
        ".run{animation:run 3.6s cubic-bezier(.6,0,.4,1) infinite}"
        "@keyframes breathe{50%{opacity:.45}}.kj{animation:breathe 3s ease-in-out infinite}" + REDUCED
    )
    body = (
        f'<rect y="20" width="{w}" height="2" fill="{c["line"]}"/>'
        f'<rect class="run" y="19" width="160" height="4" fill="{ACCENT}"/>'
        f'<path class="kj" fill="{ACCENT}" d="{JP.path(KANJI, 30, (w - kw) / 2, 80, 10)}"/>'
        f'<path fill="{c["muted"]}" d="{MONO.path(text, 16, (w - tw) / 2, 114, 2)}"/>'
    )
    return svg(w, h, body, style, text)


def main() -> None:
    for old in OUT.glob("*.svg"):
        old.unlink()
    for theme in THEMES:
        for lang in ("en", "ru"):
            write(f"banner-{lang}-{theme}.svg", banner(lang, theme))
            write(f"footer-{lang}-{theme}.svg", footer(lang, theme))
            for i, (key, (kanji, titles)) in enumerate(SECTIONS.items(), 1):
                write(f"section-{key}-{lang}-{theme}.svg", section(i, kanji, titles[lang], theme))
            for key in PROJECTS:
                write(f"project-{key}-{lang}-{theme}.svg", project_card(key, lang, theme))
            write(f"lang-{lang}-on-{theme}.svg", pill(lang.upper(), True, theme))
            write(f"lang-{lang}-off-{theme}.svg", pill(lang.upper(), False, theme))
        write(f"btn-telegram-{theme}.svg", button("TELEGRAM", theme))
        write(f"btn-email-{theme}.svg", button("EMAIL", theme))
    print("assets:", len(list(OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
