#!/usr/bin/env python3
"""Checks a translation against its source. Usage: checks.py layout.json tr.json [glossary.json] [--oku out.txt]

PROBLEM : must be fixed (numbers, abbreviations, citations, superscripts, link markers, missing text, length)
ANLAM   : meaning-critical word without a counterpart (negation, side/direction, more/less, contraindicated ...): read it again
GLOSS   : glossary target not found
--oku   : writes the source/translation pairs of all meaning-critical sentences for the second reading
"""
import json, re, sys, collections
def nums(t):
    t = re.sub(r'\[(?:kaynakta|özgün):[^\]]*\]', '', t)
    t = re.sub(r'\(cid:\d+\)', '', t)
    return collections.Counter(n.replace(',', '.') for n in re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'(?<=\d)[.,](?=\d{3}\b)', '', t)))
SHOUT = {'NOT', 'DO', 'NEVER', 'ALWAYS', 'MUST', 'AND', 'OR', 'THE'}
def abbrs(t): return {a.rstrip('s') for a in re.findall(r'\b[A-Z][A-Z&]{1,5}\d*s?\b', t)} - SHOUT
def caps(t):
    L = re.findall(r'[^\W\d_]', t); return L and sum(ch.isupper() for ch in L) / len(L) > .6
def cites(t): return re.findall(r'\((?:[^()]*\b[A-Z][a-z]+[^()]*,? )(?:1[89]|20)\d\d[a-z]?\)', t)
def low(t): return t.replace('İ', 'i').replace('I', 'ı').lower()
plain = lambda t: re.sub(r'</?[a-z][^>]*>|\*\*', '', t)
def text_of(v): return v if isinstance(v, str) else ' '.join(v)
def stem_re(target):
    """match a Turkish term with suffixes and consonant softening (cep > cebi, kontraktür > kontraktürü)"""
    out = []
    for w in re.findall(r'[^\W\d_]+', low(re.sub(r'\s*\(.*?\)', '', target))):
        s = w if len(w) <= 4 else w[:max(4, len(w) - 2)]
        if s[-1] in 'pçtk' and len(s) <= 5: s = s[:-1] + {'p': '[pb]', 'ç': '[çc]', 't': '[td]', 'k': '[kğg]'}[s[-1]]
        out.append(s)
    return out
NEGW = re.compile(r"(değil|yok|hiç|hariç|dışı|dışında|engel|önle|önüne|kaçın|rağmen|karşın|ne|asla|olmayan)\w*$|.+m[ae](z|d[ıi]|m[ae]|y[ae]|yan|yen|yıp|yip|yac|yec|sı|si|k|dan|den|lı|li|yı|yi|mış|miş|ktadır|ktedir)\w*$|.+m[ıiuü]yor\w*$|.+s[ıiuü]z\w*$")
def neg_tr(t): return sum(1 for w in re.findall(r'[^\W\d_]+', t) if not re.match(r'mem|ame|uygulam|hastal', w) and NEGW.match(w))
NEG_EN = re.compile(r"\b(?:not|no|never|none|without|cannot|neither|nor)\b|n't\b", re.I)
RULES = [  # (english, turkish)
    (r'\bleft\b(?! (?:with|in place|behind|open))', r'\bsol', 'sol'), (r'\bright (?:side|breast|nipple|arm)|\bon the right\b|\(right\)', r'\bsağ', 'sağ'),
    (r'\bmedial', r'medial|iç ', 'medial'), (r'\blateral', r'lateral|dış|yan', 'lateral'), (r'\bbilateral', r'bilateral|iki taraf|her iki', 'bilateral'),
    (r'\bsuperior', r'superior|üst', 'superior'), (r'\binferior', r'inferior|alt|aşağı', 'inferior'), (r'\banterior', r'anterior|\bön', 'anterior'), (r'\bposterior', r'posterior|arka', 'posterior'),
    (r'\bipsilateral', r'ipsilateral|aynı taraf', 'ipsilateral'), (r'\bcontralateral', r'kontralateral|karşı', 'kontralateral'),
    (r'\bincreas', r'art|yüksel|çoğal|fazla|büyü', 'artış'), (r'\b(?:decreas|reduc(?:e|ed|es|ing)\b)', r'azal|düş|indir|küçült|daha az|redüks', 'azalma'),
    (r'\bhigher\b', r'yüksek|fazla|art|üst', 'daha yüksek'), (r'\blower (?:rate|risk|incidence|complication)', r'düşük|az', 'daha düşük'),
    (r'contraindicat', r'kontrendik', 'kontrendikasyon'), (r'\bshould not|must not|not recommended', r'm[ae]mal|önerilm|m[ae]lı değil|m[ae]yınız', 'yapılmamalı'),
    (r'\bavoid', r'kaçın|önle|sakın|uzak dur', 'kaçınma'), (r'\bpreoperativ', r'ameliyat öncesi|preoperatif', 'preop'), (r'\bpostoperativ', r'ameliyat sonra|postoperatif', 'postop')]
