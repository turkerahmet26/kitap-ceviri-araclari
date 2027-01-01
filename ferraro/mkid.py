import json,sys
L=json.load(open(sys.argv[1])); T={}
for it in L['items']: T[it['id']]=it['src']
for pn,p in L['pages'].items():
    for c in p['captions']: T[c['id']]=[c['bold'],c['rest']]
    for c in p['cells']: T[c['id']]=c['src']
    for r in p['runhead']: T[f'p{pn}_rh']=r['text']
    if p['h1']: T[f'p{pn}_h1']=' '.join(x['text'] for x in p['h1'])
json.dump(T,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
