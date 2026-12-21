#!/usr/bin/env python3
"""
Perinea — generatore dei materiali di stampa
=============================================

Genera, in vettoriale puro (nessun font incorporato: tutti i testi sono
tracciati in curve di Bézier):

  1. biglietto da visita RETTO  (85×55 mm + vivo 3 mm = 91×61 mm)  → SVG + PDF
  2. biglietto da vista RETRO   (idem)                              → SVG + PDF
  3. timbro tondo automatico 40 mm (artwork nero per incisione)     → SVG + PDF
  4. anteprime PNG (mockup) per controllo visivo

Design conforme a docs/studio-design-scientifico.md (brandbook):
  - Concept A «Il Bacino» per il mark
  - palette cream/sage/terracotta/ink (tailwind.config.ts)
  - Cormorant Garamond (display) + Nunito Sans (testo/eyebrow)
  - eyebrow tracked maiuscolo, solo terracotta-600/700 su chiaro,
    terracotta-300 su scuro (contrasto AA)

Uso:
    python3 build_print.py

Dipendenze (venv): fonttools, reportlab, svglib, pymupdf, pillow
I font variabili vengono scaricati da Google Fonts (OFL) alla prima esecuzione.
"""

from __future__ import annotations

import math
import os
import sys
import urllib.request

# ---------------------------------------------------------------------------
# Path
# ---------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(HERE, "fonts")
OUT_DIR = os.path.dirname(HERE)  # brand/print
OUT_BIGLIETTI = os.path.join(OUT_DIR, "biglietti")
OUT_TIMBRO = os.path.join(OUT_DIR, "timbro")
OUT_ANTEPRIME = os.path.join(OUT_DIR, "anteprime")

# ---------------------------------------------------------------------------
# Palette (da tailwind.config.ts)
# ---------------------------------------------------------------------------

CREAM = "#FAF6F0"
SAND = "#F2EBE1"
INK = "#2C332B"
INK_70 = "#6A6D66"          # blend ink 70% su cream (4,83:1)
SAGE_100 = "#E1E9E0"
SAGE_200 = "#C6D4C3"
SAGE_600 = "#4E6A4D"
SAGE_700 = "#41563F"
SAGE_900 = "#2F3C2D"
ON_DARK = "#FAF6F0"
ON_DARK_2 = "#D1D0C9"       # blend cream 80% su sage-900
ON_DARK_FINE = "#B5B8AE"    # blend cream 65% su sage-900 (5,7:1)
DIVIDER_DARK = "#626B5E"    # blend cream 25% su sage-900
TERRA_200 = "#EDCBB6"
TERRA_300 = "#E1AC8F"       # testo accent su scuro (4,69:1)
TERRA_400 = "#D48E6D"       # nucleo su scuro (grafica)
TERRA_500 = "#C07A5E"       # nucleo su chiaro
TERRA_600 = "#A96449"       # regola/enfasi su chiaro
STAMP_BLACK = "#000000"

# ---------------------------------------------------------------------------
# Geometria marchio Concept A «Il Bacino» (viewBox 64×64)
#   arco: M13 24 C13 45 23 56 32 56 C41 56 51 45 51 24   (stroke 7, round cap)
#   nucleo: circle (32, 37) r 7.5
#   bounding visivo: x 9.5..54.5, y 20.5..59.5  (arco 38×32 + stroke)
# ---------------------------------------------------------------------------

MARK_ARC = "M13 24 C13 45 23 56 32 56 C41 56 51 45 51 24"
MARK_ARC_X0, MARK_ARC_X1 = 13.0, 51.0
MARK_VIS_X0, MARK_VIS_X1 = 9.5, 54.5
MARK_VIS_Y0, MARK_VIS_Y1 = 20.5, 59.5
MARK_ARC_W = MARK_ARC_X1 - MARK_ARC_X0  # 38


def fmt(v: float) -> str:
    """Number → string compatibile SVG."""
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


# ---------------------------------------------------------------------------
# Font: scaricamento (Google Fonts, OFL) + instanziazione pesi statici
# ---------------------------------------------------------------------------

GITHUB_API = "https://api.github.com/repos/google/fonts/contents/"

VAR_SOURCES = {
    "CormorantGaramond-var.ttf": GITHUB_API + "ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf",
    "NunitoSans-var.ttf": GITHUB_API + "ofl/nunitosans/NunitoSans%5BYTLC,opsz,wdth,wght%5D.ttf",
}

