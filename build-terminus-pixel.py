#!/usr/bin/env python3
"""Сборка пиксель-точных TTF из битмапных strikes Terminus OTB.
Каждый пиксель битмапа -> идеальный квадрат в глифе (без трассировки).
"""
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
import os

U = 16  # юнитов на пиксель

STRIKES = [12, 14, 16]
SOURCES = [
    ("/usr/share/fonts/opentype/terminus/terminus-normal.otb", "Medium", 500),
    ("/usr/share/fonts/opentype/terminus/terminus-bold.otb", "Bold", 700),
]
OUT_DIR = "/tmp/terminus-pixel"
os.makedirs(OUT_DIR, exist_ok=True)


def decode_bits(data, rows, cols):
    """EBDT format 5: непрерывный MSB-first битовый поток, rows x cols."""
    pixels = []
    pos = 0
    for r in range(rows):
        row = []
        for c in range(cols):
            byte_i = pos // 8
            bit_i = 7 - (pos % 8)
            bit = (data[byte_i] >> bit_i) & 1 if byte_i < len(data) else 0
            row.append(bit)
            pos += 1
        pixels.append(row)
    return pixels


def pixelset_polygons(pixels, ppem, cell_w, asc, pen):
    """Единый контур пиксельного множества (обход границы, пиксель слева).
    Возвращает True при успехе; False — если есть неоднозначные вершины
    (диагональные касания пикселей), тогда вызывающий код откатывается на прямоугольники."""
    rows, cols = ppem, cell_w
    def lit(r, c):
        return 0 <= r < rows and 0 <= c < cols and pixels[r][c]

    edges = {}
    for r in range(rows):
        for c in range(cols):
            if not pixels[r][c]:
                continue
            x0, x1 = c * U, (c + 1) * U
            y0, y1 = (asc - 1 - r) * U, (asc - 1 - r) * U + U
            if not lit(r + 1, c):  # снизу нет соседа: ребро по низу, восток
                edges.setdefault((x0, y0), []).append((x1, y0))
            if not lit(r, c + 1):  # справа нет: ребро по правой стороне, север
                edges.setdefault((x1, y0), []).append((x1, y1))
            if not lit(r - 1, c):  # сверху нет: ребро по верху, запад
                edges.setdefault((x1, y1), []).append((x0, y1))
            if not lit(r, c - 1):  # слева нет: ребро по левой стороне, юг
                edges.setdefault((x0, y1), []).append((x0, y0))
    for v, outs in edges.items():
        if len(outs) > 1:
            return False

    unvisited = dict(edges)
    while unvisited:
        start = next(iter(unvisited))
        pen.moveTo(start)
        v = start
        while True:
            outs = unvisited.get(v)
            if not outs:
                break
            nxt = outs[0]
            del unvisited[v]
            pen.lineTo(nxt)
            v = nxt
            if v == start:
                break
        pen.closePath()
    return True


