#!/bin/bash
# Kurulum: yazı tipleri ve Python paketleri (oturum başına bir kez). Kullanım: bash motor/kur.sh
set -e
cd "$(dirname "$0")"
python3 -c "import pdfplumber, pypdf, reportlab, fontTools" 2>/dev/null || pip install -q --break-system-packages pdfplumber pypdf reportlab fonttools
need() { fc-list | grep -qi "$1"; }
if ! need RobotoCondensed-Light || ! need texgyrepagella || ! need Carlito; then
  apt-get install -y fonts-roboto-unhinted fonts-texgyre fonts-crosextra-carlito >/dev/null 2>&1 || { apt-get update >/dev/null 2>&1; apt-get install -y fonts-roboto-unhinted fonts-texgyre fonts-crosextra-carlito >/dev/null 2>&1; }
fi
python3 - pagella termes heros <<'PY'
"""TeX Gyre OTF -> TTF (reportlab cannot embed CFF fonts). Usage: otf2ttf.py pagella termes heros
pagella = Palatino, termes = Times, heros = Helvetica. Output: fonts/<name>-{regular,bold,italic,bolditalic}.ttf"""
import os, sys
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
SRC = '/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyre%s-%s.otf'
os.makedirs('fonts', exist_ok=True)
for fam in sys.argv[1:]:
    for v in ('regular', 'bold', 'italic', 'bolditalic'):
        out = f'fonts/{fam}-{v}.ttf'
        if os.path.exists(out): continue
        f = TTFont(SRC % (fam, v)); gs = f.getGlyphSet(); order = f.getGlyphOrder(); g = {}
        for n in order:
            p = TTGlyphPen(gs); gs[n].draw(Cu2QuPen(p, 0.6, reverse_direction=True)); g[n] = p.glyph()
        gl = newTable('glyf'); gl.glyphOrder = order; gl.glyphs = g; f['glyf'] = gl; f['loca'] = newTable('loca'); del f['CFF ']
        for t in ('VORG', 'GPOS', 'GSUB', 'GDEF', 'kern', 'DSIG'):
            if t in f: del f[t]
        m = f['maxp']; m.tableVersion = 0x00010000
        for a in ('maxTwilightPoints', 'maxStorage', 'maxFunctionDefs', 'maxInstructionDefs', 'maxStackElements', 'maxSizeOfInstructions', 'maxComponentElements', 'maxPoints', 'maxContours', 'maxCompositePoints', 'maxCompositeContours', 'maxComponentDepth'): setattr(m, a, 0)
        m.maxZones = 1
        f['post'].formatType = 2.0; f['post'].extraNames = []; f['post'].mapping = {}; f['post'].glyphOrder = order
        f.sfntVersion = '\x00\x01\x00\x00'; f.save(out)
PY