STATIC_JOBS = {
    "cormorant-600.ttf": ("CormorantGaramond-var.ttf", {"wght": 600}),
    "nunito-400.ttf": ("NunitoSans-var.ttf", {"wght": 400}),
    "nunito-600.ttf": ("NunitoSans-var.ttf", {"wght": 600}),
    "nunito-700.ttf": ("NunitoSans-var.ttf", {"wght": 700}),
}


def ensure_fonts() -> None:
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    os.makedirs(FONTS_DIR, exist_ok=True)

    for fname, url in VAR_SOURCES.items():
        path = os.path.join(FONTS_DIR, fname)
        if not os.path.exists(path):
            print(f"  scarico {fname} …")
            req = urllib.request.Request(url, headers={"Accept": "application/vnd.github.raw"})
            with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
                f.write(r.read())

    for out_name, (src_name, pin) in STATIC_JOBS.items():
        out_path = os.path.join(FONTS_DIR, out_name)
        if os.path.exists(out_path):
            continue
        print(f"  instanzio {out_name} (wght={pin['wght']}) …")
        f = TTFont(os.path.join(FONTS_DIR, src_name))
        axes = {a.axisTag: a.defaultValue for a in f["fvar"].axes}
        axes.update(pin)
        inst = instantiateVariableFont(f, axes, inplace=True)
        inst.save(out_path)


# ---------------------------------------------------------------------------
# Font: misura + contorni vettoriali
# ---------------------------------------------------------------------------

class Font:
    def __init__(self, path: str):
        from fontTools.ttLib import TTFont

        self.ttf = TTFont(path, lazy=True)
        self.upem = self.ttf["head"].unitsPerEm
        self.cmap = self.ttf.getBestCmap()
        self.hmtx = self.ttf["hmtx"]
        self._gs = self.ttf.getGlyphSet()

    def _name(self, ch: str) -> str:
        return self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))

    def advance_em(self, ch: str) -> float:
        return self.hmtx[self._name(ch)][0] / self.upem

    def path_d(self, ch: str) -> str:
        from fontTools.pens.svgPathPen import SVGPathPen

        pen = SVGPathPen(self._gs)
        self._gs[self._name(ch)].draw(pen)
        return pen.getCommands()

    def width(self, s: str, size: float, tracking: float = 0.0) -> float:
        w = sum(self.advance_em(c) for c in s) * size
        if len(s) > 1:
            w += tracking * (len(s) - 1)
        return w


FONTS: dict[str, Font] = {}


def font(key: str) -> Font:
    if key not in FONTS:
        FONTS[key] = Font(os.path.join(FONTS_DIR, key))
    return FONTS[key]


# ---------------------------------------------------------------------------
# Emitter SVG
# ---------------------------------------------------------------------------

def svg_wrap(w_mm: float, h_mm: float, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(w_mm)}mm" '
        f'height="{fmt(h_mm)}mm" viewBox="0 0 {fmt(w_mm)} {fmt(h_mm)}">\n'
        f"{body}\n</svg>\n"
    )


def text_el(
    fkey: str,
    s: str,
    x: float,
    y: float,
    size: float,
    fill: str,
    tracking: float = 0.0,
    anchor: str = "start",
) -> str:
    """Testo come tracciati (path), con eventuale tracking e ancoraggio."""
    f = font(fkey)
    w = f.width(s, size, tracking)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    sc = size / f.upem
    parts = []
    cx = x
    for ch in s:
        d = f.path_d(ch)
        if d:
            parts.append(
                f'<path d="{d}" transform="translate({fmt(cx)},{fmt(y)}) '
                f'scale({fmt(sc)},{fmt(-sc)})"/>'
            )
        cx += f.advance_em(ch) * size + tracking
    inner = "".join(parts)
    return f'<g fill="{fill}">{inner}</g>'


def arc_text_el(
    fkey: str,
    s: str,
    cx: float,
    cy: float,
    radius: float,
    size: float,
    fill: str,
    tracking: float = 0.0,
    top: bool = True,
) -> str:
    """Testo su arco circolare (tipografia da timbro).

    top=True  : testo sulla sommità, cimie verso l'esterno (lettura sx→dx)
    top=False : testo sul fondo, cimie verso il centro  (lettura sx→dx)
    """
    f = font(fkey)
    advances = [f.advance_em(c) * size for c in s]
    total = sum(advances) + tracking * (len(s) - 1)
    half = total / 2.0
    parts = []
    cursor = 0.0
    for i, ch in enumerate(s):
        center_len = cursor + advances[i] / 2.0
        a = (center_len - half) / radius  # radianti rispetto al centro dell'arco
        deg = math.degrees(a)
        if top:
            px = cx + radius * math.sin(a)
            py = cy - radius * math.cos(a)
            rot = deg
        else:
            px = cx + radius * math.sin(a)
            py = cy + radius * math.cos(a)
            rot = -deg
        d = f.path_d(ch)
        if d:
            sc = size / f.upem
            parts.append(
                f'<path d="{d}" transform="translate({fmt(px)},{fmt(py)}) '
                f'rotate({fmt(rot)}) scale({fmt(sc)},{fmt(-sc)})"/>'
            )
        cursor += advances[i] + tracking
    inner = "".join(parts)
    return f'<g fill="{fill}">{inner}</g>'


