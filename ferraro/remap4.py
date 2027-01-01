import json,re,sys
ch=sys.argv[1]; nd=f'/tmp/chk{ch}'
old=json.load(open(f'ch{ch}/layout.json'));new=json.load(open(f'{nd}/layout.json'));T=json.load(open(f'ch{ch}/tr.json'))
N=lambda s: re.sub(r'[^a-z]','',re.sub(r'\(cid:\d+\)','',s.lower()))
out={k:v for k,v in T.items() if not re.match(r'i\d+$',k)}
# letter-space concatenation of old Turkish in order -> new items, splitting at numbered markers
ob=[];pos=0
for i in old['items']: n=len(N(i['src'])); ob.append((pos,pos+n,i['id'])); pos+=n
nb=[];pos=0
for i in new['items']: n=len(N(i['src'])); nb.append((pos,pos+n,i)); pos+=n
# group consecutive new items that overlap the same set of old items
groups=[];cur=None
for a,b,it in nb:
    olds=[oid for x,y,oid in ob if x<b and y>a]
    if cur and set(olds)&set(cur['olds']): cur['news'].append(it); cur['olds']=list(dict.fromkeys(cur['olds']+olds))
    else: cur={'news':[it],'olds':olds}; groups.append(cur)
bad=[]
for g in groups:
    tr=' '.join(T[o].strip() for o in g['olds'])
    if len(g['news'])==1:
        it=g['news'][0]; t=tr
        if it.get('num'): t=re.sub(r'^\s*'+re.escape(it['num'])+r'\s*','',t)
        out[it['id']]=t; continue
    pieces=[];rest=tr
    for k,it in enumerate(g['news'][1:]):
        if not it.get('num'): bad.append(g); break
        m=re.search(r'(^|\s)'+re.escape(it['num'])+r'\s',rest)
        if not m: bad.append(g); break
        pieces.append(rest[:m.start()].strip()); rest=rest[m.end():]
    else:
        pieces.append(rest.strip())
        f=g['news'][0]
        if f.get('num'): pieces[0]=re.sub(r'^\s*'+re.escape(f['num'])+r'\s*','',pieces[0])
        for it,p in zip(g['news'],pieces): out[it['id']]=p
        continue
for g in bad: print('BAD',[i['id'] for i in g['news']],g['olds'])
json.dump(out,open(f'{nd}/tr.json','w'),ensure_ascii=False,indent=0)
print(ch,'groups',len(groups),'bad',len(bad))
