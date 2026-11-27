# Terminus Pixel — pixel-perfect vector [Terminus](http://terminus-font.sourceforge.net/) fonts for Chromium/Electron apps

Chromium-based apps (Electron IDEs, browsers, chat clients) **cannot render bitmap-only
fonts** (OTB/PCF) — with a bitmap Terminus you get invisible or fallback glyphs.
This project converts the bitmap strikes of Terminus Font into vector TTFs where
**every bitmap pixel is an exact rectangle** — no auto-tracing, glyphs match the
original bitmap pixel-for-pixel, including box-drawing characters (terminal tables
draw with seamless corners and uniform 1px lines).

## What's inside

| File | Description |
|---|---|
| `build-terminus-pixel.py` | The generator: reads EBDT/EBLC strikes from an OTB bitmap font and builds TTFs |
| `TerminusPixel{12,14,16}-{Medium,Bold}.ttf` | Ready-to-use fonts: 12/14/16 px, real Bold, 1317 glyphs, Cyrillic included |
| `fontconfig-terminus-pixel.conf` | fontconfig rule for crisp rendering (`antialias=false`, `hinting=false`, `hintstyle=hintnone`) |

## Install

```sh
cp TerminusPixel*.ttf ~/.local/share/fonts/ && fc-cache -f
# merge the rule from fontconfig-terminus-pixel.conf into ~/.config/fontconfig/fonts.conf
```

**Usage:** the font size must match the family number — "Terminus Pixel 12" at 12 px
(any multiple of it, e.g. 24, stays crisp). Need bigger? Switch to "Terminus Pixel 14" + 14 px.

Verified on Ubuntu 22.04 / GNOME / Wayland in the Orca IDE terminal (xterm.js on Skia/FreeType);
should work in any Chromium app with fontconfig.

## Building from an OTB

```sh
python3 build-terminus-pixel.py   # needs: fontTools (pip install fonttools), fonts-terminus OTB on Ubuntu
```

## Pitfalls found the hard way

1. **fontTools: the hmtx lsb must equal the actual contour xMin.** If you pass
   `lsb=0` while the contour starts at x=32 units, the glyf compiler *shifts the
   contours* to match the lsb. Symptom: every glyph with a non-zero left bearing
   (all box-drawing strokes) ends up shifted horizontally.
2. **FreeType/Skia autohinting inflates touching rectangles.** A pixel glyph built
   from several abutting rects (horizontal bar + vertical stem) renders its
   horizontal strokes 2 px tall at junctions — Chromium ignores fontconfig
   `hintstyle=hintnone` for this, so you cannot configure it away. Fix: build
   box-drawing glyphs (U+2500–257F) as a **single closed outline** around the
   pixel set (marching squares) — the autohinter then has nothing to "improve".
3. **Chromium's font size floor:** sizes below the app's minimum (Orca: 10) render
   text invisibly; bitmap strikes have no small sizes anyway.

## License

The fonts are derivatives of Terminus Font, licensed under the
**SIL Open Font License 1.1**, © Dimitar Toshkov Zhekov, with **Reserved Font Name
"Terminus Font"** — if you redistribute publicly, rename the families
(e.g. "Pixel Term 12"); private/local use is unaffected. The generator script is
public domain / do whatever you want.

## Origins

Built while configuring the Orca IDE (stablyai) terminal on Ubuntu 22.04 / GNOME /
Wayland to match the system gnome-terminal look: the bitmap Terminus of the system
terminal, reproduced pixel-for-pixel inside a Chromium app.