def mark_el(
    x: float,
    y: float,
    arc_w: float,
    arc_color: str,
    dot_color: str,
) -> tuple[str, float, float, float]:
    """Marchio «Il Bacino» in posizione.

    x,y = angolo alto-sinistra del bounding box visivo dell'arco (64-units).
    Ritorna (svg, vis_x0, vis_y0, vis_y1) in mm.
    """
    s = arc_w / MARK_ARC_W
    vis_x0 = x + MARK_VIS_X0 * s
    vis_y0 = y + MARK_VIS_Y0 * s
    vis_y1 = y + MARK_VIS_Y1 * s
    el = (
        f'<g transform="translate({fmt(x)},{fmt(y)}) scale({fmt(s)})">'
        f'<path d="{MARK_ARC}" fill="none" stroke="{arc_color}" stroke-width="7" '
        f'stroke-linecap="round"/>'
        f'<circle cx="32" cy="37" r="7.5" fill="{dot_color}"/>'
        f"</g>"
    )
    return el, vis_x0, vis_y0, vis_y1


def wordmark_el(
    fkey: str,
    x: float,
    baseline: float,
    size: float,
    text_color: str,
    dot_color: str,
) -> tuple[str, float]:
    """Wordmark «Perinea» + punto terracotta. Ritorna (svg, larghezza)."""
    f = font(fkey)
    w_word = f.width("Perinea", size)
    w_dot = f.width(".", size)
    el = text_el(fkey, "Perinea", x, baseline, size, text_color)
    el += text_el(fkey, ".", x + w_word, baseline, size, dot_color)
    return el, w_word + w_dot


def rect(x, y, w, h, fill, rx=0.0, stroke=None, sw=0.0) -> str:
    r = f' rx="{fmt(rx)}"' if rx else ""
    s = f' stroke="{stroke}" stroke-width="{fmt(sw)}"' if stroke else ""
    return (f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}"{r} '
            f'fill="{fill}"{s}/>')


def circle(cx, cy, r, fill) -> str:
    return f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}" fill="{fill}"/>'


def check(label: str, x0: float, x1: float, y0: float, y1: float,
          safe=(5.0, 80.0, 5.0, 50.0)) -> None:
    """Controlla che un elemento essenziale stia nella zona di sicurezza 5 mm."""
    sx0, sx1, sy0, sy1 = safe
    problems = []
    if x0 < sx0:
        problems.append(f"sinistra {x0:.1f} < {sx0}")
    if x1 > sx1:
        problems.append(f"destra {x1:.1f} > {sx1}")
    if y0 < sy0:
        problems.append(f"alto {y0:.1f} < {sy0}")
    if y1 > sy1:
        problems.append(f"basso {y1:.1f} > {sy1}")
    status = "OK " if not problems else "!! "
    print(f"  [{status}] {label}: x {x0:.1f}–{x1:.1f}  y {y0:.1f}–{y1:.1f}"
          + (f"   ← {', '.join(problems)}" if problems else ""))


# ---------------------------------------------------------------------------
# 1. Biglietto — RETTO
# ---------------------------------------------------------------------------

BLEED = 3.0
CARD_W, CARD_H = 85.0, 55.0
ART_W, ART_H = CARD_W + 2 * BLEED, CARD_H + 2 * BLEED  # 91 × 61


