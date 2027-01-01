import json,re,sys
ch,nd=sys.argv[1],sys.argv[2]
old=json.load(open(f'ch{ch}/layout.json'));new=json.load(open(f'{nd}/layout.json'));T=json.load(open(f'ch{ch}/tr.json'))
N=lambda s: re.sub(r'[^a-z]','',re.sub(r'\(cid:\d+\)','',s.lower()))
SP=lambda s:[x for x in re.split(r'(?<=[.!?:])\s+(?=[“"(\[•]?[A-ZÇĞİÖŞÜ0-9<])',s.strip()) if x]
L=lambda s:len(re.sub(r'[^\w]','',s))
out={k:v for k,v in T.items() if not re.match(r'i\d+$',k)}
# boundaries in letter space
ob=[];pos=0
for i in old['items']: n=len(N(i['src'])); ob.append((pos,pos+n,i['id'])); pos+=n
nb=[];pos2=0
for i in new['items']: n=len(N(i['src'])); nb.append((pos2,pos2+n,i['id'])); pos2+=n
assert pos==pos2,(pos,pos2)
assert ''.join(N(i['src']) for i in old['items'])==''.join(N(i['src']) for i in new['items'])
pieces={n[2]:[] for n in nb}
for a,b,oid in ob:
    cuts=[(max(a,x),min(b,y),nid) for x,y,nid in nb if x<b and y>a]
    if len(cuts)==1: pieces[cuts[0][2]].append(T[oid]); continue
    tr=SP(T[oid]); tot=sum(map(L,tr)) or 1; cum=[0]
    for s in tr: cum.append(cum[-1]+L(s))
    idx=[0]
    for (x,y,nid) in cuts[:-1]:
        tgt=(y-a)/(b-a)*tot
        k=min(range(idx[-1],len(cum)),key=lambda i:abs(cum[i]-tgt)); idx.append(k)
    idx.append(len(tr))
    for j,(x,y,nid) in enumerate(cuts):
        pieces[nid].append(' '.join(tr[idx[j]:idx[j+1]]))
        if j<len(cuts)-1: print(f'{ch} {oid}->{nid} | TR end: ...{" ".join(tr[idx[j]:idx[j+1]])[-60:]} || next TR: {" ".join(tr[idx[j+1]:])[:50]}')
newsrc={i['id']:i['src'] for i in new['items']}
for nid,ps in pieces.items():
    t=' '.join(p.strip() for p in ps if p.strip()).strip()
    t=re.sub(r'^•\s*','',t)
    out[nid]=t
json.dump(out,open(f'{nd}/tr.json','w'),ensure_ascii=False,indent=0)
