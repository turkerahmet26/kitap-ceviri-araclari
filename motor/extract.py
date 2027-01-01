#!/usr/bin/env python3
"""Config-driven extraction of a two-column textbook page range.

Usage: extract.py profile.json book.pdf FIRST LAST out_dir
Writes out_dir/layout.json and out_dir/source.md. All book-specific settings (font -> role rules,
column positions, caption fonts ...) live in the profile; make a draft with profil.py.
Roles: body h1..h5 sup runhead tab syn bul keep (left untouched) ; anything else = cell (table/figure label).
Env BREAKS="start of line|another" forces a new paragraph at lines that start so.
"""
import json, os, re, sys
import logging
logging.disable(logging.ERROR)
import pdfplumber
BREAKS = [b for b in os.environ.get('BREAKS', '').split('|') if b]   # line starts that must open a new paragraph

LETTERS = lambda t: len(re.findall(r'[^\W\d_]', re.sub(r'</?[a-z][^>]*>|\*\*', '', t)))
FN = lambda w: w['fontname'].split('+')[-1]
BOLD = lambda f: 'Bold' in f or 'Black' in f
ITAL = lambda f: 'Italic' in f
P = {}
has = lambda f, key: any(x in f for x in P.get(key, []))

def ISLINK(c):
    for key, n in (('link_color_rgb', 3), ('link_color_cmyk', 4)):
        r = P.get(key)
        if r and isinstance(c, (tuple, list)) and len(c) == n and all(lo <= v <= hi for v, (lo, hi) in zip(c, r)): return True
    return False

def match(rule, w):
    f, s, top, t = FN(w), w['size'], w['top'], w['text']
    if 'font' in rule and not any(x in f for x in rule['font']): return False
    if 'not_font' in rule and any(x in f for x in rule['not_font']): return False
    if 'size' in rule and not rule['size'][0] < s < rule['size'][1]: return False
    if 'top_max' in rule and not top < rule['top_max']: return False
    if 'top_min' in rule and not top > rule['top_min']: return False
    if 'text' in rule and t not in rule['text']: return False
    if 'not_text' in rule and t in rule['not_text']: return False
    if 'text_re' in rule and not re.search(rule['text_re'], t): return False
    if 'max_len' in rule and len(t) > rule['max_len']: return False
    return True

opt_merge_boxes = os.environ.get('NOBOX') is None

def ROLE(w, opener):
    for rule in P['roles']:
        if match(rule, w): return rule['role']
    return 'cell'

def clean(t):
    t = t.replace('­', '')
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
    if w.get('issup'): return '<sup>' + t + '</sup>'
    f = FN(w)
    c = w.get('non_stroking_color')
    if blue_ok and ISLINK(c): t = '**' + t + '**'
    elif ITAL(f) and has(f, 'body_fonts'): t = '<i>' + t + '</i>'
    elif has(f, 'body_fonts') and BOLD(f): t = '<b>' + t + '</b>'
    return t

def join_words(ws):
    out = ''
    for i, w in enumerate(ws):
        t = word_text(w)
        out += t if (i == 0 or w.get('issup') or (w.get('frac') and ws[i - 1]['x1'] > w['x0'] - 1.5)) else ' ' + t
    return out

def attach_sups(main, sups):
    for s in sups:
        best = None
        for w in main:
            if s['top'] - 4 < w['top'] < s['top'] + 4 and w['x1'] <= s['x0'] + 2 and s['x0'] - w['x1'] < 6:
                if best is None or w['x1'] > best['x1']: best = w
        if best is None: continue
        s['issup'] = True; s['role'] = best['role']; s['hsize'] = best['size']
        s['bottom'] = best['bottom']; s['top'] = best['top']
        main.append(s)

def first_pos(w):
    ch = w['chars'][0]
    return [round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)]