def build_front() -> str:
    print("retto (fronte):")
    b = []

    # fondo cream a vivo
    b.append(rect(-BLEED, -BLEED, ART_W, ART_H, CREAM))

    # --- lockup alto a sinistra -------------------------------------------
    mark, mx0, my0, my1 = mark_el(7.0, 4.3, 8.0, SAGE_700, TERRA_500)
    # allinea centro ottico del marchio con il centro del wordmark
    wm_size = 7.6
    wm_baseline = 15.2
    wm_x = 21.5
    wm_center = wm_baseline - 0.33 * wm_size  # centro approssimato delle maiuscole
    mark_center = (my0 + my1) / 2
    dy = wm_center - mark_center
    mark, mx0, my0, my1 = mark_el(7.0, 4.3 + dy, 8.0, SAGE_700, TERRA_500)
    b.append(mark)
    wm_el, wm_w = wordmark_el("cormorant-600.ttf", wm_x, wm_baseline, wm_size,
                              SAGE_900, TERRA_500)
    b.append(wm_el)
    b.append(text_el("nunito-400.ttf", "OSTETRICA · SALUTE PELVICA",
                     wm_x + 0.2, wm_baseline + 4.0, 1.9, SAGE_600, tracking=0.55))
    check("lockup", mx0, wm_x + wm_w, my0, wm_baseline + 4.0)

    # --- blocco nome in basso a sinistra ----------------------------------
    b.append(rect(7.0, 36.8, 7.0, 0.45, TERRA_600, rx=0.22))
    name = "Dott.ssa Isabel Lombardini"
    name_size = 5.4
    name_w = font("cormorant-600.ttf").width(name, name_size)
    b.append(text_el("cormorant-600.ttf", name, 7.0, 44.6, name_size, INK))
    tagline = "Al fianco delle donne — gravidanza, parto, post-parto"
    tag_size = 2.3
    tag_w = font("nunito-400.ttf").width(tagline, tag_size)
    b.append(text_el("nunito-400.ttf", tagline, 7.0, 49.0, tag_size, INK_70))
    check("regola+nome", 7.0, 7.0 + name_w, 36.8, 44.6)
    check("tagline", 7.0, 7.0 + tag_w, 46.6, 49.0)

    # --- eco del marchio in basso a destra (decorativo, colori tenui) ------
    echo, ex0, ey0, ey1 = mark_el(70.5, 36.8, 6.0, SAGE_200, TERRA_200)
    b.append(echo)
    print(f"  [ .. ] eco marchio: x {ex0:.1f}–{ex0 + 45.0 * 6.0 / 38:.1f}  y {ey0:.1f}–{ey1:.1f}")

    return svg_wrap(ART_W, ART_H, "\n".join(b))


# ---------------------------------------------------------------------------
# 2. Biglietto — RETRO
# ---------------------------------------------------------------------------

def build_back() -> str:
    print("retro:")
    b = []

    # fondo sage-900 a vivo
    b.append(rect(-BLEED, -BLEED, ART_W, ART_H, SAGE_900))

    # --- lockup inverso alto a sinistra -----------------------------------
    wm_size = 6.6
    wm_baseline = 14.8
    wm_x = 20.4
    wm_center = wm_baseline - 0.33 * wm_size
    # marchio: arco visivo alto 39*s → centro a wm_center
    s = 7.4 / MARK_ARC_W
    mark_y = wm_center - (MARK_VIS_Y0 + MARK_VIS_Y1) / 2 * s
    mark, mx0, my0, my1 = mark_el(7.0, mark_y, 7.4, CREAM, TERRA_400)
    b.append(mark)
    wm_el, wm_w = wordmark_el("cormorant-600.ttf", wm_x, wm_baseline, wm_size,
                              CREAM, TERRA_400)
    b.append(wm_el)
    check("lockup inverso", mx0, wm_x + wm_w, my0, wm_baseline)

    # --- divisore ----------------------------------------------------------
    b.append(rect(7.0, 20.5, 71.0, 0.2, DIVIDER_DARK))

    # --- contatti ----------------------------------------------------------
    b.append(text_el("nunito-600.ttf", "CONTATTI", 7.0, 24.8, 1.9, TERRA_300, tracking=0.5))
    b.append(circle(8.2, 29.4, 0.9, TERRA_400))
    phone = "347 093 1701"
    phone_w = font("nunito-700.ttf").width(phone, 4.0)
    b.append(text_el("nunito-700.ttf", phone, 11.0, 30.8, 4.0, CREAM))
    contact2 = "isabel@perinea.it  ·  www.perinea.it"
    c2_w = font("nunito-400.ttf").width(contact2, 2.5)
    b.append(text_el("nunito-400.ttf", contact2, 7.0, 35.2, 2.5, ON_DARK_2))
    check("contatti", 7.0, max(11.0 + phone_w, 7.0 + c2_w), 22.9, 35.2)

    # --- sedi --------------------------------------------------------------
    b.append(text_el("nunito-600.ttf", "STUDIO — NATIVE MEDICA", 7.0, 40.8, 1.9,
                     TERRA_300, tracking=0.5))
    sede1 = "Via Bazzanese 32/4 · Casalecchio di Reno (BO)"
    sede2 = "Via Emilia 239 · San Lazzaro di Savena (BO)"
    s1_w = font("nunito-400.ttf").width(sede1, 2.3)
    s2_w = font("nunito-400.ttf").width(sede2, 2.3)
    b.append(text_el("nunito-400.ttf", sede1, 7.0, 44.5, 2.3, ON_DARK_2))
    b.append(text_el("nunito-400.ttf", sede2, 7.0, 47.8, 2.3, ON_DARK_2))
    check("sedi", 7.0, 7.0 + max(s1_w, s2_w), 39.4, 47.8)

    # --- corpo legale (fuori dalla griglia editoriale, 4 mm dal taglio) ----
    piva = "P.IVA 04292041201"
    p_w = font("nunito-400.ttf").width(piva, 1.9)
    b.append(text_el("nunito-400.ttf", piva, 7.0, 51.0, 1.9, ON_DARK_FINE))
    print(f"  [ .. ] P.IVA: x 7.0–{7.0 + p_w:.1f}  y 49.6–51.0 (taglio a 55)")

    # --- eco del marchio in basso a destra (speculare al retto) -----------
    echo, ex0, ey0, ey1 = mark_el(70.5, 36.8, 6.0, SAGE_600, TERRA_600)
    b.append(echo)
    print(f"  [ .. ] eco marchio: x {ex0:.1f}–{ex0 + 45.0 * 6.0 / 38:.1f}  y {ey0:.1f}–{ey1:.1f}")

    return svg_wrap(ART_W, ART_H, "\n".join(b))


