#!/usr/bin/env python3
"""Extract a Springer two-column textbook page range (Ferraro's Fundamentals of Maxillofacial
Surgery style: Times body 10 pt, Myriad headings/caption labels, Times 8.5 captions/tables,
Helvetica figure labels, gray "Clinical Correlate" boxes, no mirrored offset).

Usage: extract3.py book.pdf FIRST LAST out_dir
Writes out_dir/layout.json and out_dir/source.md.
Text is split into: body items (<<iNNN>>), captions (<<pN_capK>> bold | rest), table/figure
cells (<<pN_cK>>), running heads, chapter title and contents box. Reference entries
(Giovanni 8 pt), page numbers, author line and copyright stay in the source glyphs.
"""
import json, os, re, sys
import pdfplumber

LETTERS = lambda t: len(re.findall(r'[^\W\d_]', re.sub(r'<[^>]+>|\*\*', '', t)))
FN = lambda w: w['fontname'].split('+')[-1]
BOLD = lambda f: 'Bold' in f or 'Black' in f
ITAL = lambda f: 'Italic' in f

def is_white(c):
    return isinstance(c, (tuple, list)) and ((len(c) == 4 and max(c) < .01) or (len(c) == 1 and c[0] > .99 and False))

def ROLE(w, opener):
    f, s, top = FN(w), w['size'], w['top']
    if 'Myriad' in f and top < 50: return 'keep' if w['x0'] > 400 else 'runhead'
    if 'Myriad' in f and s > 30: return 'keep'                                   # big chapter number
    if 'Myriad-Bold' in f and abs(s - 16) < .5: return 'h1'
    if 'Myriad-Regular' in f and abs(s - 12) < .3: return 'keep'                 # author line
    if 'Wingdings' in f: return 'keep'
    if opener and 'Times' in f and s < 9 and ((top > 630 and w['x0'] < 297) or top > 725): return 'keep'           # affiliations, copyright
    if 'Myriad-Bold' in f and abs(s - 11.5) < .3: return 'h2'
    if 'Myriad-SemiBold' in f and abs(s - 9) < .3: return 'h4'
    if 'Myriad-Bold' in f and 10.2 < s < 11.3: return 'h3'
    if 'Myriad' in f and abs(s - 8.5) < .3: return 'cap'
    if 'Times' in f and abs(s - 10) < .3: return 'body'
    if ('STIX' in f or 'KozMin' in f or 'Symbol' in f) and abs(s - 10) < .3: return 'body'   # symbol glyphs inside body lines
    if 'STIX' in f and 'Bold' in f and 10.5 < s < 12: return 'h2'
    if 'Times' in f and s < 7.5: return 'sup'
    return 'cell'

def clean(t):
    t = t.replace('­', '').replace('\x00', '').replace('(cid:129)', '•')
    t = re.sub(r'\*\* \*\*', ' ', t)
    t = re.sub(r'</i> <i>', ' ', t); t = re.sub(r'</i><i>', '', t)
    t = re.sub(r'</sup><sup>', '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'([(\[]) (\*\*|<i>)', r'\1\2', t); t = re.sub(r'(\*\*|</i>) ([)\];,.])', r'\1\2', t)
    return t

def join_lines(prev, nxt):
    m = re.search(r'(\w)-(</i>|\*\*)?$', prev)
    if m and re.match(r'(<i>|\*\*)?[a-z]', nxt):
        tag = m.group(2) or ''
        nx = nxt
        if tag and nx.startswith(tag.replace('/', '')): return prev[:m.start() + 1] + nx[len(tag.replace('/', '')):]
        return prev[:m.start() + 1] + tag + nx if not tag else prev[:m.start() + 1] + nx
    return prev + ' ' + nxt

def lines_of(ws, tol=2.5):
    lines = []
    for w in sorted(ws, key=lambda w: (w['top'], w['x0'])):
        for l in lines:
            if abs(l['bottom'] - w['bottom']) < tol:
                l['words'].append(w); l['bottom'] = max(l['bottom'], w['bottom']); break
        else:
            lines.append({'bottom': w['bottom'], 'words': [w]})
    for l in lines:
        l['words'].sort(key=lambda w: w['x0'])
        l['x0'] = l['words'][0]['x0']; l['x1'] = max(w['x1'] for w in l['words'])
        l['top'] = min(w['top'] for w in l['words'])
    lines.sort(key=lambda l: l['top'])
    return lines

def word_text(w, blue_ok=True):
    t = w['text']
    if w.get('issup'): return ('<sub>' + t + '</sub>') if w.get('issub') else ('<sup>' + t + '</sup>')
    f = FN(w)
    c = w.get('non_stroking_color')
    if ITAL(f) and 'Times' in f: t = '<i>' + t + '</i>'
    elif 'Times-Bold' in f: t = '<b>' + t + '</b>'
    return t

def join_words(ws):
    out = ''
    for i, w in enumerate(ws):
        t = word_text(w)
        out += t if (i == 0 or w.get('issup') or w['x0'] - ws[i - 1]['x1'] < 0.5) else ' ' + t
    return out

def attach_sups(main, sups):
    for s in sups:
        best = None
        for w in main:
            if s['top'] - 7 < w['top'] < s['top'] + 4 and w['x1'] <= s['x0'] + 2 and s['x0'] - w['x1'] < 6:
                if best is None or w['x1'] > best['x1']: best = w
        if best is None: continue
        s['issup'] = True; s['role'] = best['role']
        s['issub'] = s['bottom'] > best['bottom'] - 0.5
        s['bottom'] = best['bottom']; s['top'] = best['top']
        main.append(s)

def first_pos(w):
    ch = w['chars'][0]
    return [round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)]

