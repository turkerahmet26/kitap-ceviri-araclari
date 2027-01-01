from pypdf import PdfReader, PdfWriter
import os
SRC='/mnt/user-data/uploads/Ferraro_s_Fundamantals_of_Maxillofaciel_Surgery.pdf'
src=PdfReader(SRC); N=len(src.pages)
parts={}  # first page -> (pdf path, first, last)
ranges=[('front6',6,6),('front8',8,10),('parts/p16',16,16),('parts/p148',148,148),('parts/p321',321,321),('parts/p470',470,470)]
CH=[(1,17,28),(2,29,62),(3,63,77),(4,78,89),(5,90,103),(6,104,114),(7,115,125),(8,126,144),(9,145,147),(10,149,158),(11,159,175),(12,176,180),(13,181,190),(14,191,196),(15,197,200),(16,201,214),(17,215,227),(18,228,238),(19,239,250),(20,251,259),(21,260,269),(22,270,285),(23,286,300),(24,301,313),(25,314,320),(26,322,328),(27,329,365),(28,366,378),(29,379,387),(30,388,412),(31,413,421),(32,422,435),(33,436,446),(34,447,469),(35,471,482)]
ranges+= [(f'ch{c:02d}',a,b) for c,a,b in CH]
page_src={}
for d,a,b in ranges:
    r=PdfReader(f'/home/claude/ferraro/{d}/out.pdf'); assert len(r.pages)==b-a+1,(d,len(r.pages))
    for i in range(b-a+1): page_src[a+i]=r.pages[i]
w=PdfWriter()
for p in range(1,N+1): w.add_page(page_src.get(p, src.pages[p-1]))
w.write('/mnt/user-data/outputs/Ferraro_Maksillofasiyal_Cerrahinin_Temelleri_TR.pdf')
print('pages',N,'translated',len(page_src))