# ---------------------------------------------------------------------------
# 3. Timbro tondo automatico 40 mm (artwork nero, per incisione)
# ---------------------------------------------------------------------------

STAMP_D = 40.0


def build_stamp() -> str:
    print("timbro tondo 40 mm:")
    c = STAMP_D / 2  # centro
    b = []

    # cornici
    b.append(f'<circle cx="{fmt(c)}" cy="{fmt(c)}" r="19.3" fill="none" '
             f'stroke="{STAMP_BLACK}" stroke-width="0.5"/>')
    b.append(f'<circle cx="{fmt(c)}" cy="{fmt(c)}" r="17.5" fill="none" '
             f'stroke="{STAMP_BLACK}" stroke-width="0.18"/>')

    # testi su arco (doppio spazio fra parole: respiro tipografico)
    top_txt = "DOTT.SSA  ISABEL  LOMBARDINI"
    bot_txt = "OSTETRICA  ·  SALUTE  PELVICA"
    t_size, t_track = 2.1, 0.25
    tw = font("nunito-700.ttf").width(top_txt, t_size, t_track)
    half_deg = math.degrees((tw / 2) / 15.3)
    print(f"  testo arco alto: {tw:.1f} mm → ±{half_deg:.1f}° (limite comodo 78°)")
    b.append(arc_text_el("nunito-700.ttf", top_txt, c, c, 15.3, t_size,
                         STAMP_BLACK, tracking=t_track, top=True))
    b.append(arc_text_el("nunito-700.ttf", bot_txt, c, c, 15.3, t_size,
                         STAMP_BLACK, tracking=t_track, top=False))

    # pastiglie di separatori (ore 3 e 9)
    b.append(circle(c - 15.3, c, 0.75, STAMP_BLACK))
    b.append(circle(c + 15.3, c, 0.75, STAMP_BLACK))

    # marchio centrale (centro arco a y = 15,5 mm)
    arc_w = 12.0
    s = arc_w / MARK_ARC_W
    arc_cy = 15.5
    mx = c - 32.0 * s           # centro orizzontale arco = 32 units
    my = arc_cy - 40.0 * s      # centro verticale arco  = 40 units (media 20.5..59.5)
    b.append(mark_el(mx, my, arc_w, STAMP_BLACK, STAMP_BLACK)[0])

    # blocco centrale: wordmark + recapiti, tutto dentro il «pozzo» (r ≤ 13,5)
    # arco visivo inferiore: y 21,7 · testo ad arco inferiore: banda r 13,8..15,3
    b.append(text_el("cormorant-600.ttf", "PERINEA", c, 25.5, 3.4, STAMP_BLACK,
                     tracking=0.55, anchor="middle"))
    phone = "347 093 1701"
    p_w = font("nunito-700.ttf").width(phone, 2.1, 0.1)
    b.append(text_el("nunito-700.ttf", phone, c, 28.9, 2.1, STAMP_BLACK,
                     tracking=0.1, anchor="middle"))
    web = "perinea.it"
    w_w = font("nunito-400.ttf").width(web, 1.9)
    b.append(text_el("nunito-400.ttf", web, c, 31.8, 1.9, STAMP_BLACK,
                     anchor="middle"))
    print(f"  blocco centrale: PERINEA ok · telefono {p_w:.1f} mm · web {w_w:.1f} mm "
          f"(pozzo ≈ 20 mm al vivo del telefono)")
    check("telefono timbro", c - p_w / 2, c + p_w / 2, 27.4, 28.9,
          safe=(2.0, 38.0, 2.0, 38.0))

    return svg_wrap(STAMP_D, STAMP_D, "\n".join(b))