def build_font(otb_path, strike_ppem, style, weight, family, out_path):
    f = TTFont(otb_path)
    strikes = f["EBLC"].strikes
    idx = next(i for i, s in enumerate(strikes) if s.bitmapSizeTable.ppemX == strike_ppem)
    bst = strikes[idx].bitmapSizeTable
    sd = f["EBDT"].strikeData[idx]
    ppem = bst.ppemX
    asc = bst.hori.ascender          # 10 при 12px
    desc = bst.hori.descender        # -2
    cell_w = bst.hori.widthMax       # 6
    rows, cols = bst.ppemY, ppem     # высота=ppem, ширина ячейки=widthMax

    cmap_src = f.getBestCmap()
    codepoints = sorted(cmap_src.keys())
    glyph_names = [".notdef"] + [f"g{cp:05X}" for cp in codepoints]
    cp_of = {f"g{cp:05X}": cp for cp in codepoints}

    fb = FontBuilder(unitsPerEm=ppem * U, isTTF=True)
    fb.setupGlyphOrder(glyph_names)
    fb.setupCharacterMap({cp: f"g{cp:05X}" for cp in codepoints})

    glyphs = {}
    adv = cell_w * U
    metrics = {}
    for gname in glyph_names:
        pen = TTGlyphPen(None)
        xmin = None
        if gname == ".notdef":
            xmin = U
            pen.moveTo((U, 0)); pen.lineTo(((cell_w-1)*U, 0)); pen.lineTo(((cell_w-1)*U, (ppem-1)*U)); pen.lineTo((U, (ppem-1)*U)); pen.closePath()
            glyphs[gname] = pen.glyph()
        else:
            cp = cp_of[gname]
            gname_src = cmap_src[cp]
            entry = sd.get(gname_src)
            data = getattr(entry, "data", None) if entry is not None else None
            if data is None:
                glyphs[gname] = pen.glyph()  # пустой (пробел и пр.)
            else:
                pixels = decode_bits(data, ppem, cell_w)
                used_poly = False
                if 0x2500 <= cp <= 0x257F:
                    # псевдографика: единый контур — иначе автохинтинг FreeType
                    # раздувает смыкающиеся прямоугольники до 2px ("утолщения")
                    pen2 = TTGlyphPen(None)
                    if pixelset_polygons(pixels, ppem, cell_w, asc, pen2):
                        glyphs[gname] = pen2.glyph()
                        used_poly = True
                if not used_poly:
                    # строки пикселей -> горизонтальные прогоны -> прямоугольники
                    for r in range(ppem):
                        c = 0
                        while c < cell_w:
                            if pixels[r][c]:
                                c0 = c
                                while c < cell_w and pixels[r][c]:
                                    c += 1
                                xmin = c0 * U if xmin is None else min(xmin, c0 * U)
                                y0 = (asc - 1 - r) * U
                                x0 = c0 * U
                                pen.moveTo((x0, y0))
                                pen.lineTo((x0 + (c - c0) * U, y0))
                                pen.lineTo((x0 + (c - c0) * U, y0 + U))
                                pen.lineTo((x0, y0 + U))
                                pen.closePath()
                            else:
                                c += 1
                    glyphs[gname] = pen.glyph()
                if xmin is None:
                    lit_cols = [c for r in range(ppem) for c in range(cell_w) if pixels[r][c]]
                    xmin = (min(lit_cols) * U) if lit_cols else 0
        # ВАЖНО: lsb должен равняться фактическому xMin контура,
        # иначе fontTools при компиляции СДВИГАЕТ контуры к lsb
        if xmin is None:
            xmin = 0  # пустые глифы (пробел)
        metrics[gname] = (adv, xmin)

    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=asc * U, descent=desc * U)
    fb.setupNameTable({"familyName": family,
                       "styleName": style,
                       "fullName": f"{family} {style}",
                       "psName": f"{family.replace(' ', '')}-{style}",
                       "version": "1.0"})
    fb.setupOS2(sTypoAscender=asc * U, sTypoDescender=desc * U,
                usWeightClass=weight, usWidthClass=5)
    fb.setupPost(isFixedPitch=True)
    # head.macStyle + OS/2 fsSelection для bold
    if style == "Bold":
        fb.font["head"].macStyle |= 1
        fb.font["OS/2"].fsSelection = (fb.font["OS/2"].fsSelection & ~0x40) | 0x20
    fb.save(out_path)
    return family, style, out_path


# Визуальная проверка: буква A 12px из нормального начертания
_f = TTFont(SOURCES[0][0])
_sd = _f["EBDT"].strikeData[0]
_a = _sd["A"].data
_px = decode_bits(_a, 12, 6)
print("Буква A (12px):")
for row in _px:
    print("".join("#" if b else "." for b in row))

for otb, style, weight in SOURCES:
    for ppem in STRIKES:
        family = f"Terminus Pixel {ppem}"
        out = os.path.join(OUT_DIR, f"TerminusPixel{ppem}-{style}.ttf")
        fam, sty, p = build_font(otb, ppem, style, weight, family, out)
        print("built:", fam, sty, "->", p)
print("done")
