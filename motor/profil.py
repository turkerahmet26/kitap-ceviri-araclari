#!/usr/bin/env python3
"""Draft a book profile (font roles, columns) from sample pages.

Usage: profil.py book.pdf "54-66,120-130" out_profile.json
Prints the font table, writes a draft profile. Always review it: run extract.py on one chapter and read source.md.
"""
import collections, json, re, sys, logging
logging.disable(logging.ERROR)
import pdfplumber
FN = lambda w: w['fontname'].split('+')[-1]
FAM = lambda f: re.split(r'[-,]|MT|PS|LT|Std|BT|Bold|Italic|Roman|Regular|Light|Black|Medium|Cond|Oblique', f)[0] or f

def main(pdf_path, ranges, out):
    pns = [n for r in ranges.split(',') for n in range(int(r.split('-')[0]), int(r.split('-')[-1]) + 1)]
    pdf = pdfplumber.open(pdf_path)
    T = collections.OrderedDict(); pages = {}
    for pn in pns:
        pg = pdf.pages[pn - 1]
        ws = pg.extract_words(x_tolerance=1, extra_attrs=['fontname', 'size', 'non_stroking_color'])
        pages[pn] = (float(pg.width), float(pg.height), ws)
        for w in ws:
            k = (FN(w), round(w['size'], 1))
            t = T.setdefault(k, {'chars': 0, 'n': 0, 'pages': set(), 'tops': [], 'ex': '', 'col': collections.Counter()})
            t['chars'] += len(w['text']); t['n'] += 1; t['pages'].add(pn); t['tops'].append(w['top'])
            t['col'][str(w['non_stroking_color'])[:45]] += 1
            if len(t['ex']) < 45: t['ex'] += w['text'] + ' '
    for k, t in sorted(T.items(), key=lambda x: -x[1]['chars']):
        print(f"{k[0]:38} {k[1]:5} kelime={t['n']:5} sayfa={len(t['pages']):3} top={min(t['tops']):.0f}-{max(t['tops']):.0f} {t['ex'][:45]} {t['col'].most_common(2)}")
    (bf, bs) = max(T, key=lambda k: T[k]['chars'])
    fam = FAM(bf)
    sizes = [k[1] for k in T if FAM(k[0]) == fam and T[k]['chars'] > .15 * T[(bf, bs)]['chars']]
    bsz = [s for s in sizes if abs(s - bs) <= 1.2]
    print(f'\ngövde: {bf} {bs} (aile {fam}, boyutlar {bsz})')
    # header zone: lines repeated at the same height near the top
    tops = collections.Counter(round(w['top']) for W, H, ws in pages.values() for w in ws if w['top'] < H * .1 and not (FAM(FN(w)) == fam and abs(w['size'] - bs) < .2))
    head = max([t for t, n in tops.items() if n > len(pns)] or [30]) + 14
    # columns: most frequent line starts and ends of body text
    def cols(odd):
        L, R = collections.Counter(), collections.Counter(); mids = []
        for pn, (W, H, ws) in pages.items():
            if pn % 2 != odd: continue
            b = sorted([w for w in ws if FN(w) == bf and abs(w['size'] - bs) < .2], key=lambda w: (round(w['top']), w['x0']))
            lines = []
            for w in b:
                if lines and abs(lines[-1][-1]['top'] - w['top']) < 2 and -1 < w['x0'] - lines[-1][-1]['x1'] < 9: lines[-1].append(w)
                else: lines.append([w])
            for l in lines:
                if l[-1]['x1'] - l[0]['x0'] > 120: L[round(l[0]['x0'], 1)] += 1; R[round(l[-1]['x1'])] += 1
            mids.append(W)
        if not L: return None
        W = mids[0]; left = [x for x in L if x < W * .35]; right = [x for x in L if x > W * .45]
        if not left or not right: return None
        l0, r0 = max(left, key=L.get), max(right, key=L.get)
        e0 = max([x for x in R if x < r0], key=R.get); e1 = max([x for x in R if x > r0 + 60], key=R.get)
        return l0, e0, r0, e1
    A, B = cols(0), cols(1)
    print('sütunlar çift PDF sayfası:', A, '| tek PDF sayfası:', B)
    base, other = (A, B) if not B or (A and A[0] <= B[0]) else (B, A)
    off = round(other[0] - base[0], 1) if other else 0
    heads = sorted({k[1] for k, t in T.items() if k[1] > bs + 1 and FAM(k[0]) != fam or (k[1] > bs + 1 and 'Bold' in k[0])}, reverse=True)
    heads = [s for s in heads if s < 40 and any(k[1] == s and t['n'] < 400 and max(t['tops']) > head for k, t in T.items())]
    roles = [{'role': 'runhead', 'top_max': head, 'text_re': '[A-Za-z]{3}'}, {'role': 'keep', 'top_max': head}, {'role': 'keep', 'size': [40, 999]}]
    for i, s in enumerate(heads[:5]): roles.append({'role': f'h{i+1}', 'font': sorted({FAM(k[0]) for k in T if k[1] == s}), 'size': [s - .3, s + .3]})
    roles.append({'role': 'bul', 'text_re': '^[•\uf0a7\uf097\uf0b7]$', 'not_font': [fam]})
    small = [k[1] for k in T if FAM(k[0]) == fam]
    roles.append({'role': 'sup', 'font': [fam], 'size': [0, round(min(bsz) * .72, 1)]})
    refs = [s for s in small if min(bsz) * .72 < s < min(bsz) - .6]
    for s in sorted(set(refs)): roles.append({'role': 'keep', 'font': [fam], 'size': [s - .15, s + .15], 'note': 'KONTROL: kaynakça mı?'})
    roles.append({'role': 'body', 'font': [fam], 'size': [round(min(bsz) - .3, 2), round(max(bsz) + .3, 2)]})
    cap = [k for k, t in T.items() if re.search(r'\b(Fig(ure)?\.?|Table)\b', t['ex']) and FAM(k[0]) != fam or (re.search(r'^Fig', t['ex']))]
    cs = cap[0][1] if cap else bs - 1
    P = {'book': '', 'opener': {'font': roles[3].get('font', []), 'size': roles[3].get('size', [0, 0])} if heads else None,
         'page_number': {'text_re': r'^\d+$', 'top_max': head}, 'header_bottom': head,
         'columns': {'x0': [base[0], base[2]], 'x1': [base[1], base[3]], 'odd_offset': off, 'split': round((base[1] + base[2]) / 2, 1)},
         'body_fonts': [fam], 'symbol_fonts': ['STIX', 'Symbol'], 'label_fonts': ['Arial', 'Helvetica'], 'photo_label_fonts': [], 'roles': roles,
         'caption': {'font': sorted({FAM(k[0]) for k in cap}) or [''], 'size': [cs - .3, cs + .3], 'start_re': r'(Fig(ure)?\.?|Table|Box)$'},
         'para_indent': [6, 13.5], 'quote_indent': [13.5, 24], 'frame_gap': 22, 'page_bottom': round(max(w['bottom'] for W, H, ws in pages.values() for w in ws if FN(w) == bf and abs(w['size'] - bs) < .2) + 6),
         'draw': {'serif': 'pagella', 'link': '#000000', 'sans_map': [['Light', 'Lite'], ['Condensed|Narrow|Arial', 'Cond']], 'condensed_re': 'Condensed|Narrow|Arial',
                  'heading_font': 'Cond', 'caption_font': 'Cond', 'title_font': 'Cond', 'title_align': 'left', 'h2_inset': 0, 'runhead_right': base[3] + off, 'runhead_left_end': base[3],
                  'tab_labels': {'SECTION': 'KISIM', 'CHAPTER': 'BÖLÜM', 'PART': 'KISIM'}, 'synopsis': 'Ö Z E T'}}
    json.dump(P, open(out, 'w'), ensure_ascii=False, indent=1)
    print('taslak yazıldı:', out, '| başlık boyutları:', heads, '| üst bant <', head)

if __name__ == '__main__': main(*sys.argv[1:])