# ---------------------------------------------------------------------------
# 4. Scheda tecnica A4 (documento per il tipografo)
# ---------------------------------------------------------------------------

A4_W, A4_H = 210.0, 297.0
MARGIN = 18.0
COL_X = MARGIN
COL_W = A4_W - 2 * MARGIN  # 174


def build_scheda() -> str:
    print("scheda tecnica A4:")
    b = []
    TERRA_700 = "#8C5340"

    # fondo
    b.append(rect(0, 0, A4_W, A4_H, CREAM))

    # --- intestazione ------------------------------------------------------
    b.append(text_el("nunito-600.ttf", "PERINEA · DOSSIER DI STAMPA · DICEMBRE 2026",
                     COL_X, 25, 2.2, TERRA_700, tracking=0.6))
    b.append(text_el("cormorant-600.ttf", "Materiali di stampa", COL_X, 37, 9.0, INK))
    b.append(text_el("nunito-400.ttf",
                     "Dott.ssa Isabel Lombardini — biglietti da visita e timbro automatico",
                     COL_X, 43.5, 2.6, INK_70))

    # lockup in alto a destra
    wm_size = 5.6
    wm_baseline = 27.0
    s = 5.5 / MARK_ARC_W
    wm_w = font("cormorant-600.ttf").width("Perinea.", wm_size)
    total = 45.0 * s + 2.5 + wm_w
    lock_x = COL_X + COL_W - total
    wm_x = lock_x + 45.0 * s + 2.5
    wm_center = wm_baseline - 0.33 * wm_size
    box_y = wm_center - 40.0 * s
    b.append(mark_el(lock_x - MARK_VIS_X0 * s, box_y, 5.5, SAGE_700, TERRA_500)[0])
    wm_el, _ = wordmark_el("cormorant-600.ttf", wm_x, wm_baseline, wm_size,
                           SAGE_900, TERRA_500)
    b.append(wm_el)

    b.append(rect(COL_X, 47.5, COL_W, 0.3, SAGE_200))

    def head(y_rule: float, y_head: float, label: str) -> None:
        b.append(rect(COL_X, y_rule, 5.0, 0.5, TERRA_600, rx=0.25))
        b.append(text_el("nunito-600.ttf", label, COL_X, y_head, 2.8,
                         TERRA_700, tracking=0.45))

    def line(y: float, label: str, value: str) -> None:
        b.append(text_el("nunito-600.ttf", label, COL_X, y, 2.4, SAGE_700))
        lw = font("nunito-600.ttf").width(label, 2.4)
        b.append(text_el("nunito-400.ttf", value, COL_X + lw + 3.0, y, 2.4, INK))

    # --- 1 · I FILE --------------------------------------------------------
    head(55, 60.5, "1 · I FILE")
    line(66, "Retto", "biglietti/perinea-biglietto-fronte.pdf — 91 × 61 mm (85 × 55 finiti + vivo 3 mm)")
    line(70.5, "Retro", "biglietti/perinea-biglietto-retro.pdf — identiche dimensioni")
    line(75, "Timbro", "timbro/perinea-timbro-40mm.pdf — Ø 40 mm, nero 100%, scala 1:1")
    line(79.5, "Sorgenti", "SVG per ogni file + anteprime PNG (anteprime/) · PDF tecnico: scheda-tecnica-stampa.pdf")

    # --- 2 · BIGLIETTI -----------------------------------------------------
    head(88, 93.5, "2 · BIGLIETTI DA VISITA")
    line(99, "Formato", "85 × 55 mm finiti · file 91 × 61 mm con vivo di 3 mm su ogni lato")
    line(103.5, "Margini", "zona di sicurezza 5 mm dal taglio — tutto il layout è dentro")
    line(108, "Testo minimo", "5,4 pt (riga P.IVA) · tutto il resto ≥ 5,4 pt")
    line(112.5, "Carta", "patinata opaca 350 g (consigliata) · oppure effetto cotone 300–350 g")
    line(117, "Finiture", "angoli arrotondati (opzione del fornitore) · colore a vivo · niente extra")

    # --- 3 · TIMBRO --------------------------------------------------------
    head(125.5, 131, "3 · TIMBRO AUTOMATICO TONDO")
    line(136.5, "Modello", "impronta Ø 40–41 mm (Colop R-40, Trodat 46040, equivalenti)")
    line(141, "Artwork", "nero 100% · se l'impronta è Ø 41 mm il fornitore riscala del 2,5%")
    line(145.5, "Inchiostro", "nero (consigliato) o blu")
    line(150, "Minimi", "testo ≈ 6 pt sugli archi · linee da 0,18 mm")
    line(154.5, "Contenuto", "nome e ruolo ad arco · marchio, Perinea, telefono e sito al centro")

    # --- 4 · COLORI --------------------------------------------------------
    head(163, 168.5, "4 · COLORI DEL BRAND (RGB · conversione CMYK automatica dal fornitore)")
    swatches = [
        ("cream", "#FAF6F0", CREAM, True),
        ("sage-900", "#2F3C2D", SAGE_900, False),
        ("sage-700", "#41563F", SAGE_700, False),
        ("sage-600", "#4E6A4D", SAGE_600, False),
        ("terra-500", "#C07A5E", TERRA_500, False),
        ("terra-600", "#A96449", TERRA_600, False),
        ("terra-300", "#E1AC8F", TERRA_300, False),
        ("ink", "#2C332B", INK, False),
    ]
    sw_w, gap = 18.0, (COL_W - 8 * 18.0) / 7.0
    for i, (role, hexv, color, border) in enumerate(swatches):
        x = COL_X + i * (sw_w + gap)
        b.append(rect(x, 174, sw_w, 13, color, rx=1.5,
                      stroke=SAGE_100 if border else None, sw=0.2))
        b.append(text_el("nunito-600.ttf", role, x, 192, 1.95, INK))
        b.append(text_el("nunito-400.ttf", hexv, x, 195.8, 1.8, INK_70))

    # --- 5 · CHECKLIST -----------------------------------------------------
    head(203.5, 209, "5 · CHECKLIST PRE-ORDINE")
    line(214.5, "Apri i PDF", "misura 91 × 61 mm e Ø 40 mm · fronte e retro non invertiti")
    line(219, "Anteprima", "nessun testo tagliato · colori fedeli al brand")
    line(223.5, "Contenuti", "telefono 347 093 1701, email, due sedi e P.IVA verificati")
    line(228, "Prova", "chiedi la prova digitale prima del lotto completo")

    # --- 6 · DOVE ORDINARE -------------------------------------------------
    head(236, 241.5, "6 · DOVE ORDINARE")
    line(247, "Biglietti", "vistaprint.it (guida passo-passo in brand/print/README.md) · Pixartprinting, Smartpix, tipografie locali")
    line(251.5, "Timbro", "shop online Colop/Trodat · cancellerie e quickprint di zona")
    line(256, "Formati", "sempre i PDF · SVG su richiesta del fornitore")

    # --- piè di pagina -----------------------------------------------------
    b.append(rect(COL_X, 264, COL_W, 0.3, SAGE_200))
    b.append(text_el("nunito-400.ttf",
                     "Generato da brand/print/src/build_print.py · 100% vettoriale, testi tracciati · "
                     "RGB · 21 dicembre 2026",
                     COL_X, 269.5, 2.0, INK_70))

    return svg_wrap(A4_W, A4_H, "\n".join(b))