def sents(t): return [x for x in re.split(r'(?<=[.!?:;])(?:<sup>[^<]*</sup>)?\s+(?=[A-ZÇĞİÖŞÜ“‘(*])', t) if x.strip()]
def main(layout, trf, glossf=None, oku=None):
    L = json.load(open(layout)); T = json.load(open(trf))
    G = json.load(open(glossf))['terms'] if glossf else []
    src, body = {it['id']: it['src'] for it in L['items']}, {it['id'] for it in L['items']}
    for pn, p in L['pages'].items():
        for c in p['captions']: src[c['id']] = c['bold'] + ' ' + c['rest']
        for c in p['cells']: src[c['id']] = c['src']
        for c in p.get('rot', []): src[c['id']] = c['text']
        for r in p['runhead']: src[f'p{pn}_rh'] = r['text']
        if p['h1']: src[f'p{pn}_h1'] = ' '.join(x['text'] for x in p['h1'])
        for i, t in enumerate(p['toc']): src[f'p{pn}_toc{i+1}'] = t['text']
    probs, mean, notes, gl, pairs = [], [], [], [], []
    for k in T:
        if not k.startswith('_') and k not in src: probs.append(f'{k}: id not in source')
    for k, s in src.items():
        if k not in T: probs.append(f'{k}: missing'); continue
        t = text_of(T[k])
        if t == '=': continue
        if not t.strip(): probs.append(f'{k}: empty'); continue
        ps, pt = plain(s), plain(t)
        ns, nt = nums(s), nums(t)
        if ns != nt and not k.endswith('_rh'): probs.append(f'{k}: numbers -{dict(ns - nt)} +{dict(nt - ns)}')
        if not caps(s):
            miss = {a for a in abbrs(s) if a not in t}
            if miss: probs.append(f'{k}: abbreviations missing {sorted(miss)}')
            extra = {a for a in abbrs(t) if a not in s} - {'MÖ', 'MS'}
            if extra and not caps(t): probs.append(f'{k}: new capitals {sorted(extra)}')
        for c in cites(s):
            if c[1:-1] not in t: probs.append(f'{k}: citation changed {c}')
        if re.findall(r'<su[pb]>[^<]*</su[pb]>', s) != re.findall(r'<su[pb]>[^<]*</su[pb]>', t): probs.append(f'{k}: superscripts differ')
        if s.count('<i>') != t.count('<i>'): probs.append(f'{k}: italics {s.count("<i>")} vs {t.count("<i>")}')
        if s.count('**') != t.count('**'): probs.append(f'{k}: link markers {s.count("**")} vs {t.count("**")}')
        if k in body and len(ps) > 150:
            r = len(re.sub(r'\([a-z -]+\)', '', pt)) / len(ps); a, b = len(sents(ps)), len(sents(pt))
            if r < .72 or b < a * .75: probs.append(f'{k}: text may be missing (length ratio {r:.2f}, sentences {a} -> {b})')
        hits = [name for en, tr, name in RULES if re.search(en, ps, re.I) and not re.search(tr, low(pt))]
        for en in ('medial', 'lateral', 'superior', 'inferior', 'anterior', 'posterior'):      # swapped sides: compare counts
            a = len(re.findall(r'(?<![a-z])' + en, ps, re.I)); tr = next(x[1] for x in RULES if x[2] == en)
            b = len(re.findall(tr, low(pt)))
            if b < a and en not in hits: hits.append(f'{en} {a}->{b}')
            elif a == 0 and en in ('medial', 'lateral', 'posterior') and re.search(r'(?<![a-zçğıöşü])' + en, low(pt)): hits.append(f'{en} 0->{b}')
        en_n, tr_n = len(NEG_EN.findall(re.sub(r'not only', '', ps))), neg_tr(low(pt))
        if en_n and tr_n < max(1, en_n * .6): hits.append(f'olumsuzluk {en_n}->{tr_n}')
        if hits: mean.append(f'{k}: {", ".join(hits)} | {ps[:90]}')
        crit = lambda x: NEG_EN.search(x) or any(re.search(en, x, re.I) for en, tr, n in RULES if n not in ('artış', 'preop', 'postop', 'anterior', 'posterior', 'superior', 'inferior'))
        if crit(ps) and not k.endswith(('_rh', '_h1')):
            es, ts = sents(ps), sents(pt)
            if len(es) == len(ts): pairs.append((k, [f'EN {e}\nTR {t2}' for e, t2 in zip(es, ts) if crit(e)], ''))
            else: pairs.append((k, ['EN ' + x for x in es if crit(x)], pt))
        lt = low(pt)
        for g in G:
            if re.search(r'\b' + re.escape(g['source']) + r'\b', ps, re.I) and not all(re.search(x, lt) for x in stem_re(g['target'].split('/')[0])):
                gl.append(f'{k}: "{g["source"]}" -> "{g["target"]}"')
        notes += [f'{k}: {n}' for n in re.findall(r'\[kaynakta:[^\]]*\]', t)]
    print(f'{len(src)} öğe, {len(probs)} sorun, {len(mean)} anlam uyarısı, {len(gl)} sözlük uyarısı')
    for tag, lst in (('PROBLEM', probs), ('ANLAM', mean), ('GLOSS', gl), ('NOT', notes)):
        for x in lst: print(f'  {tag} {x}')
    if oku:
        with open(oku, 'w') as f:
            for k, ss, t in pairs: f.write(f'<<{k}>>\n' + '\n'.join(ss) + (f'\nTR {t}' if t else '') + '\n\n')
        print('ikinci okuma dosyası:', oku, len(pairs), 'öğe')
    sys.exit(1 if probs else 0)
if __name__ == '__main__':
    a = sys.argv[1:]; oku = None
    if '--oku' in a: i = a.index('--oku'); oku = a[i + 1]; del a[i:i + 2]
    main(*a, oku=oku) if len(a) > 2 else main(a[0], a[1], oku=oku)
