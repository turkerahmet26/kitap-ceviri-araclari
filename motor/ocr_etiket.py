#!/usr/bin/env python3
"""ocr_etiket.py BOOK.pdf PAGE : find label text inside raster figures with tesseract.
Prints one line per label: [x0, top, x1, bottom, "text"] in points (page coordinates, top-down).
Use the boxes in tr.json as "_over": {"page": [[x0, top, x1, bottom, "translation", "left|right|center"], ...]}."""
import csv, io, subprocess, sys, tempfile
import pdfplumber
pdf, pn = sys.argv[1], int(sys.argv[2]); dpi = 300; k = 72 / dpi
with pdfplumber.open(pdf) as d:
    pg = d.pages[pn - 1]; imgs = [(i['x0'], i['top'], i['x1'], i['bottom']) for i in pg.images if i['x1'] - i['x0'] > 60]
with tempfile.TemporaryDirectory() as t:
    for x0, y0, x1, y1 in imgs:
        x0, y0 = max(0, x0), max(0, y0)
        subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(pn), '-l', str(pn), '-x', str(int(x0 / k)), '-y', str(int(y0 / k)), '-W', str(int((x1 - x0) / k)), '-H', str(int((y1 - y0) / k)), '-png', '-singlefile', pdf, f'{t}/p'], check=True)
        out = subprocess.run(['tesseract', f'{t}/p.png', '-', '--psm', '11', 'tsv'], capture_output=True, text=True).stdout
        lines = {}
        for r in csv.DictReader(io.StringIO(out), delimiter='\t', quoting=csv.QUOTE_NONE):
            if r['text'].strip() and float(r['conf']) > 35: lines.setdefault((r['block_num'], r['par_num'], r['line_num']), []).append(r)
        for ws in lines.values():
            a = [min(int(w['left']) for w in ws), min(int(w['top']) for w in ws), max(int(w['left']) + int(w['width']) for w in ws), max(int(w['top']) + int(w['height']) for w in ws)]
            txt = ' '.join(w['text'] for w in ws)
            if sum(ch.isalpha() for ch in txt) > 1: print([round(x0 + a[0] * k, 1), round(y0 + a[1] * k, 1), round(x0 + a[2] * k, 1), round(y0 + a[3] * k, 1)], txt)