# ---------------------------------------------------------------------------
# Esportazione SVG → PDF (svglib/reportlab) → PNG anteprima (PyMuPDF)
# ---------------------------------------------------------------------------

def export_svg_pdf(name: str, svg: str, out_dir: str) -> tuple[str, str]:
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPDF
    from reportlab.pdfgen import canvas as rl_canvas

    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{name}.svg")
    pdf_path = os.path.join(out_dir, f"{name}.pdf")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)

    drawing = svg2rlg(svg_path)
    if drawing is None:
        raise RuntimeError(f"svglib non ha potuto leggere {svg_path}")
    c = rl_canvas.Canvas(pdf_path, pagesize=(drawing.width, drawing.height))
    c.setTitle(name)
    renderPDF.draw(drawing, c, 0, 0)
    c.showPage()
    c.save()
    print(f"  → {os.path.relpath(svg_path, OUT_DIR)}  +  {os.path.relpath(pdf_path, OUT_DIR)}")
    return svg_path, pdf_path


def pdf_to_png(pdf_path: str, png_path: str, dpi: int = 300) -> None:
    import pymupdf

    doc = pymupdf.open(pdf_path)
    pix = doc[0].get_pixmap(dpi=dpi)
    pix.save(png_path)
    doc.close()


# ---------------------------------------------------------------------------
# Anteprime mockup (PNG)
# ---------------------------------------------------------------------------