def main(pdf_path, first, last, out):
    pdf = pdfplumber.open(pdf_path)
    pages, items = {}, []
    cur = prev = None; stash = (None, None); in_e = False
    for pn in range(first, last + 1):
        page = pdf.pages[pn - 1]
        W, H = float(page.width), float(page.height)
        rotch = [c for c in page.chars if not c.get('upright', True) and abs(c['matrix'][1]) > abs(c['matrix'][0])]
        rotpos = {(round(c['matrix'][4], 1), round(c['matrix'][5], 1)) for c in rotch}
        rots = []                       # labels turned by 90 degrees: one entry per vertical text line
        for c in sorted(rotch, key=lambda c: (round(c['matrix'][4]), c['matrix'][5] * (1 if c['matrix'][1] > 0 else -1))):
            r = next((r for r in rots if abs(r['x'] - c['matrix'][4]) < 1.2 and r['up'] == (c['matrix'][1] > 0) and abs(c['matrix'][5] - r['last']) < 14), None)
            if r is None: rots.append({'x': c['matrix'][4], 'y0': c['matrix'][5], 'last': c['matrix'][5], 'up': c['matrix'][1] > 0, 'size': round(c['x1'] - c['x0'], 2), 'font': c['fontname'].split('+')[-1], 'text': c['text']})
            else: r['text'] += c['text']; r['last'] = c['matrix'][5]
        if rotch: page = page.filter(lambda o: o.get('object_type') != 'char' or o.get('upright', True) or abs(o['matrix'][1]) <= abs(o['matrix'][0]))
        words = page.extract_words(x_tolerance=1, extra_attrs=['fontname', 'size', 'non_stroking_color'], return_chars=True)
        for ch in page.chars:            # bullet glyphs that the font maps to a blank
            if P.get('bullet_fonts') and any(x in ch['fontname'] for x in P['bullet_fonts']) and ch['text'] in '\xa0 ':
                words.append({'text': '■', 'x0': ch['x0'], 'x1': ch['x1'], 'top': ch['top'], 'bottom': ch['bottom'], 'fontname': ch['fontname'], 'size': ch['size'], 'non_stroking_color': ch['non_stroking_color'], 'chars': [ch]})
        opener = any(match(P['opener'], w) for w in words) if P.get('opener') else False
        pnum = [w for w in words if P.get('page_number') and match(P['page_number'], w)]
        C = P['columns']
        oo = C.get('odd_offset', 0.0)
        epage = bool(pnum) and '.e' in pnum[-1]['text'] and sum(ROLE(w, opener) == 'body' for w in words) > 40
        if epage != in_e:               # an inserted web-only page (131.e1) carries its own text: keep the running text of the printed pages apart
            stash, (cur, prev) = (cur, prev), stash; in_e = epage
        if opener or not pnum or epage:          # no page number: take the side from the body text itself
            bx = [w['x0'] for w in words if ROLE(w, opener) == 'body']
            if bx: lo = min(bx); off = oo if lo > (C['x0'][1] if lo > C['split'] - 10 else C['x0'][0]) + oo / 2 else 0.0
            else: off = oo
        else: off = oo if pnum[-1]['x0'] > W / 2 else 0.0
        mid = C['split'] + off
        cx0 = [v + off for v in C['x0']]; cx1 = [v + off for v in C['x1']]
        for w in words:
            w['role'] = ROLE(w, opener)
            c = w.get('non_stroking_color')
            w['color'] = list(c) if isinstance(c, (tuple, list)) else None
        for w in words:          # STIX symbols sit on a different box: take the line box of the nearest text word
            if has(FN(w), 'symbol_fonts') and w['size'] < P['caption']['size'][1] + .4:
                n = [x for x in words if not has(FN(x), 'symbol_fonts') and abs(x['size'] - w['size']) < .6 and abs(x['top'] - w['top']) < 5 and min(abs(x['x0'] - w['x1']), abs(w['x0'] - x['x1'])) < 12]
                if n: m = min(n, key=lambda x: abs(x['top'] - w['top'])); w['top'], w['bottom'] = m['top'], m['bottom']
        info = {'w': W, 'h': H, 'off': off, 'cx0': cx0, 'cx1': cx1, 'frames': [], 'captions': [], 'cells': [],
                'runhead': [], 'tab': [], 'chap': [], 'h1': [], 'tochead': [], 'toc': [], 'syn': [], 'bul': [], 'items': [], 'drop': []}
        sups = [w for w in words if w['role'] == 'sup']
        attach_sups([w for w in words if w['role'] in ('body', 'cell')], sups)
        FR = {('1', '2'): '½', ('1', '4'): '¼', ('3', '4'): '¾'}
        for s2 in sups:             # vulgar fractions: superscript numerator + lowered denominator
            if s2.get('issup'): continue
            for s1 in sups:
                if s1.get('issup') and 0 <= s2['x0'] - s1['x1'] < 3 and 0 < s2['bottom'] - s1['bottom'] < 9:
                    s1['text'] = FR.get((s1['text'], s2['text']), s1['text'] + '/' + s2['text'])
                    s1['issup'] = False; s1['frac'] = True
                    s2['consumed'] = True; s2['role'] = 'gone'
                    break
        drawn = [w for w in words if w.get('consumed')]
        words = [w for w in words if (w['role'] != 'sup' or w.get('issup') or w.get('frac')) and not w.get('consumed')]
        def geom(lw):
            return {'by': H - first_pos(lw[0])[1], 'x0': lw[0]['x0'], 'x1': lw[-1]['x1'], 'top': min(x['top'] for x in lw), 'bottom': max(x['bottom'] for x in lw),
                    'size': lw[0]['size'], 'font': FN(lw[0]), 'color': lw[0]['color'],
                    'text': clean(' '.join(x['text'] for x in lw)),
                    'parts': [{'color': x['color'], 't': x['text'], 'x0': x['x0'], 'x1': x['x1'], 'font': FN(x), 'size': x['size']} for x in lw]}
        bodyw = [w for w in words if w['role'] == 'body']
        marks = [m for m in words if m['role'] in ('bul', 'num') and any(abs(b['bottom'] - m['bottom']) < 5 and 0 < b['x0'] - m['x0'] < 24 for b in bodyw)]
        for m in marks: m['role'] = 'mark'
        for m in words:
            if m['role'] == 'num': m['role'] = 'cell'
        drawn += marks
        buls = [w for w in words if w['role'] == 'bul']
        drawn += buls
        for w in buls: info['bul'].append({'pos': first_pos(w), 'size': w['size'], 'color': w['color'], 'text': w['text']})
        isb = lambda w: any(abs(x['bottom'] - w['bottom']) < 2.5 and 0 < w['x0'] - x['x0'] < 18 for x in buls)
        for w in words:         # header glyphs that share a text run with redrawn words
            if w['top'] < P.get('header_bottom', 40) and w['role'] == 'keep':
                info.setdefault('fixed', []).append({'x0': w['x0'], 'x1': w['x1'], 'top': w['top'], 'bottom': w['bottom'], 'size': w['size'], 'font': FN(w),
                    'bold': BOLD(FN(w)), 'color': w['color'], 'src': w['text'], 'lines': [{'pos': first_pos(w), 'text': w['text']}]})
        for role in ('runhead', 'tab', 'chap', 'h1', 'tochead', 'toc', 'syn'):
            rw = [w for w in words if w['role'] == role]
            drawn += rw
            for l in lines_of(rw):
                info[role].append(geom(l['words']))
        # ---- captions: fragments per line, a bold "Figure/Table/Box" starts a block
        capw = [w for w in words if w['role'] == 'cell' and any(x in FN(w) for x in P['caption']['font']) and (P['caption']['size'][0] < w['size'] < P['caption']['size'][1] or w.get('issup') and w.get('hsize', 0) < P['caption']['size'][1])]
        frags = []
        for l in lines_of(capw, tol=1.5):
            grp = [l['words'][0]]
            for w in l['words'][1:]:
                starts = False
                if w['x0'] - grp[-1]['x1'] > 8 or starts: frags.append(grp); grp = [w]
                else: grp.append(w)
            frags.append(grp)
        blocks = []
        for fr in sorted(frags, key=lambda g: (g[0]['top'], g[0]['x0'])):
            x0, x1, top, bot = fr[0]['x0'], max(w['x1'] for w in fr), min(w['top'] for w in fr), max(w['bottom'] for w in fr)
            if BOLD(FN(fr[0])) and re.match(P['caption']['start_re'], fr[0]['text']) and len(fr) > 1 and re.match(r'\d', fr[1]['text']):
                blocks.append({'frags': [fr], 'x0': x0, 'x1': x1, 'top': top, 'bottom': bot}); continue
            best = None
            for b in blocks:
                if 0 <= top - b['bottom'] < 5.5 and x0 >= b['x0'] - 2 and x0 < b['x1'] and True:
                    if best is None or b['bottom'] > best['bottom']: best = b
            if best is not None:
                best['frags'].append(fr); best['bottom'] = bot; best['x1'] = max(best['x1'], x1)
        capset = set()
        for i, b in enumerate(blocks):
            ws = [w for fr in b['frags'] for w in fr]
            capset.update(id(w) for w in ws)
            n = 0
            while n < len(ws) and BOLD(FN(ws[n])) and n < 2: n += 1
            bold = ' '.join(w['text'] for w in ws[:n])
            rest, prevfr = '', None
            for fr in b['frags']:
                lw = [w for w in fr if w not in ws[:n]]
                if not lw: continue
                seg = ''
                for j, w in enumerate(lw):
                    t = w['text']
                    if w.get('issup'): seg += '<sup>' + t + '</sup>'; continue
                    if ITAL(FN(w)): t = '<i>' + t + '</i>'
                    elif BOLD(FN(w)): t = '**' + t + '**'
                    seg += ('' if j == 0 else ' ') + t
                if not rest: rest = seg
                elif lw[0]['text'] in ('•', '–'): rest += '\n' + seg
                else: rest = join_lines(rest, seg)
                prevfr = lw
            full = b['x0'] < mid - 40 and b['x1'] > mid + 20
            right = cx1[1] if (full or b['x0'] >= mid - 5) else cx1[0]
            if b['x0'] >= mid - 5: right = cx1[1]
            info['captions'].append({'id': f'p{pn}_cap{i+1}', 'x0': b['x0'], 'x1': b['x1'], 'right': max(right, b['x1']), 'top': b['top'],
                                     'bottom': b['bottom'], 'size': max(w['size'] for w in ws), 'bold': clean(bold),
                                     'rest': '\n'.join(clean(x) for x in rest.split('\n'))})
            drawn += ws
        # ---- cells (tables, figure labels): fragments merged vertically
        cw = [w for w in words if w['role'] == 'cell' and id(w) not in capset]
        frs = []
        for l in lines_of(cw, tol=1.5):
            grp = [l['words'][0]]
            gaps = sorted(b['x0'] - a['x1'] for a, b in zip(l['words'], l['words'][1:]))
            med = gaps[len(gaps) // 2] if gaps else 0
            for w in l['words'][1:]:
                g = w['x0'] - grp[-1]['x1']
                if g > 8.5 or abs(w['size'] - grp[-1]['size']) > .3:
                    frs.append(grp); grp = [w]
                else: grp.append(w)
            frs.append(grp)
        cells = []
        for fr in sorted(frs, key=lambda g: (min(w['top'] for w in g), g[0]['x0'])):
            x0, x1 = fr[0]['x0'], max(w['x1'] for w in fr)
            top, bot = min(w['top'] for w in fr), max(w['bottom'] for w in fr)
            best = None
            for c in cells:
                same = (abs(x0 - c['x0']) < 2.5 or abs(x1 - c['lx1']) < 1.5 or abs((x0 + x1) / 2 - (c['lx0'] + c['lx1']) / 2) < 1.5)
                if (-2.0 <= top - c['bottom'] < 4.0 and not isb(fr[0]) and same and not (has(FN(fr[0]), 'label_fonts') and fr[0]['text'][0].isupper()) and not (c['bold'] != BOLD(FN(fr[0])) and len({BOLD(FN(w)) for f2 in c['lines'] for w in f2} | {BOLD(FN(w)) for w in fr}) == 2 and all(len({BOLD(FN(w)) for w in f2}) == 1 for f2 in c['lines'] + [fr]))
                        and abs(c['size'] - fr[0]['size']) < .3 and not fr[0]['text'].startswith('•')):
                    best = c
            if best: best['lines'].append(fr); best['bottom'] = bot; best['x1'] = max(best['x1'], x1); best['x0'] = min(best['x0'], x0); best['lx0'] = x0; best['lx1'] = x1
            else: cells.append({'lx0': x0, 'lx1': x1, 'lines': [fr], 'x0': x0, 'x1': x1, 'top': top, 'bottom': bot, 'bold': BOLD(FN(fr[0])),
                                'size': fr[0]['size'], 'font': FN(fr[0]), 'color': fr[0]['color']})
        k = 0
        for c in cells:
            txt = ''
            for fr in c['lines']:
                seg = join_words(fr)
                txt = seg if not txt else (txt + '\n' + seg if re.match(r'(•|–|_{2,}|\d+\.\s)', seg) else join_lines(txt, seg))
            txt = clean(txt) if '\n' not in txt else '\n'.join(clean(x) for x in txt.split('\n'))
            ws = [w for fr in c['lines'] for w in fr]
            if len({BOLD(FN(w)) for w in ws}) == 2 and '\n' not in txt:
                lead = []
                for w in ws:
                    if not BOLD(FN(w)): break
                    lead.append(w['text'])
                h = clean(' '.join(lead))
                if h and txt.startswith(h): txt = '<b>' + h + '</b>' + txt[len(h):]
                c['bold'] = False; c['font'] = FN(ws[-1])
            if LETTERS(txt) < 2:            # numbers, panel letters: keep source glyphs (redrawn only if their text op is removed)
                info.setdefault('fixed', []).append({'x0': c['x0'], 'x1': c['x1'], 'top': c['top'], 'bottom': c['bottom'], 'size': c['size'],
                                      'font': c['font'], 'bold': c['bold'], 'color': c['color'], 'src': txt,
                                      'lines': [{'pos': first_pos(fr[0]), 'text': clean(' '.join(w['text'] for w in fr))} for fr in c['lines']]})
                continue
            k += 1
            sp = lambda v: max(v) - min(v)
            L0 = [fr[0]['x0'] for fr in c['lines']]; L1 = [max(w['x1'] for w in fr) for fr in c['lines']]
            al = 'left'
            if len(L0) > 1 and sp(L0) > 2.5: al = 'right' if sp(L1) < 1.5 else 'center'
            info['cells'].append({'id': f'p{pn}_c{k}', 'x0': c['x0'], 'x1': c['x1'], 'top': c['top'], 'bottom': c['bottom'],
                                  'size': c['size'], 'font': FN(max(ws, key=lambda w: len(w['text']))), 'bold': c['bold'], 'color': c['color'],
                                  'nlines': len(c['lines']), 'pos': sorted({(round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)) for w in ws for ch in w['chars']}), 'align': al, 'src': txt})
            drawn += ws
        # ---- body + headings per column
        bw = [w for w in words if w['role'] in ('body', 'h2', 'h3', 'h4', 'h5')]
        drawn += bw
        bands = []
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
            c0, c1 = cx0[ci], cx1[ci]
            run = [L[0]]
            def close(run):
                dl = sorted(round(b['bottom'] - a['bottom'], 2) for a, b in zip(run, run[1:]))
                info['frames'].append({'nl': len(run), 'kind': run[0]['role'], 'size': [w for w in run[0]['words'] if not w.get('issup')][0]['size'], 'pitch': dl[len(dl) // 2] if dl else 0, 'col': ci, 'x0': c0, 'x1': c1, 'top': run[0]['top'], 'bottom': run[-1]['bottom'], 'items': []})
                for l in run: l['frame'] = len(info['frames']) - 1; l['fid'] = (pn, l['frame'])
            for l in L[1:]:
                head = l['role'] != 'body' and not (run[-1]['role'] == l['role'] and l['top'] - run[-1]['bottom'] < 8)
                if l['top'] - run[-1]['bottom'] > P.get('frame_gap', 22) or head or (l['role'] == 'body' and run[-1]['role'] != 'body'):
                    close(run); run = [l]
                else:
                    run.append(l)
            close(run)
            for l in L:
                ws = l['words']; l['c1'] = c1
                text = clean(join_words(ws))
                new_frame = prev is not None and l['fid'] != prev['fid']
                gap = 0.0 if (prev is None or new_frame) else max(0.0, l['top'] - prev['bottom'] - 2.5)
                indent = l['x0'] - c0
                mk = next((m for m in marks if abs(m['bottom'] - l['bottom']) < 5 and 0 < ws[0]['x0'] - m['x0'] < 24), None)
                bullet = mk is not None or ws[0]['text'].startswith('•')
                role = l['role']
                prevtxt = re.sub(r'<sup>[^<]*</sup>|</?[a-z][^>]*>|\*\*', '', join_words(prev['words'])).rstrip() if prev else ''
                prevfull = prev is not None and prev['x1'] >= prev['c1'] - 8
                start = None
                if role.startswith('h'):
                    if cur and cur['kind'] == role and prev is not None and prev['role'] == role and l['top'] - prev['bottom'] < 8:
                        start = None
                    else:
                        start = {'kind': role, 'indent': False}
                elif bullet:
                    text = text.lstrip('•').strip()
                    start = {'kind': 'li', 'indent': False}
                elif re.match(r'[0-9] – \D', text) and abs(indent) < 3 and not (cur and cur['kind'] == 'p' and prevfull):      # score list: "0 – normal ..."
                    score = text[:3]; text = text[3:].strip(); start = {'kind': 'li', 'indent': False, 'score': score}
                elif cur and cur['kind'] == 'li' and abs(indent - cur.get('hang', 11)) < 3.5:
                    start = None
                elif cur and cur['kind'] == 'li' and new_frame and (indent > 3 or not prevtxt.endswith(('.', ':', ';', '?', '!'))):
                    start = None
                elif P['quote_indent'][0] < indent < P['quote_indent'][1]:
                    if cur and cur['kind'] == 'q' and (prevfull or new_frame) and gap < 4: start = None
                    else: start = {'kind': 'q', 'indent': False}
                elif P['para_indent'][0] < indent <= P['para_indent'][1]:
                    start = {'kind': 'p', 'indent': True}
                elif cur is None or cur['kind'] not in ('p', 'q', 'li'):
                    start = {'kind': 'p', 'indent': False}
                elif new_frame:
                    start = None if (cur['kind'] == 'p' and (prevfull or not prevtxt.endswith(('.', ':', '?', '!')))) else {'kind': 'p', 'indent': False}
                elif gap > 4 or not prevfull:
                    start = {'kind': 'p', 'indent': False}
                if start and os.environ.get('JOIN') and text.startswith(tuple(os.environ['JOIN'].split('|'))): start = None      # force: not a new paragraph
                if start is None and BREAKS and text.startswith(tuple(BREAKS)): start = {'kind': 'p', 'indent': indent > 3}
                if start:
                    cur = {'id': f'i{len(items)+1:03d}', 'kind': start['kind'], 'indent': start['indent'], 'src': '', 'segs': []}
                    cur['gap'] = round(gap, 1)
                    if cur['kind'] == 'li':
                        cur['hang'] = round(indent, 1); cur['marker'] = mk['text'] if mk and re.match(r'[0-9A-Za-z]', mk['text']) else '•'
                        if start.get('score'): cur['marker'] = start['score']; cur['hang'] = 15.0
                        cur['mx'] = round((mk['x0'] - c0) if mk else 0, 1)
                    items.append(cur)
                cur['src'] = text if not cur['src'] else join_lines(cur['src'], text)
                if not cur['segs'] or (cur['segs'][-1]['page'], cur['segs'][-1]['frame']) != (pn, l['frame']):
                    cur['segs'].append({'page': pn, 'frame': l['frame'], 'letters': 0, 'gap': cur['gap'] if not cur['segs'] else 0.0})
                    info['frames'][l['frame']]['items'].append([cur['id'], len(cur['segs']) - 1])
                    if cur['id'] not in info['items']: info['items'].append(cur['id'])
                cur['segs'][-1]['letters'] += LETTERS(text)
                prev = l
        info['erase'] = []              # inline icons (e.g. the video symbol after "Video 3.1") that would float over reflowed text
        for w in bw + [w for w in words if str(w['role']).startswith('h')]:
            if re.match(r'\d+\.\d+[a-zA-Z]?$', w['text']):
                for o in page.curves + page.rects:
                    if 0 < o['x0'] - w['x1'] < 14 and abs(o['top'] - w['top']) < 9 and o['x1'] - o['x0'] < 13 and o['bottom'] - o['top'] < 13:
                        info['erase'].append([round(o['x0'] - .6, 1), round(o['top'] - .6, 1), round(o['x1'] + .6, 1), round(o['bottom'] + .6, 1)])
        shapes = [(r['x0'], r['top'], r['x1'], r['bottom']) for r in page.rects + page.curves if 12 < r['x1'] - r['x0'] < 330 and 8 < r['bottom'] - r['top'] < 130]
        if opt_merge_boxes:                 # lines of one flow-chart box that were read as separate cells
            for b in sorted((b for b in shapes if b[2] - b[0] < 190 and b[3] - b[1] > 20), key=lambda b: (b[2] - b[0]) * (b[3] - b[1])):
                ins = [c_ for c_ in info['cells'] if b[0] - 1 <= c_['x0'] and b[2] + 1 >= c_['x1'] and b[1] - 2 <= c_['top'] and b[3] + 2 >= c_['bottom'] and abs((b[0] + b[2]) - (c_['x0'] + c_['x1'])) < 9]
                if 2 <= len(ins) <= 5 and abs((b[1] + b[3]) - (min(c_['top'] for c_ in ins) + max(c_['bottom'] for c_ in ins))) < 9:
                    ins.sort(key=lambda c_: c_['top']); m_ = ins[0]
                    for c_ in ins[1:]:
                        m_['src'] += ' ' + c_['src']; m_['nlines'] += c_['nlines']; m_['pos'] += c_['pos']
                        m_['x0'] = min(m_['x0'], c_['x0']); m_['x1'] = max(m_['x1'], c_['x1']); m_['bottom'] = max(m_['bottom'], c_['bottom']); info['cells'].remove(c_)
            for n_, c_ in enumerate(info['cells']): c_['id'] = f'p{pn}_c{n_ + 1}'
        for c_ in info['cells']:            # text centred in a drawn box (flow charts): keep the box
            bx = [b for b in shapes if b[0] - 1 <= c_['x0'] and b[2] + 1 >= c_['x1'] and b[1] - 2 <= c_['top'] and b[3] + 2 >= c_['bottom']
                  and abs((b[0] + b[2]) - (c_['x0'] + c_['x1'])) < 7 and abs((b[1] + b[3]) - (c_['top'] + c_['bottom'])) < 9]
            if bx: c_['box'] = [round(v, 1) for v in min(bx, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))]
        info['rot'] = [dict(r, id=f'p{pn}_r{i+1}', text=clean(r['text'])) for i, r in enumerate(r for r in rots if LETTERS(r['text']) > 1)]
        keep_rot = {(round(r['x'], 1)) for r in rots if LETTERS(r['text']) <= 1}
        info['drop'] = sorted({q for q in rotpos if q[0] not in keep_rot} | {(round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)) for w in drawn for ch in w['chars']})
        pages[pn] = info
    for it in items:
        it['src'] = clean(it['src'])
    empty = {it['id'] for it in items if not re.sub(r'</?[a-z][^>]*>|\*\*|\s', '', it['src'])}
    items = [it for it in items if it['id'] not in empty]
    for info in pages.values():
        for fr in info['frames']: fr['items'] = [x for x in fr['items'] if x[0] not in empty]
        info['items'] = [x for x in info['items'] if x not in empty]
    os.makedirs(out, exist_ok=True)
    with open(f'{out}/layout.json', 'w') as f:
        json.dump({'pages': pages, 'items': items}, f, ensure_ascii=False)
    with open(f'{out}/source.md', 'w') as f:
        for pn, info in pages.items():
            f.write(f'\n## PAGE {pn}\n')
            for r in info['runhead']: f.write(f'<<p{pn}_rh>> {r["text"]}\n')
            if info['h1']: f.write(f'<<p{pn}_h1>> {" ".join(r["text"] for r in info["h1"])}\n')
            for i, r in enumerate(info['toc']): f.write(f'<<p{pn}_toc{i+1}>> {r["text"]}\n')
            for c in info['captions']: f.write(f'<<{c["id"]}>> **{c["bold"]}** | {c["rest"]}\n')
            for c in info['rot']: f.write(f'<<{c["id"]}>> [dikey] {c["text"]}\n')
            for c in info['cells']: f.write(f'<<{c["id"]}>> {c["src"]}\n')
        f.write('\n## BODY\n')
        for it in items:
            f.write(f'<<{it["id"]}>> [{it["kind"]}] {it["src"]}\n\n')
    print(len(items), 'items;', sum(len(p['frames']) for p in pages.values()), 'frames;',
          sum(len(p['cells']) for p in pages.values()), 'cells;', sum(len(p['captions']) for p in pages.values()), 'captions')

if __name__ == '__main__':
    P.update(json.load(open(sys.argv[1])))
    main(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