REFLINE = re.compile(r'\s*[A-Z][\w’\'\-]+(?: [A-Z][\w’\'\-]+)? [A-Z]{1,3}[,.]')
REFHEAD = ('References', 'Bibliography', 'Suggested Reading', 'Further Reading', 'Suggested Readings', 'Selected Readings')

def main(pdf_path, first, last, out):
    pdf = pdfplumber.open(pdf_path)
    pages, items = {}, []
    cur = prev = last_out = None
    in_refs = False
    for pn in range(first, last + 1):
        page = pdf.pages[pn - 1]
        W, H = float(page.width), float(page.height)
        words = page.filter(lambda o: not (o.get('object_type') == 'char' and abs(o['matrix'][1]) > 0.2 * abs(o['matrix'][0]))).extract_words(
            x_tolerance=1, extra_attrs=['fontname', 'size', 'non_stroking_color'], return_chars=True)   # rotated chart labels stay as printed
        for w in words:                 # fake-bold labels: every glyph drawn twice at the same place
            ch = w['chars']
            if len(ch) >= 2 and len(ch) % 2 == 0 and all(ch[k]['text'] == ch[k + 1]['text'] and abs(ch[k]['x0'] - ch[k + 1]['x0']) < .6 for k in range(0, len(ch), 2)):
                w['text'] = ''.join(c['text'] for c in ch[::2])
        opener = any('Myriad-Bold' in FN(w) and abs(w['size'] - 16) < .5 for w in words)
        off = 0.0
        mid = 297.6
        cx0 = [51.0, 303.2]; cx1 = [292.0, 544.3]
        if os.environ.get('SINGLECOL'):       # front matter set in one column
            mid = 9999; cx0 = [51.0, 9999]; cx1 = [544.3, 9999]
        for w in words:
            w['role'] = ROLE(w, opener)
            if os.environ.get('ALLCELLS') and w['role'] in ('body',): w['role'] = 'cell'
            c = w.get('non_stroking_color')
            w['color'] = list(c) if isinstance(c, (tuple, list)) else None
        if opener:          # affiliation block under the left column's body text stays as in the source
            lb = max([w['bottom'] for w in words if w['role'] == 'body' and w['x0'] < mid] or [H])
            for w in words:
                if w['role'] == 'cell' and 'Times' in FN(w) and w['x0'] < mid and w['top'] > lb: w['role'] = 'keep'
        # running head: lines without letters (page numbers) stay in the source glyphs
        for l in lines_of([w for w in words if w['role'] == 'runhead']):
            if not any(LETTERS(w['text']) for w in l['words']):
                for w in l['words']: w['role'] = 'keep'
        # reference lists stay as in the source (Times 8.5 after a References/Bibliography heading)
        hl = [l for l in lines_of([w for w in words if w['role'] == 'h2']) if clean(' '.join(w['text'] for w in l['words'])) in REFHEAD]
        captops = []                 # tops of left-column caption lines (a two-column caption continues on the right)
        for lab in [w for w in words if w['role'] == 'cap' and re.match(r'(Fig\.|Table)$', w['text']) and w['x0'] < mid]:
            t = lab['top']; tops = sorted({round(w['top'], 1) for w in words if 'Times' in FN(w) and w['size'] < 9 and w['x0'] < mid and w['top'] >= t - 2})
            for tt in tops:
                if tt - t > 12: break
                lt = ' '.join(x['text'] for x in sorted([x for x in words if abs(x['top'] - tt) < 1.5 and x['x0'] < mid], key=lambda x: x['x0']))
                if REFLINE.match(lt): break
                captops.append(tt); t = tt
            mine = [c for c in captops if c >= lab['top'] - 2]
            if mine:
                lastx = max([x['x1'] for x in words if abs(x['top'] - mine[-1]) < 1.5 and x['x0'] < mid] or [0])
                if lastx < 283: captops = [c for c in captops if c not in mine]     # caption ends in the left column
            rl = ' '.join(x['text'] for x in sorted([x for x in words if abs(x['top'] - lab['top']) < 2 and x['x0'] >= mid], key=lambda x: x['x0']))
            if REFLINE.match(rl): captops = [c for c in captops if abs(c - lab['top']) > 2 and c < lab['top']]
        for w in words:
            if w['role'] not in ('cell', 'sup') or 'Times' not in FN(w): continue
            col = int(w['x0'] >= mid)
            if col == 1 and any(abs(w['top'] - tt) < 1.5 for tt in captops): continue
            if in_refs or any((int(l['x0'] >= mid) == col and w['top'] > l['top']) or (l['x0'] < mid and col == 1) for l in hl):
                w['role'] = 'keep'
        if hl: in_refs = True
        info = {'w': W, 'h': H, 'off': off, 'cx0': cx0, 'cx1': cx1, 'frames': [], 'captions': [], 'cells': [],
                'runhead': [], 'tab': [], 'chap': [], 'h1': [], 'tochead': [], 'toc': [], 'items': [], 'drop': []}
        boxes = [(r['x0'], r['top'], r['x1'], r['bottom']) for r in page.rects
                 if r['x1'] - r['x0'] > 100 and r['bottom'] - r['top'] > 20 and isinstance(r.get('non_stroking_color'), (tuple, list))
                 and len(r['non_stroking_color']) == 3 and .7 < r['non_stroking_color'][0] < .95]
        info['boxes'] = boxes
        sups = [w for w in words if w['role'] == 'sup']
        attach_sups([w for w in words if w['role'] in ('body', 'cell')], sups)
        drawn = []
        words = [w for w in words if (w['role'] != 'sup' or w.get('issup'))]
        def geom(lw):
            return {'x0': lw[0]['x0'], 'x1': lw[-1]['x1'], 'top': min(x['top'] for x in lw), 'bottom': max(x['bottom'] for x in lw),
                    'size': lw[0]['size'], 'font': FN(lw[0]), 'color': lw[0]['color'],
                    'text': clean(join_words(lw)),
                    'parts': [{'t': x['text'], 'x0': x['x0'], 'x1': x['x1'], 'font': FN(x), 'size': x['size']} for x in lw]}
        for role in ('runhead', 'tab', 'chap', 'h1', 'tochead', 'toc'):
            rw = [w for w in words if w['role'] == role]
            drawn += rw
            for l in lines_of(rw):
                info[role].append(geom(l['words']))
        # obstacles for caption growth: images, figure labels, body text
        obst = [(im['x0'], im['top'], im['x1'], im['bottom']) for im in page.images]
        obst += [(g['x0'], g['top'], g['x1'], g['bottom']) for g in (page.rects + page.curves + page.lines)
                 if (g['x1'] - g['x0']) < W * 0.9 and (g['bottom'] - g['top']) < H * 0.9]
        obst += [(w['x0'], w['top'], w['x1'], w['bottom']) for w in words if w['role'] in ('body', 'h2', 'h3', 'h4') or 'Helvetica' in FN(w)]
        # ---- captions: a Myriad "Fig./Table" label starts a block; Times 8.5 lines below it continue it
        capw = [w for w in words if w['role'] == 'cap' or (w['role'] == 'cell' and 'Times' in FN(w))]
        frags = []
        for l in lines_of(capw, tol=1.5):
            grp = [l['words'][0]]
            for w in l['words'][1:]:
                starts = w['role'] == 'cap' and re.match(r'(Fig\.|Table|Box)$', w['text']) and grp[-1]['role'] != 'cap'
                if w['x0'] - grp[-1]['x1'] > 8 or starts: frags.append(grp); grp = [w]
                else: grp.append(w)
            frags.append(grp)
        blocks = []
        for fr in sorted(frags, key=lambda g: (g[0]['top'], g[0]['x0'])):
            x0, x1, top, bot = fr[0]['x0'], max(w['x1'] for w in fr), min(w['top'] for w in fr), max(w['bottom'] for w in fr)
            if fr[0]['role'] == 'cap' and re.match(r'(Fig\.|Table|Box)$', fr[0]['text']):
                blocks.append({'frags': [fr], 'x0': x0, 'x1': x1, 'top': top, 'bottom': bot}); continue
            best = None
            for b in blocks:
                if 0 <= top - b['bottom'] < 4.5 and x0 >= b['x0'] - 2 and x0 < b['x1']:
                    if best is None or b['bottom'] > best['bottom']: best = b
            if best is not None:
                best['frags'].append(fr); best['bottom'] = bot; best['x1'] = max(best['x1'], x1)
        # captions set in two columns: right-column lines level with a left-column caption continue it
        used = {id(w) for bb in blocks for fr in bb['frags'] for w in fr}
        for b in blocks:
            if b['x0'] >= mid: continue
            if max(w['x1'] for fr in b['frags'] for w in fr) < mid - 20: continue
            rf = [fr for fr in frags if id(fr[0]) not in used and fr[0]['x0'] >= mid - 2
                  and b['top'] - 1 <= fr[0]['top'] and not (fr[0]['role'] == 'cap' and re.match(r'(Fig\.|Table|Box)$', fr[0]['text']))]
            rf.sort(key=lambda g: g[0]['top'])
            last = None
            for fr in rf:
                t0 = fr[0]['top']
                if t0 > b['bottom'] + 4.5 and (last is None or t0 - last > 4.5): break
                if last is not None and t0 - last > 4.5: break
                b['frags'].append(fr); used.update(id(w) for w in fr)
                last = max(w['bottom'] for w in fr); b['x1'] = max(b['x1'], max(w['x1'] for w in fr))
                b['bottom'] = max(b['bottom'], last)
        capset = set()
        for i, b in enumerate(blocks):
            ws = [w for fr in b['frags'] for w in fr]
            capset.update(id(w) for w in ws)
            n = 0
            while n < len(ws) and ws[n]['role'] == 'cap' and n < 2: n += 1
            bold = ' '.join(w['text'] for w in ws[:n])
            rest = ''
            for fr in b['frags']:
                lw = [w for w in fr if w not in ws[:n]]
                if not lw: continue
                seg = join_words(lw)
                rest = seg if not rest else join_lines(rest, seg)
            col = 0 if b['x0'] < mid else 1
            right = cx1[1] if (b['x1'] > mid + 5 or col == 1) else cx1[0]
            for ox0, ot, ox1, ob in obst:          # side captions: stop before the figure
                if ox0 > b['x1'] - 1 and ot < b['bottom'] + 2 and ob > b['top'] - 2: right = min(right, ox0 - 6)
            right = max(right, b['x1'])
            below = H - 50
            for ox0, ot, ox1, ob in obst:
                if ot > b['bottom'] - 1 and ox0 < right and ox1 > b['x0']: below = min(below, ot - 3)
            for c2 in blocks:
                if c2 is not b and c2['top'] > b['bottom'] - 1 and c2['x0'] < right and c2['x1'] > b['x0']: below = min(below, c2['top'] - 4)
            info['captions'].append({'id': f'p{pn}_cap{i+1}', 'x0': b['x0'], 'x1': b['x1'], 'right': right, 'top': b['top'],
                                     'bottom': b['bottom'], 'maxbottom': max(below, b['bottom']), 'size': ws[-1]['size'],
                                     'bold': clean(bold), 'rest': clean(rest)})
            drawn += ws
        # ---- cells (tables, figure labels): fragments merged vertically
        cw = [w for w in words if w['role'] in ('cell', 'cap') and id(w) not in capset]
        frs = []
        for l in lines_of(cw, tol=1.5):
            grp = [l['words'][0]]
            gaps = sorted(b['x0'] - a['x1'] for a, b in zip(l['words'], l['words'][1:]))
            med = gaps[len(gaps) // 2] if gaps else 0
            for w in l['words'][1:]:
                g = w['x0'] - grp[-1]['x1']
                if g > (5 if 'Times' in FN(w) else 8.5) or BOLD(FN(w)) != BOLD(FN(grp[-1])) or abs(w['size'] - grp[-1]['size']) > .3:
                    frs.append(grp); grp = [w]
                else: grp.append(w)
            frs.append(grp)
        cells = []
        for fr in sorted(frs, key=lambda g: (min(w['top'] for w in g), g[0]['x0'])):
            x0, x1 = fr[0]['x0'], max(w['x1'] for w in fr)
            top, bot = min(w['top'] for w in fr), max(w['bottom'] for w in fr)
            best = None
            for c in cells:
                if ('Times' not in FN(fr[0]) and 0 <= top - c['bottom'] < 4.0 and abs(x0 - c['x0']) < 2.5 and c['bold'] == BOLD(FN(fr[0]))
                        and abs(c['size'] - fr[0]['size']) < .3 and not fr[0]['text'].startswith('•')):
                    best = c
            if best: best['lines'].append(fr); best['bottom'] = bot; best['x1'] = max(best['x1'], x1)
            else: cells.append({'lines': [fr], 'x0': x0, 'x1': x1, 'top': top, 'bottom': bot, 'bold': BOLD(FN(fr[0])),
                                'size': fr[0]['size'], 'font': FN(fr[0]), 'color': fr[0]['color']})
        k = 0
        for c in cells:
            txt = ''
            for fr in c['lines']:
                seg = join_words(fr)
                txt = seg if not txt else (txt + '\n' + seg if re.match(r'(•|–|_{2,}|\d+\.\s)', seg) else join_lines(txt, seg))
            txt = clean(txt) if '\n' not in txt else '\n'.join(clean(x) for x in txt.split('\n'))
            ws = [w for fr in c['lines'] for w in fr]
            if LETTERS(txt) < 2:            # numbers, panel letters: keep source glyphs (redrawn only if their text op is removed)
                info.setdefault('fixed', []).append({'x0': c['x0'], 'x1': c['x1'], 'top': c['top'], 'bottom': c['bottom'], 'size': c['size'],
                                      'font': c['font'], 'bold': c['bold'], 'color': c['color'], 'src': txt,
                                      'lines': [{'pos': first_pos(fr[0]), 'text': clean(' '.join(w['text'] for w in fr))} for fr in c['lines']]})
                continue
            k += 1
            info['cells'].append({'id': f'p{pn}_c{k}', 'x0': c['x0'], 'x1': c['x1'], 'top': c['top'], 'bottom': c['bottom'],
                                  'size': c['size'], 'font': c['font'], 'bold': c['bold'], 'color': c['color'],
                                  'nlines': len(c['lines']), 'src': txt})
            drawn += ws
        # ---- body + headings per column
        bw = [w for w in words if w['role'] in ('body', 'h2', 'h3', 'h4', 'h5')]
        drawn += bw
        bands = [l['top'] - 11 for l in page.lines if (l.get('linewidth') or 0) > 15 and l['x1'] - l['x0'] > 400]
        split = min(bands) if bands else 1e9
        cols = [[w for w in bw if w['x0'] < mid and w['top'] < split], [w for w in bw if w['x0'] >= mid and w['top'] < split],
                [w for w in bw if w['x0'] < mid and w['top'] >= split], [w for w in bw if w['x0'] >= mid and w['top'] >= split]]
        for ci, cwords in enumerate(cols):
            if not cwords: continue
            ci = ci % 2
            L = lines_of(cwords)
            for l in L:
                main_w = [w for w in l['words'] if not w.get('issup')]
                l['role'] = main_w[0]['role'] if main_w else 'body'
                yc = (l['top'] + l['bottom']) / 2; xc = (l['x0'] + l['x1']) / 2
                l['box'] = next((k for k, bx in enumerate(boxes) if bx[0] < xc < bx[2] and bx[1] < yc < bx[3]), None)
                if l['box'] is None: l['c0'], l['c1'] = cx0[ci], cx1[ci]
                else: l['c0'], l['c1'] = boxes[l['box']][0] + 11.9, boxes[l['box']][2] - 11.9
            for k in set(l['box'] for l in L if l['box'] is not None):      # box text inset may differ from 11.9 pt
                bl = [l for l in L if l['box'] == k]
                m0 = min(l['x0'] for l in bl)
                if abs(m0 - bl[0]['c0']) > 1.5:
                    for l in bl: l['c0'] = m0; l['c1'] = max(l['c1'], max(x['x1'] for x in bl))
            run = [L[0]]
            def close(run):
                info['frames'].append({'col': ci, 'x0': run[0]['c0'], 'x1': run[0]['c1'], 'top': run[0]['top'], 'bottom': run[-1]['bottom'],
                                       'items': [], 'box': run[0]['box']})
                for l in run: l['frame'] = len(info['frames']) - 1; l['fid'] = (pn, l['frame'])
            for l in L[1:]:
                head = l['role'] != 'body' and not (run[-1]['role'] == l['role'] and l['top'] - run[-1]['bottom'] < 8)
                if l['top'] - run[-1]['bottom'] > 30 or head or l['box'] != run[-1]['box']:
                    close(run); run = [l]
                else:
                    run.append(l)
            close(run)
            for l in L:
                ws = l['words']
                text = clean(join_words(ws))
                new_frame = prev is not None and l['fid'] != prev['fid']
                gap = 0.0 if (prev is None or new_frame) else max(0.0, l['top'] - prev['bottom'] - 2.5)
                c0, c1 = l['c0'], l['c1']
                indent = l['x0'] - c0
                bullet = ws[0]['text'].startswith('•') or ws[0]['text'].startswith('(cid:129)')
                role = l['role']
                prevtxt = re.sub(r'<sup>[^<]*</sup>|<[^>]+>|\*\*', '', join_words(prev['words'])).rstrip() if prev else ''
                prevfull = prev is not None and prev['x1'] >= c1 - 14
                start = None
                if role.startswith('h'):
                    if cur and cur['kind'] == role and prev is not None and prev['role'] == role and l['top'] - prev['bottom'] < 8:
                        start = None
                    else:
                        start = {'kind': role, 'indent': False}
                elif bullet:
                    text = text.lstrip('•').strip()
                    start = {'kind': 'li', 'indent': False}
                elif indent < 8 and re.match(r'(\d+|[a-z])\s?\.\s', text):
                    m = re.match(r'(\d+|[a-z])\s?\.\s+', text)
                    start = {'kind': 'li', 'indent': False, 'num': m.group(1) + '.'}
                    text = text[m.end():]
                elif cur and cur['kind'] == 'li' and cur.get('bx') is not None and abs(l['x0'] - cur['bx']) < 1 and indent > 3:
                    start = {'kind': 'p', 'indent': 6 < indent <= 13.5}     # text at the bullet's own x: a new paragraph
                elif (cur and cur['kind'] == 'li' and prev is not None and not new_frame and prev['x1'] < c1 - 15
                      and re.match(r'(<[ib]>)?[A-Z]', text) and l['top'] - prev['bottom'] < 6):
                    start = {'kind': 'p', 'indent': 6 < indent <= 13.5}     # paragraph after a list
                elif cur and cur['kind'] == 'li' and 3 < indent < 18 and not new_frame:
                    start = None
                elif cur and cur['kind'] == 'li' and new_frame and indent > 3:
                    start = None
                elif prev is not None and l['box'] != prev['box'] and not re.match(r'(<i>)?[a-z]', text):
                    start = {'kind': 'p', 'indent': 6 < indent <= 13.5}
                elif prev is not None and l['box'] is not None and l['box'] != prev['box'] and prevtxt.endswith(('.', ':', '?', '!')):
                    start = {'kind': 'p', 'indent': 6 < indent <= 13.5}
                elif prev is not None and l['box'] != prev['box']:
                    start = None
                    if l['box'] is None and prev['box'] is not None and last_out is not None:
                        cur = last_out          # text interrupted by a floating box continues after it
                elif 13.5 < indent < 18:
                    if cur and cur['kind'] == 'q' and (prevfull or new_frame) and gap < 4: start = None
                    else: start = {'kind': 'q', 'indent': False}
                elif (6 < indent <= 13.5 and prev is not None and not new_frame and cur is not None and cur['kind'] == 'p'
                      and cur.get('nl', 0) == 1 and prev['x0'] - c0 < 1 and prev['x1'] >= c1 - 3 and l['top'] - prev['bottom'] < 6):
                    start = None          # hanging-indent paragraph: first line flush, the rest indented
                elif (6 < indent <= 13.5 and prev is not None and not new_frame and abs(l['x0'] - prev['x0']) < 0.6
                      and prev['x1'] >= c1 - 3 and l['top'] - prev['bottom'] < 6 and cur is not None and cur['kind'] == 'p'):
                    start = None          # indented block (e.g. unboxed conclusion): every line shares the indent
                elif 6 < indent <= 13.5:
                    start = {'kind': 'p', 'indent': True}
                elif cur is None or cur['kind'] not in ('p', 'q', 'li'):
                    start = {'kind': 'p', 'indent': False}
                elif new_frame:
                    start = None if (cur['kind'] == 'p' and not prevtxt.endswith(('.', ':', '?', '!')) or cur['kind'] == 'p') else {'kind': 'p', 'indent': False}
                elif gap > 4 or not prevfull:
                    start = {'kind': 'p', 'indent': False}
                if start:
                    cur = {'id': f'i{len(items)+1:03d}', 'kind': start['kind'], 'indent': start['indent'], 'src': '', 'segs': []}
                    if start.get('num'): cur['num'] = start['num']
                    if start['kind'] == 'li' and not start.get('num'): cur['bx'] = l['x0']
                    cur['gap'] = round(gap, 1)
                    items.append(cur)
                cur['src'] = text if not cur['src'] else join_lines(cur['src'], text)
                if not cur['segs'] or (cur['segs'][-1]['page'], cur['segs'][-1]['frame']) != (pn, l['frame']):
                    cur['segs'].append({'page': pn, 'frame': l['frame'], 'letters': 0, 'gap': cur['gap'] if not cur['segs'] else 0.0})
                    info['frames'][l['frame']]['items'].append([cur['id'], len(cur['segs']) - 1])
                    if cur['id'] not in info['items']: info['items'].append(cur['id'])
                cur['segs'][-1]['letters'] += LETTERS(text)
                cur['nl'] = cur.get('nl', 0) + 1
                if l['box'] is None and cur['kind'] in ('p', 'q', 'li'): last_out = cur
                prev = l
        info['drop'] = sorted({(round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)) for w in drawn for ch in w['chars']})
        pages[pn] = info
    for it in items:
        it['src'] = clean(it['src'])
    empty = {it['id'] for it in items if not re.sub(r'<[^>]+>|\*\*|\s', '', it['src'])}
    items = [it for it in items if it['id'] not in empty]
    for info in pages.values():
        for fr in info['frames']: fr['items'] = [x for x in fr['items'] if x[0] not in empty]
        info['items'] = [x for x in info['items'] if x not in empty]
    with open(f'{out}/layout.json', 'w') as f:
        json.dump({'pages': pages, 'items': items}, f, ensure_ascii=False)
    with open(f'{out}/source.md', 'w') as f:
        for pn, info in pages.items():
            f.write(f'\n## PAGE {pn}\n')
            for r in info['runhead']: f.write(f'<<p{pn}_rh>> {r["text"]}\n')
            if info['h1']: f.write(f'<<p{pn}_h1>> {" ".join(r["text"] for r in info["h1"])}\n')
            for i, r in enumerate(info['toc']): f.write(f'<<p{pn}_toc{i+1}>> {r["text"]}\n')
            for c in info['captions']: f.write(f'<<{c["id"]}>> **{c["bold"]}** | {c["rest"]}\n')
            for c in info['cells']: f.write(f'<<{c["id"]}>> {c["src"]}\n')
        f.write('\n## BODY\n')
        for it in items:
            f.write(f'<<{it["id"]}>> [{it["kind"]}] {it["src"]}\n\n')
    print(len(items), 'items;', sum(len(p['frames']) for p in pages.values()), 'frames;',
          sum(len(p['cells']) for p in pages.values()), 'cells;', sum(len(p['captions']) for p in pages.values()), 'captions')

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