def _rounded(im, radius_px):
    from PIL import Image, ImageDraw

    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], radius=radius_px, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def _shadowed(card, offset=(8, 10), blur=14, alpha=95):
    from PIL import Image, ImageDraw, ImageFilter

    pad = blur * 3
    canvas = Image.new("RGBA", (card.size[0] + pad * 2, card.size[1] + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle(
        [pad + offset[0], pad + offset[1],
         pad + offset[0] + card.size[0], pad + offset[1] + card.size[1]],
        radius=getattr(card, "radius", 20), fill=(44, 51, 43, alpha),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas = Image.alpha_composite(canvas, sh)
    canvas.paste(card, (pad, pad), card)
    return canvas


def make_previews(front_png: str, back_png: str, stamp_png: str) -> None:
    from PIL import Image

    os.makedirs(ANTEPRIME_DIR := OUT_ANTEPRIME, exist_ok=True)

    # --- biglietti: fronte + retro affiancati ----------------------------
    dpi = 300
    gap = int(6 * dpi / 25.4)
    pad = int(12 * dpi / 25.4)

    cards = []
    for p in (front_png, back_png):
        im = Image.open(p).convert("RGBA")
        im = _rounded(im, radius_px=int(2.5 * dpi / 25.4))
        im.radius = int(2.5 * dpi / 25.4)
        cards.append(_shadowed(im))

    w = pad * 2 + cards[0].size[0] + gap + cards[1].size[0]
    h = pad * 2 + max(cards[0].size[1], cards[1].size[1])
    bg = Image.new("RGBA", (w, h), "#E9E3DA")
    bg.alpha_composite(cards[0], (pad, pad))
    bg.alpha_composite(cards[1], (pad + cards[0].size[0] + gap, pad))
    out = os.path.join(ANTEPRIME_DIR, "biglietti-anteprima.png")
    bg.convert("RGB").save(out)
    print(f"  → anteprime/{os.path.basename(out)}")

    # --- timbro: su carta chiara ----------------------------------------
    im = Image.open(stamp_png).convert("RGBA")
    # ritaglio circolare
    from PIL import ImageDraw

    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, im.size[0] - 1, im.size[1] - 1], fill=255)
    circ = Image.new("RGBA", im.size, (0, 0, 0, 0))
    circ.paste(im, (0, 0), mask)
    circ.radius = im.size[0] // 2
    sh = _shadowed(circ, offset=(6, 8), blur=12, alpha=80)
    pad = int(14 * dpi / 25.4)
    bg = Image.new("RGBA", (sh.size[0] + pad * 2, sh.size[1] + pad * 2), "#EDE8E0")
    bg.alpha_composite(sh, (pad, pad))
    out = os.path.join(ANTEPRIME_DIR, "timbro-anteprima.png")
    bg.convert("RGB").save(out)
    print(f"  → anteprime/{os.path.basename(out)}")


# ---------------------------------------------------------------------------

def main() -> int:
    print("== Perinea · materiali di stampa ==")
    print("font:")
    ensure_fonts()

    print("genero i vettoriali:")
    front_svg = build_front()
    back_svg = build_back()
    stamp_svg = build_stamp()
    scheda_svg = build_scheda()

    print("esporto SVG + PDF:")
    _, front_pdf = export_svg_pdf("perinea-biglietto-fronte", front_svg, OUT_BIGLIETTI)
    _, back_pdf = export_svg_pdf("perinea-biglietto-retro", back_svg, OUT_BIGLIETTI)
    _, stamp_pdf = export_svg_pdf("perinea-timbro-40mm", stamp_svg, OUT_TIMBRO)
    _, scheda_pdf = export_svg_pdf("scheda-tecnica-stampa", scheda_svg, OUT_DIR)

    print("renderizzo le anteprime PNG (300 dpi):")
    os.makedirs(OUT_ANTEPRIME, exist_ok=True)
    fp = os.path.join(OUT_ANTEPRIME, "_fronte.png")
    bp = os.path.join(OUT_ANTEPRIME, "_retro.png")
    sp = os.path.join(OUT_ANTEPRIME, "_timbro.png")
    pdf_to_png(front_pdf, fp)
    pdf_to_png(back_pdf, bp)
    pdf_to_png(stamp_pdf, sp)
    make_previews(fp, bp, sp)
    for tmp in (fp, bp, sp):
        os.remove(tmp)
    pdf_to_png(scheda_pdf, os.path.join(OUT_ANTEPRIME, "scheda-tecnica-anteprima.png"), dpi=150)

    print("fatto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
