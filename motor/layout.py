#!/usr/bin/env python3
"""Write a translation onto the original PDF pages (original layout), driven by the same profile as extract.py.

Usage: layout.py profile.json book.pdf layout.json tr.json out.pdf
Only the text that is redrawn is removed (page content and form XObjects); reference entries, page numbers and
author lines keep their original glyphs. tr.json may hold "_erase": {"page": [[x0, top, x1, bottom]]} for stray marks.
"""
import io, json, re, sys, os, math
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream
from reportlab.pdfgen import canvas
from reportlab.lib.colors import CMYKColor, black
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Frame
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

P = json.load(open(sys.argv[1]))
D = P['draw']
HERE = os.path.dirname(os.path.abspath(__file__)) + '/fonts/'
RB = '/usr/share/fonts/truetype/roboto/unhinted/RobotoCondensed-'
CAR = '/usr/share/fonts/truetype/crosextra/Carlito-'
for name, path in [('Serif', HERE + D['serif'] + '-regular.ttf'), ('Serif-B', HERE + D['serif'] + '-bold.ttf'), ('Serif-I', HERE + D['serif'] + '-italic.ttf'), ('Serif-BI', HERE + D['serif'] + '-bolditalic.ttf'),
                   ('Sans', CAR + 'Regular.ttf'), ('Sans-B', CAR + 'Bold.ttf'), ('Sans-I', CAR + 'Italic.ttf'), ('Sans-BI', CAR + 'BoldItalic.ttf'),
                   ('Cond', RB + 'Regular.ttf'), ('Cond-B', RB + 'Bold.ttf'), ('Cond-I', RB + 'Italic.ttf'), ('Cond-BI', RB + 'BoldItalic.ttf'),
                   ('Lite', RB + 'Light.ttf'), ('Lite-B', RB + 'Bold.ttf'), ('Lite-I', RB + 'LightItalic.ttf'), ('Lite-BI', RB + 'BoldItalic.ttf'),
                   ('Sym', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
for fam in ('Serif', 'Sans', 'Cond', 'Lite'):
    addMapping(fam, 0, 0, fam); addMapping(fam, 1, 0, fam + '-B'); addMapping(fam, 0, 1, fam + '-I'); addMapping(fam, 1, 1, fam + '-BI')
from reportlab.lib.colors import Color
BLUE = CMYKColor(1, 1, 0, 0)
BODY_SIZE = float(os.environ.get('BODYSIZE', '8.2'))
PITCH, PARA_INDENT, BULLET_INDENT, Q_INDENT = 11.0, 11.0, 11.0, 14.2
VOW = set('aeıioöuüâîûAEIİOÖUÜÂÎÛ')
TEXT_OPS = {b'Tj', b'TJ', b"'", b'"'}
TAGRE = re.compile(r'<(/?)(i|sup|b)>')

def hyph_word(w):
    if len(w) < 7 or not w.isalpha(): return w
    idx = [i for i, ch in enumerate(w) if ch in VOW]
    cuts = []
    for a, b in zip(idx, idx[1:]):
        cut = a + 1 if b - a - 1 == 0 else b - 1
        if 2 <= cut <= len(w) - 2: cuts.append(cut)
    for cut in reversed(cuts): w = w[:cut] + '\xad' + w[cut:]
    return w

def hyphenate(t):
    out, depth = [], 0
    toks = re.split(r'(</?[a-z][^>]*>|\(|\)|[^\W\d_]+)', t)
    for j, tok in enumerate(toks):
        if tok == '(': depth += 1
        elif tok == ')': depth = max(0, depth - 1)
        nxt = ''.join(toks[j + 1:j + 4]); prv = ''.join(toks[max(0, j - 3):j])
        near_tag = re.match(r'[^\w<*]*(<|\*\*)', nxt) or re.search(r'(>|\*\*)[^\w>*]*$', prv)
        if tok and re.fullmatch(r'[^\W\d_]+', tok) and depth == 0 and not near_tag: tok = hyph_word(tok)
        out.append(tok)
    return ''.join(out)

def cmyk(c):
    if isinstance(c, (list, tuple)) and len(c) == 4: return CMYKColor(*c)
    if isinstance(c, (list, tuple)) and len(c) == 3: return Color(*c)
    return black

def baseline(line):
    return line.get('by', line['bottom'] - 0.2 * line['size'])

def esc(t, link=True):
    t = TAGRE.sub(lambda m: '\x01' + m.group(1) + m.group(2) + '\x02', t)
    t = t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    for tg in ('i', 'b'):
        t = t.replace(f'\x01{tg}\x02', f'<{tg}>').replace(f'\x01/{tg}\x02', f'</{tg}>')
    t = t.replace('\x01sup\x02', '<super rise="2.8" size="5.1">').replace('\x01/sup\x02', '</super>')
    t = re.sub(r'(\d) (?=(mm|cm|μm|µm|mL|ml|mg|kg|g|%|°C)\b)', '\\1\u00a0', t)
    t = t.replace('\n', '<br/>')
    rep = r'<font color="%s">\1</font>' % D['link'] if link else r'<b>\1</b>'
    t = re.sub(r'([⊆⊂≅≈])', r'<font name="Sym">\1</font>', t)
    return re.sub(r'\*\*(.+?)\*\*', rep, t, flags=re.S)

# ---------- selective text removal ----------
def mul(m, n):
    a, b, c, d, e, f = m; a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + b * c2, a * b2 + b * d2, c * a2 + d * c2, c * b2 + d * d2, e * a2 + f * c2 + e2, e * b2 + f * d2 + f2)

def strip_text(writer, page, drop, W):
    """Remove text-showing operators whose glyph run contains a word that will be redrawn (page content + form XObjects)."""
    from pypdf.generic import NameObject, StreamObject, DictionaryObject, DecodedStreamObject
    spans, byy = [], {}
    for dx, dy in drop: byy.setdefault(round(dy), []).append((dx, dy))
    near = lambda y: byy.get(round(y), []) + byy.get(round(y) - 1, []) + byy.get(round(y) + 1, [])
    def process(ops, ctm0, res):
        runs, forms = [], []
        ctm = ctm0; stack = []
        tm = tlm = (1, 0, 0, 1, 0, 0); leading = 0; rise = 0; fsize = 1.0
        for i, (operands, op) in enumerate(ops):
            if op == b'Tf': fsize = float(operands[1])
            if op == b'q': stack.append((ctm, leading, rise, fsize))
            elif op == b'Q':
                if stack: ctm, leading, rise, fsize = stack.pop()
            elif op == b'cm': ctm = mul(tuple(float(v) for v in operands), ctm)
            elif op == b'BT': tm = tlm = (1, 0, 0, 1, 0, 0)
            elif op == b'Ts': rise = float(operands[0])
            elif op == b'TL': leading = float(operands[0])
            elif op == b'Tm': tm = tlm = tuple(float(v) for v in operands)
            elif op in (b'Td', b'TD'):
                tx, ty = float(operands[0]), float(operands[1])
                if op == b'TD': leading = -ty
                tlm = mul((1, 0, 0, 1, tx, ty), tlm); tm = tlm
            elif op == b'T*' or op in (b"'", b'"'):
                tlm = mul((1, 0, 0, 1, 0, -leading), tlm); tm = tlm
            elif op == b'Do': forms.append((operands[0], ctm))
            if op in TEXT_OPS:
                m = mul(mul((1, 0, 0, 1, 0, rise), tm), ctm)
                x0 = m[4]
                if op == b'TJ' and len(operands[0]) and not isinstance(operands[0][0], (str, bytes)):
                    try: x0 += -float(operands[0][0]) / 1000 * fsize * m[0]
                    except Exception: pass
                runs.append((i, x0, m[5]))
                tm = mul((1, 0, 0, 1, 0.01, 0), tm)
        dropi = set()
        for i, x, y in runs:
            nxt = [x2 for j, x2, y2 in runs if abs(y2 - y) < 0.8 and x2 > x + 0.5]
            end = min(nxt) if nxt else W + 10
            if any(abs(dy - y) < 0.8 and x - 1.0 <= dx < end - 0.5 for dx, dy in near(y)):
                dropi.add(i); spans.append((y, x, end))
        out = []
        for i, (operands, op) in enumerate(ops):
            if i in dropi:
                if op in (b"'", b'"'): out.append(([], b'T*'))
                continue
            out.append((operands, op))
        xo = res.get('/XObject') if res else None
        xo = xo.get_object() if xo is not None else None
        if xo and forms:
            new = DictionaryObject(xo); changed = False
            for name, fctm in forms:
                fo = xo[name].get_object()
                if fo.get('/Subtype') != '/Form': continue
                mat = tuple(float(v) for v in fo.get('/Matrix', (1, 0, 0, 1, 0, 0)))
                cs = ContentStream(fo, writer)
                n0 = len(spans)
                fres = DictionaryObject(fo.get('/Resources', DictionaryObject()).get_object())
                ops2, fres = process(cs.operations, mul(mat, fctm), fres)
                if len(spans) == n0: continue
                cs.operations = ops2
                st = DecodedStreamObject()
                for k, v in fo.items():
                    if k not in ('/Length', '/Filter', '/DecodeParms'): st[NameObject(k)] = v
                st[NameObject('/Resources')] = fres
                st.set_data(cs.get_data())
                new[NameObject(name)] = writer._add_object(st.flate_encode()); changed = True
            if changed:
                res = DictionaryObject(res); res[NameObject('/XObject')] = new
        return out, res
    cs = ContentStream(page.get_contents(), writer)
    ops, res = process(cs.operations, (1, 0, 0, 1, 0, 0), page['/Resources'].get_object())
    cs.operations = ops
    page.replace_contents(cs)
    page[NameObject('/Resources')] = res
    return {'spans': spans}

# ---------- text splitting across frames ----------
def balance(parts):
    out, carry = [], []
    for p in parts:
        p = ''.join(carry) + p; carry = []
        if p.count('**') % 2: p += '**'; carry.append('**')
        depth = []
        for m in TAGRE.finditer(p):
            if m.group(1):
                if depth: depth.pop()
            else: depth.append(m.group(2))
        for tg in reversed(depth): p += f'</{tg}>'
        carry += [f'<{tg}>' for tg in depth]
        out.append(p)
    return out

def split_share(text, segs, shift=None):
    if len(segs) == 1: return [text]
    words = text.split(' ')
    letters = [len(re.findall(r'[^\W\d_]', TAGRE.sub('', w))) for w in words]
    total = sum(letters) or 1
    src_total = sum(s['letters'] for s in segs) or 1
    parts, start, acc, cum = [], 0, 0, 0
    for s in segs[:-1]:
        cum += s['letters'] / src_total
        target = cum * total
        i = start
        while i < len(words) and acc + letters[i] / 2 < target:
            acc += letters[i]; i += 1
        parts.append(' '.join(words[start:i])); start = i
    parts.append(' '.join(words[start:]))
    for k, n in (shift if shift and isinstance(shift[0], list) else [shift] if shift else []):   # hand correction(s): move n words of part k back into part k-1; n < 0: move the last -n words of part k-1 forward into part k
        if n < 0:
            w_ = parts[k - 1].split(' '); parts[k] = ' '.join(w_[n:]) + ' ' + parts[k]; parts[k - 1] = ' '.join(w_[:n])
        else:
            w_ = parts[k].split(' '); parts[k - 1] += ' ' + ' '.join(w_[:n]); parts[k] = ' '.join(w_[n:])
    return balance(parts)

def styles(scale, lf=1.0, BODY_SIZE=9.5, PITCH=11.0):
    s = scale
    base = ParagraphStyle('p', fontName='Serif', fontSize=BODY_SIZE * s, leading=PITCH * s * lf, alignment=TA_JUSTIFY,
                          splitLongWords=0, allowWidows=1, allowOrphans=1, embeddedHyphenation=1, hyphenationLang='')
    return {
        'p': base,
        'pi': ParagraphStyle('pi', parent=base, firstLineIndent=PARA_INDENT * s),
        'q': ParagraphStyle('q', parent=base, leftIndent=Q_INDENT),
        'li': ParagraphStyle('li', parent=base, leftIndent=BULLET_INDENT, bulletIndent=0, bulletFontName='Sans', bulletFontSize=BODY_SIZE * s * 1.15),
        'lic': ParagraphStyle('lic', parent=base, leftIndent=BULLET_INDENT),
        'h2': ParagraphStyle('h2', fontName='Sans-B', fontSize=11 * s, leading=13 * s, alignment=TA_LEFT, leftIndent=2.8),
        'h3': ParagraphStyle('h3', fontName='Sans-B', fontSize=11 * s, leading=13 * s, alignment=TA_LEFT),
        'h4': ParagraphStyle('h4', fontName='Sans-B', fontSize=10 * s, leading=12 * s, alignment=TA_LEFT),
        'h5': ParagraphStyle('h5', fontName='Sans-I', fontSize=10 * s, leading=12 * s, alignment=TA_LEFT),
    }

def flowables(frame, L, scale, parts, lf=1.0):
    st = styles(scale, lf, frame['size'], frame['pitch'] or frame['size'] * 1.16)
    items = {it['id']: it for it in L['items']}
    fl = []
    for iid, si in frame['items']:
        it = items[iid]
        text = parts[iid][si]
        first = si == 0
        k = it['kind']
        if k == 'p': style = st['pi'] if (it['indent'] and first) else st['p']
        elif k == 'li': style = st['li'] if first else st['lic']
        else: style = st[k]
        if k == 'li':
            num = it.get('marker', '•') != '•'
            style = ParagraphStyle('l2', parent=style, leftIndent=it.get('hang', 11), bulletIndent=it.get('mx', 0), bulletFontName=(D['heading_font'] + '-B') if num else 'Sym', bulletFontSize=frame['size'] * scale * (.95 if num else .7))
        if k in ('p', 'li', 'q') and si < len(it['segs']) - 1:
            style = ParagraphStyle('j', parent=style, justifyLastLine=1)
        para = Paragraph(hyphenate(esc(text)) if not k.startswith('h') else esc(text), style,
                         bulletText=(it.get('marker', '•') if it.get('marker', '•') != '•' else '■') if (k == 'li' and first) else None)
        para._gap = it['segs'][si]['gap'] * scale if first else 0
        para._kind = k
        para.spaceBefore = para._gap
        fl.append(para)
    return fl

def fill(frames, fl, c):
    fl = list(fl); fi = 0
    while fl and fi < len(frames):
        fr = frames[fi]; f = fl[0]
        if fr.add(f, c):
            fl.pop(0); continue
        parts = fr.split(f, c)
        if parts:
            fr.add(parts[0], c)
            for p in parts[1:]: p._kind = f._kind; p._gap = 0
            fl[0:1] = parts[1:]
        fi += 1
    return not fl

def make_frames(info, slack=3):
    H = info['h']
    out = []
    for f in info['frames']:
        sl = max(slack, f.get('ext', 0))
        top = f['top'] - (1.5 if f.get('head') else 0)
        out.append(Frame(f['x0'], H - f['bottom'] - sl, f['x1'] - f['x0'] + 0.5, f['bottom'] - top + sl + 2,
                         leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, showBoundary=0))
    return out

def fit_text(c, text, font, size, x, y, maxw=None, align='left', color=black):
    if maxw:
        while pdfmetrics.stringWidth(text, font, size) > maxw and size > 4: size -= 0.1
    c.setFont(font, size); c.setFillColor(color)
    if align == 'right': c.drawRightString(x, y, text)
    elif align == 'center': c.drawCentredString(x, y, text)
    else: c.drawString(x, y, text)

def sans(font):
    if re.search(D['condensed_re'], font):
        b, i = 'Bold' in font, 'Italic' in font
        fam = next(v for k, v in D['sans_map'] if re.search(k, font))
        return fam + ('-BI' if b and i else '-B' if b else '-I' if i else '')
    b, i = 'Bold' in font or 'Black' in font, 'Italic' in font
    return 'Sans' + ('-B' if b and not i else '-I' if i and not b else '-BI' if b and i else '')

def merge_hanging(cells, T):
    """Join hanging-indent continuation lines of numbered/bulleted items (split by the extractor) into their item."""
    cells = [dict(x) for x in sorted(cells, key=lambda x: (x['top'], x['x0']))]
    for x in cells: x['tr'] = T.get(x['id'], x['src'])
    out = []
    for b in cells:
        host = None
        for a in out:
            last = a['src'].split('\n')[-1]
            if (0 <= b['top'] - a['bottom'] < 4 and 1.5 < b['x0'] - a['x0'] < 14 and abs(a['size'] - b['size']) < .3
                    and a['bold'] == b['bold'] and re.match(r'(\d+\.|[a-z]\.|•|–)\s', last)):
                host = a
        if host:
            host['tr'] = host['tr'].rstrip() + ' ' + b['tr'].lstrip()
            host['src'] = host['src'] + ' ' + b['src'].replace('\n', ' ')
            host['bottom'] = b['bottom']; host['x1'] = max(host['x1'], b['x1'])
        else:
            out.append(b)
    return out

def draw_cells(c, info, T, pn):
    H = info['h']; cells = merge_hanging(info['cells'], T)
    for cell in cells:
        tr = cell['tr']
        if not tr.strip(): continue
        x0 = cell['x0']; w0 = cell['x1'] - cell['x0']
        # room to the right: next cell starting on overlapping rows
        cx0, cx1 = info['cx0'], info['cx1']
        if cell['x1'] <= cx1[0] + 3: right = cx1[0] + 2
        elif cell['x1'] <= cx1[1] + 2: right = cx1[1] + 2
        else: right = info['w'] - 12
        for o in cells:
            if o is cell: continue
            if o['x0'] > cell['x1'] - 1 and o['top'] < cell['bottom'] + 1 and o['bottom'] > cell['top'] - 1:
                right = min(right, o['x0'] - 3)
        al = cell.get('align', 'left')
        photo = any(x in cell['font'] for x in P.get('photo_label_fonts', [])); label = photo or any(x in cell['font'] for x in P.get('label_fonts', []))
        if photo: avail_w = w0 * 1.06
        elif al == 'left': avail_w = max(w0, min(right - x0, w0 * 1.6 + 10) if cell['nlines'] == 1 or label else right - x0)
        else: avail_w = w0 * 1.15; x0 -= w0 * (.075 if al == 'center' else .15)
        if cell['id'] in T.get('_w', {}): 
            wl = T['_w'][cell['id']]; wl = wl if isinstance(wl, list) else [wl, None]; avail_w = wl[0]      # hand-set width (and height) limit
            if al == 'center': x0 = (cell['x0'] + cell['x1']) / 2 - avail_w / 2
        below = info['h']
        for o in cells:
            if o is cell: continue
            if o['top'] >= cell['bottom'] - 1 and o['x0'] < x0 + avail_w and o['x1'] > x0:
                below = min(below, o['top'])
        avail_h = (cell['bottom'] - cell['top']) + max(0, min(below - cell['bottom'] - 2, cell['size'] * 2.4))
        if cell['id'] in T.get('_w', {}) and wl[1]: avail_h = wl[1]
        font = 'Serif' if re.search('Minion|Palatino|Times', cell['font']) else sans(cell['font'])
        size = cell['size']
        col = cmyk(cell['color'])
        box = cell.get('box')
        if box: al = 'center'; x0 = box[0] + 1.5; avail_w = box[2] - box[0] - 3; avail_h = box[3] - box[1] - 1
        while True:
            st = ParagraphStyle('c', fontName=font, fontSize=size, leading=size * 1.14, alignment={'left': 0, 'center': 1, 'right': 2}[al], textColor=col)
            p = Paragraph(esc(tr, link=False), st)
            pw, ph = p.wrap(avail_w, 1000)
            widest = max([pdfmetrics.stringWidth(x, font, size) for x in re.sub(r'</?[a-z][^>]*>|\*\*', '', tr).split()] or [0])
            if (ph <= avail_h + 0.5 and widest <= avail_w) or size < 5.2: break
            size -= 0.15
        if box: p.drawOn(c, x0, H - (box[1] + box[3]) / 2 - ph / 2 + size * .05)
        else: p.drawOn(c, x0, H - cell['top'] - ph + size * 0.18)

def draw_page(c, pn, L, T, parts):
    info = L['pages'][str(pn)]
    H, W = info['h'], info['w']
    if info['runhead']:
        r = dict(info['runhead'][0]); y = H - baseline(r)
        tr = T.get(f'p{pn}_rh', r['text']).strip()
        if not info['tab']: fit_text(c, tr, D['heading_font'], r['size'] - .4, min(r['x1'], D['runhead_right']), y, maxw=300, align='right')
        else: fit_text(c, tr, D['heading_font'], r['size'] - .4, r['x0'], y, maxw=D['runhead_left_end'] - r['x0'])
    for t in info['tab']:
        for p in t['parts']:
            fit_text(c, D['tab_labels'].get(p['t'], p['t']), D['heading_font'] + '-B', t['size'] - .3, p['x1'], H - baseline(t), align='right', color=cmyk(p['color']))
    for t in info['syn']:
        fit_text(c, D['synopsis'], D['heading_font'], t['size'], t['x0'], H - baseline(t), color=cmyk(t['color']))
    for b in info['bul']:
        c.setFont('Sans', b['size'] * 1.1); c.setFillColor(CMYKColor(.85, .2, .05, .15) if b['text'] != '•' else cmyk(b['color'])); c.drawString(b['pos'][0], b['pos'][1], '•')
    if info['h1']:
        tr = T[f'p{pn}_h1'].split('\n')
        ta = D['title_align'] if D['title_align'] != 'auto' else 'left' if min(l['x0'] for l in info['h1']) < info['cx0'][0] + 15 else 'right'
        for k, l in enumerate(info['h1']):
            if k < len(tr): fit_text(c, tr[k], D['title_font'], l['size'] - 1, info['cx1'][1] if ta == 'right' else l['x0'], H - baseline(l), maxw=info['cx1'][1] - info['cx0'][0], align=ta)
    # captions
    for cap in info['captions']:
        bold, rest = T.get(cap['id'], [cap['bold'], cap['rest']])
        w = cap['right'] - cap['x0']
        avail = (cap['bottom'] - cap['top']) + cap.get('ext', 4)
        size = cap['size']
        while True:
            st = ParagraphStyle('c', fontName=D['caption_font'], fontSize=size, leading=size * 1.14, alignment=TA_LEFT)
            rest_h = esc(rest, link=False)
            rest_h = re.sub(r'<b><i>(.*?)</i></b>|<i><b>(.*?)</b></i>', r'<i>\1\2</i>', rest_h)
            if 0: rest_h = re.sub(r'<i>', '<font size="%.1f"><i>' % (size * 0.88), rest_h).replace('</i>', '</i></font>')
            p = Paragraph((f'<font color="#4d4d4d"><b>{esc(bold, link=False)}</b></font> ' if bold else '') + rest_h, st)
            _, h = p.wrap(w, 1000)
            if h <= avail or size < 5.8: break
            size -= 0.1
        p.drawOn(c, cap['x0'], H - cap['top'] - h + size * 0.2)
    draw_cells(c, info, T, pn)
    for o in T.get('_over', {}).get(str(pn), []):      # labels inside raster figures: cover the old text and write the translation
        if isinstance(o, dict) and 'ref' in o:      # italic author note under a reference: {"ref": [x0, x_first, top, x1, bottom], "t": text, "size": pt}
            from reportlab.platypus import Paragraph as P_
            from reportlab.lib.styles import ParagraphStyle as S_
            x0, xf, y0, x1, y1 = o['ref']; lh = 9.0; sz = o.get('size', 8); c.setFillColorRGB(1, 1, 1)
            while True:
                q = P_('<i>' + o['t'] + '</i>', S_('r', fontName=o.get('font', 'Serif'), fontSize=sz, leading=min(9.0, sz * 1.13), firstLineIndent=xf - x0))
                h_ = q.wrap(x1 - x0, 999)[1]
                if h_ <= y1 - y0 + 2.5 or sz < 6: break
                sz -= .1
            q.drawOn(c, x0, H - y0 - h_ + .6); continue
        if isinstance(o, dict):         # {"box": [x0, top, x1, bottom], "t": text, "bg": rgb, "color": rgb, "size": pt, "bold": 1, "rot": 90}
            if o.get('paras'):          # a whole text page inside an image: [[indent, space before, align 0|1, markup], ...] with fixed size
                from reportlab.platypus import Paragraph as P_
                from reportlab.lib.styles import ParagraphStyle as S_
                x0, y0, x1, y1 = o['box']; fn = D['heading_font']; sz = o.get('size', 8)
                c.setFillColorRGB(*o.get('bg', (1, 1, 1))); c.rect(x0, H - y1, x1 - x0, y1 - y0, stroke=0, fill=1); y = H - y0
                for ind, sb, al, mk in o['paras']:
                    mk = mk.replace('<b>', f'<font name="{fn}-B">').replace('</b>', '</font>')
                    q = P_(mk, S_('o', fontName=fn, fontSize=sz, leading=sz * 1.22, leftIndent=ind, firstLineIndent=-12 if ind else 0, alignment=al))
                    w_, h_ = q.wrap(x1 - x0, 999); y -= sb + h_; q.drawOn(c, x0, y)
                if y < H - y1: print('OVERFLOW paras', pn, round(H - y1 - y, 1))
                continue
            x0, y0, x1, y1 = o['box']; ls = o['t'].split('\n'); sz = o.get('size', 7.5); fn = D['heading_font'] + ('-B' if o.get('bold') else '')
            c.setFillColorRGB(*o.get('bg', (1, 1, 1))); c.rect(x0, H - y1, x1 - x0, y1 - y0, stroke=0, fill=1); c.setFillColorRGB(*o.get('color', (0, 0, 0)))
            long_ = (y1 - y0) if o.get('rot') else (x1 - x0)
            while max(pdfmetrics.stringWidth(l, fn, sz) for l in ls) > long_ * (1.25 if o.get('rot') else .98) and sz > 4.5: sz -= .1
            c.saveState(); c.translate((x0 + x1) / 2, H - (y0 + y1) / 2); c.rotate(o.get('rot', 0)); c.setFont(fn, sz)
            for n_, l in enumerate(ls): c.drawCentredString(0, (len(ls) / 2 - n_ - .5) * sz * 1.22 - sz * .34, l)
            c.restoreState(); continue
        x0, y0, x1, y1, tr = o[:5]; al = o[5] if len(o) > 5 else 'left'; bg = o[6] if len(o) > 6 else (1, 1, 1)
        ls = tr.split('\n'); lh = (y1 - y0) / len(ls); sz = min(8.2, max(6.5, lh * .98)) ; fn = D['heading_font']
        if len(o) > 7: sz = o[7]; fn += '-B'          # larger bold label
        room = (400 if len(o) > 7 else x1 - x0) * (1.12 if al != 'center' else 1.2)
        while max(pdfmetrics.stringWidth(l, fn, sz) for l in ls) > room and sz > 5.5: sz -= .1
        c.setFillColorRGB(*bg); c.rect(x0 - .8, H - y1 - 1, x1 - x0 + 1.6, y1 - y0 + 1.8, stroke=0, fill=1); c.setFillColor(black); c.setFont(fn, sz)
        for n_, l in enumerate(ls):
            yb = H - y0 - lh * n_ - lh * .5 - sz * .34
            (c.drawString(x0, yb, l) if al == 'left' else c.drawRightString(x1, yb, l) if al == 'right' else c.drawCentredString((x0 + x1) / 2, yb, l))
    for r in info.get('rot', []):
        tr = T.get(r['id'], r['text']); mid_y = (r['y0'] + r['last']) / 2; fn = sans(r['font']); sz = r['size']
        L_ = abs(r['last'] - r['y0']) * 1.25 + 10
        while pdfmetrics.stringWidth(tr, fn, sz) > L_ and sz > 5: sz -= .1
        c.saveState(); c.translate(r['x'], mid_y); c.rotate(90 if r['up'] else -90); c.setFont(fn, sz); c.setFillColor(black); c.drawCentredString(0, 0, tr); c.restoreState()
    dummy = lambda: canvas.Canvas(io.BytesIO(), pagesize=(W, H))
    items = {it['id']: it for it in L['items']}
    one = lambda fd: make_frames({'h': H, 'frames': [fd]})[0]
    body, scales = [], []
    for fd in info['frames']:
        if fd['kind'] != 'body':
            tr = parts[fd['items'][0][0]][0]
            fn = D['heading_font'] + D.get('heading_styles', {}).get(fd['kind'], '-I' if fd['kind'] in ('h4', 'h5') else '-B')
            ls = tr.split('\n') if fd['nl'] > 1 else [tr]
            x = fd['x0'] + (D.get('h2_inset', 0) if fd['kind'] == 'h2' else 0)
            pit = fd['pitch'] or fd['size'] * 1.15
            for k, t in enumerate(ls):
                fit_text(c, re.sub(r'</?[a-z][^>]*>|\*\*', '', t), fn, fd['size'] * .96, x, H - fd['bottom'] + .2 * fd['size'] + pit * (len(ls) - 1 - k), maxw=fd['x1'] - x)
            continue
        best = None
        for sc in [x / 100 for x in range(100, 69, -1)]:
            if fill([one(fd)], flowables(fd, L, sc, parts), dummy()): best = sc; break
        if best is None:
            best = 0.7; print(f'page {pn}: frame text does not fit even at scale 0.7', file=sys.stderr)
        # a paragraph cut by the frame end must not leave a short last line: hand those words to its next part
        for _ in range(3):
            iid, si = fd['items'][-1]; it = items[iid]
            if si >= len(it['segs']) - 1: break
            f = flowables(fd, L, best, parts)[-1]
            wd = fd['x1'] - fd['x0'] + .5
            f.wrap(wd, 2000)
            ln = f.blPara.lines[-1]
            extra = ln[0] if isinstance(ln, tuple) else ln.extraSpace
            words_ = ln[1] if isinstance(ln, tuple) else ' '.join(getattr(w, 'text', '') for w in ln.words).split()
            if extra < .13 * wd or len(f.blPara.lines) < 2: break
            ws = parts[iid][si].split(' '); k = len(words_)
            bal = lambda t: t.count('**') % 2 == 0 and all(t.count(f'<{g}>') == t.count(f'</{g}>') for g in ('b', 'i', 'sup', 'sub'))
            while k < len(ws) and not bal(' '.join(ws[-k:])): k += 1
            if k >= len(ws): break
            parts[iid][si + 1] = ' '.join(ws[-k:]) + ' ' + parts[iid][si + 1]; parts[iid][si] = ' '.join(ws[:-k])
        scales.append(best); lf = 1.0
        for cand in [x / 100 for x in range(118, 100, -2)]:
            if fill([one(fd)], flowables(fd, L, best, parts, cand), dummy()): lf = cand; break
        fill([one(fd)], flowables(fd, L, best, parts, lf), c)
    return [round(x, 2) for x in scales]

def main(pdf, layout, trf, out):
    L = json.load(open(layout)); T = json.load(open(trf))
    for _pn, p in L['pages'].items():
        for cp in p['captions']:
            lim = min([b['top'] for b in p['frames'] + p['cells'] + p['captions'] if b['top'] > cp['bottom'] - 2 and b['x0'] < cp['right'] and b['x1'] > cp['x0']] + [p['h'] - 32])
            cp['ext'] = max(3, min(22, lim - cp['bottom'] - 5))
        for f in p['frames']:
            if f['kind'] != 'body': continue
            below = [g['top'] for g in p['frames'] if g['col'] == f['col'] and g['top'] > f['bottom']] + [g['top'] - 6 for g in p['cells'] + p['captions'] if g['top'] > f['bottom'] and g['x0'] < f['x1'] and g['x1'] > f['x0']] + [o['box'][1] for o in T.get('_over', {}).get(_pn, []) if isinstance(o, dict) and o.get('head') and o['box'][1] > f['bottom'] and o['box'][0] < f['x1'] and o['box'][2] > f['x0']]
            if below and min(below) - f['bottom'] < 45: f['ext'] = max(3, min(below) - f['bottom'] - 10)
            elif not below and f['bottom'] > P['page_bottom'] - 52: f['ext'] = max(3, P['page_bottom'] - f['bottom'])
    for it in L['items']:
        if it['kind'].startswith('h'):
            for s in it['segs']: L['pages'][str(s['page'])]['frames'][s['frame']]['head'] = True
    for k, v in T.items():
        if isinstance(v, str): T[k] = re.sub(r'(Şekil|Tablo|Bölüm|Video|Kutu) (?=\d)', '\\1\u00a0', v)
    parts = {it['id']: split_share(T[it['id']], it['segs'], T.get('_shift', {}).get(it['id'])) for it in L['items']}
    reader = PdfReader(pdf)
    writer = PdfWriter()
    report, st = {}, {}
    for pn in sorted(int(p) for p in L['pages']):
        writer.add_page(reader.pages[pn - 1])
        page = writer.pages[-1]
        info = L['pages'][str(pn)]
        keepc = {tuple(q) for cell in info['cells'] if T.get(cell['id']) == '=' for q in cell.get('pos', [])}      # "=" keeps the source glyphs
        info['drop'] = [q for q in info['drop'] if tuple(q) not in keepc]
        info['cells'] = [cell for cell in info['cells'] if T.get(cell['id']) != '=']
        refs = [o['ref'] for o in T.get('_over', {}).get(str(pn), []) if isinstance(o, dict) and 'ref' in o]      # author notes: remove the source text itself
        if refs:
            import pdfplumber
            with pdfplumber.open(pdf) as pb:
                chs = pb.pages[pn - 1].chars; off_ = sorted(round(q['top'] + q['matrix'][5], 2) for q in chs); off_ = off_[len(off_) // 2]
                for ch in chs:
                    top_ = off_ - ch['matrix'][5]      # line top from the baseline, so symbol fonts count too
                    for x0, xf, y0, x1, y1 in refs:
                        if x0 - 1 <= ch['x0'] <= x1 + 4 and ((abs(top_ - y0) < 3 and ch['x0'] >= xf - .5) or y0 + 3 < top_ < y1 - 5):
                            info['drop'].append((round(ch['matrix'][4], 1), round(ch['matrix'][5], 1)))
        st[pn] = strip_text(writer, page, info['drop'], info['w'])
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(info['w'], info['h']))
        for fx in info.get('fixed', []):
            if any(r_[0] - 1 <= fx['x0'] <= r_[3] + 4 and r_[2] - 1 <= fx['top'] < r_[4] - 3 for r_ in refs): continue
            for ln in fx['lines']:
                x, y = ln['pos']
                if any(abs(sy - y) < 0.8 and sx - 1 <= x < se - 0.5 for sy, sx, se in st[pn]['spans']):
                    fit_text(c, ln['text'], sans(fx['font']), fx['size'] * (.95 if 'Cond' in fx['font'] else 1), x, y, color=cmyk(fx['color']))
        for x0, y0, x1, y1, *col in T.get('_erase', {}).get(str(pn), []) + info.get('erase', []):      # stray vector marks belonging to removed text; optional 5th value = [r, g, b]
            c.setFillColorRGB(*col[0]) if col else c.setFillColor(CMYKColor(0, 0, 0, 0)); c.rect(x0, info['h'] - y1, x1 - x0, y1 - y0, stroke=0, fill=1)
        report[pn] = draw_page(c, pn, L, T, parts)
        c.showPage(); c.save()
        page.merge_page(PdfReader(buf).pages[0])
    writer.write(out)
    print('font scale per page:', report)


if __name__ == '__main__':
    main(*sys.argv[2:])
