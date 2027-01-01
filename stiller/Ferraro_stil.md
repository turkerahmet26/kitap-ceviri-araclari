# Stil dosyası — Ferraro's Fundamentals of Maxillofacial Surgery, 2nd ed. (Springer 2015) (TR)

## Genel
- Mod: orta mod, orijinal sayfa düzeni, tıbbi çeviri modu. PDF 500 sayfa; PDF sayfa no = basılı sayfa no + 14.
- Bölüm → PDF aralığı (doğrulanan): 1: 17–28 | 2: 29–62 | 3: 63–77 | 4: 78–89 | 5: 90–103 | 6: 104–114 | 7: 115–125 | 8: 126–144 | 9: 145–147 | Kısım II başlık sayfası 148 | 10: 149–158 | 11: 159–175 | 12: 176–180 | 13: 181–190 | 14: 191–196 | 15: 197–200 | 16: 201–214 | 17: 215–227 | 18: 228–238 | 19: 239–250 | 20: 251–259 | 21: 260–269 | 22: 270–285 | 23: 286–300 | 24: 301–313 | 25: 314–320 | Kısım III başlık 321 | 26: 322–328 | 27: 329–365 | 28: 366–378 | 29: 379–387 | 30: 388–412 | 31: 413–421 | 32: 422–435 | 33: 436–446 | 34: 447–469 | Kısım IV 470 | 35: 471–482 | Dizin 483–500 ( eski tahmin: 4: 79–90 | 5: 91–104 | 6: 105–116 | 7: 117–128 | 8: 129–148 | 9: 149–154 | 10: 155–164 | 11: 165–182 | 12: 183–188 | 13: 189–198 | 14: 199–204 | 15: 205–208 | 16: 209–222 | 17: 223–236 | 18: 237–248 | 19: 249–260 | 20: 261–270 | 21: 271–280 | 22: 281–296 | 23: 297–312 | 24: 313–326 | 25: 327–336 | 26: 337–344 | 27: 345–382 | 28: 383–396 | 29: 397–406 | 30: 407–432 | 31: 433–442 | 32: 443–456 | 33: 457–468 | 34: 469–494? (35 basılı 481 → PDF 495? kontrol et: dizin PDF 483'te başlıyor, yani PDF ofseti kitabın sonunda farklı olabilir; her bölümde açılış sayfasını pdftotext ile doğrula).
- Kitapta kısaltma listesi yok; dizin PDF 483–510. Dizinden çıkarılan kısaltmalar aşağıda.
- Üslup: resmi, akademik.
- Düzen: Springer iki sütun (sol 51–292, sağ 303–544 pt), gövde Times 10 pt / satır aralığı 12,5; başlıklar Myriad; şekil altyazıları Myriad-Bold etiket + Times 8,5; şekil etiketleri Helvetica (vektör); gri "Clinical Correlate" kutuları. Her sayfa tek bir Form XObject — layout4.py metni form içinden siler.
- Araçlar: extract4.py / layout4.py / checks4.py / verify4.py (Springer varyantı).

## Kısaltmalar (kaynaktaki gibi kalır; bölümde ilk geçişte Türkçe açılım + kısaltma parantezde)
- CN = kraniyal sinir (ör. "hipoglossal sinir (kraniyal sinir [CN] XII)"; tabloda "V (trigeminal CN)")
- CT = bilgisayarlı tomografi; MRI = manyetik rezonans görüntüleme; CBCT = konik ışınlı bilgisayarlı tomografi
- OAVD = okülo-auriküler-vertebral displazi
- Dizinden: ALT (flep) = anterolateral uyluk; ATLS = İleri Travma Yaşam Desteği; ATN (blok) = aurikülotemporal sinir; BMPs = kemik morfogenetik proteinleri; BRONJ = bisfosfonata bağlı çene osteonekrozu; BSSO = bilateral sagittal split osteotomi; CSF = beyin omurilik sıvısı; CTA = kompozit doku allotransplantasyonu; DBM = demineralize kemik matriksi; DCIA (flep) = derin sirkumfleks iliak arter; DCPB = derin servikal pleksus bloğu; DO = distraksiyon osteogenezi; EMLA = lokal anesteziklerin ötektik karışımı; ETT = endotrakeal tüp; FGFs = fibroblast büyüme faktörleri; IANB = inferior alveolar sinir bloğu; IVO = intraoral vertikal ramus osteotomisi; MCT = medial kantal tendon; NOE = nazo-orbito-etmoid; NHP = doğal baş pozisyonu (dizinde "NPH"); PDGF = trombosit kaynaklı büyüme faktörü; PMO = posterior segmental osteotomi; SARPE = cerrahi destekli hızlı palatal genişletme; SCPB = yüzeyel servikal pleksus bloğu; SPG = sfenopalatin gangliyon; TDO = transport distraksiyon osteogenezi; TMJ = temporomandibular eklem; VEGF = vasküler endotelyal büyüme faktörü; VME = vertikal maksiller fazlalık; VPI = velofaringeal yetmezlik; VTO = (3B) sanal tedavi hedefleri; ZF = zigomatikofrontal; ZMC = zigomatikomaksiller kompleks.
- Şekil içi etiket kısaltmaları (IP, SP, T, UB) aynen; açıklamaları çevrilir ("IP: İnferior paratiroid bezi").
- Roma rakamları (kraniyal sinir numaraları, I–IV) aynen.

## Sayılar ve birimler
- Ondalık virgül (0.04 → 0,04); binlik nokta (1,000 → 1.000). Aralıklarda en dash.
- Yüzde: Türkçe yazım, işaret başta: "(50–60 %)" → "(%50–60)"; "70 %" → "%70".
- Birim dönüştürme yapılmaz (inç, ons aynen: "bir inç", "üç ons").

## Atıflar ve kaynaklar
- Kaynakça girdileri çevrilmez (Times 8,5 kaynak satırları orijinal glifleriyle kalır). Başlık "Bibliography" → "Kaynakça", "References" → "Kaynaklar".
- Yazar satırı, adres/affiliasyon dipnotu, telif satırı aynen.

## Şekil/tablo/başlık kuralları
- "Fig. 1.2" → "Şekil 1.2"; "Table 1.1" → "Tablo 1.1"; "(see Fig. 1.9)" → "(bkz. Şekil 1.9)"; "(see Table 1.1)" → "(bkz. Tablo 1.1)".
- Panel harfleri (<b>a</b>, <b>b</b>) aynen.
- "Clinical Correlate" → "Klinik Bağlantı".
- Sayfa başlığı (tek sayfalarda): "<bölüm no> <Türkçe bölüm adı>"; çift sayfalardaki yazar adları aynen.
- Çok satırlı şekil etiketlerinde satır bölünmesi kaynaktaki gibi korunur; her satır kendi kutusuna, Türkçe söz dizimine uygun bölünerek yazılır.

## Bölüm başlıkları
1 Baş ve Boyun Embriyolojisi
2 Baş ve Boyun Anatomisi
3 Ağız Anatomisi
4 Yüz Estetiği
5 Rejyonel Anestezi
6 Maksillofasiyal Görüntüleme
7 Fiksasyon Teknikleri
8 Kemik Grefti: Fizyoloji ve Teknikler
9 Biyomateryaller
10 Travma Hastasının Klinik Değerlendirmesi
11 Yumuşak Doku Yaralanmalarının Tedavisi
12 Dentoalveolar Kırıklar
13 Mandibula Kırıkları
14 Orta Yüz Kırıkları
15 Nazal Kırıklar
16 Zigoma Kırıkları
17 Orbita Kırıkları
18 Nazo-orbito-etmoid (NOE) Kırıklar
19 Frontal Sinüs Kırıkları
20 Panfasiyal Kırıklar
21 Ateşli Silah Yaralanmaları
22 Mikrovasküler Rekonstrüksiyon
23 Pediatrik Yüz Kırıkları
24 Sekonder Kemik Rekonstrüksiyonu
25 Sekonder Yumuşak Doku Rekonstrüksiyonu
26 Ortognatik Cerrahide Yüz Değerlendirmesi
27 Cerrahi Planlama: 2B'den 3B'ye
28 Ortodonti
29 Genioplasti
30 Maksiller Osteotomiler
31 Mandibular Osteotomiler
32 Diş Çekimleri
33 Maksillofasiyal Ogmentasyon ve Redüksiyon
34 Distraksiyon Osteogenezi
35 Ölçüler, Modeller ve Splintler: Temel Maksillofasiyal Laboratuvar
Ön kısım: Önsöz (PDF 6), İçindekiler (8–10), Kısım I–IV başlık sayfaları (16, 148, 321, 470) çevrildi; künye, katkıda bulunanlar ve dizin (483–500) İngilizce bırakıldı.

## Kaynakta bulunan hatalar
- Bölüm 1: Tablo 1.1 "Malleolus" → Malleus; Şekil 1.8 etiketi "Ectoderum" → Ektoderm; "lingual nerve (CN XII)" → CN V; "superior laryngeal branch of the vagus nerve (CN V)" → CN X (hepsi [kaynakta: …] notuyla).
- Bölüm 2: i014 orta superior alveolar sinir → premolarlar [kaynakta: upper molars]; i021 orta meningeal arter [kaynakta: medial]; i055 maksillanın infratemporal yüzü [kaynakta: mandible]; i063 koronoid çıkıntı [kaynakta: coracoid process]; i141 superior orbital fissür [kaynakta: optic foramen]. Kaynaktaki 43/44 mm farkı, "eight bones", "ten cranial bones" aynen bırakıldı.
- Bölüm 3: i020 arka dişler [kaynakta: anterior teeth]; i029 dentisyon [kaynakta: dentin]; i037 insizal [kaynakta: mucosal]; i061 Sınıf III [kaynakta: class IIII]; i065 noktalı [kaynakta: striped]. Aynen bırakılanlar (kullanıcıya bildirildi): i015/i019/i024 şekil numaraları (3.4↔3.5, 3.7) muhtemelen karışık; i028 Universal numaralamada "(1–18)" ve "19" (1–16, 17 olmalı).
- Bölüm 4: i016 vertikal yüz yüksekliği [kaynakta: vertical facial weight]; i030 nazomental açı [kaynakta: nasomental line]. Aynen: NPH/NHP karışık kullanım; alar taban %70–80 vs Şekil 4.9 %80.
- Bölüm 5: kaynak notu yok; i010 eksik tablo numarası "ilgili tabloya bakınız".
- Bölüm 6: i023 Godfrey Hounsfield [kaynakta: Georges]; i034 CBCT [kaynakta: CTBT]. 2D/3D → 2B/3B.
- Bölüm 7: i032 infraorbital sinir [kaynakta: inferior orbital nerve]. Aynen: i026 "Figs. 7.5…7.8" (7.5 şüpheli).
- Bölüm 8: p140_c5 (Şekil 8.19 üçüncü panel) Sağ [kaynakta: Left]. Aynen: i054 "77 cm²" vs Şekil 8.13 "70 cm²" (hacim için cm²). TGF-β simgesi geri eklendi.
- Bölüm 9: i009 monokalsiyum fosfat monohidrat [kaynakta: monocalcium sulfate]; i013/i018 µm [kaynakta: mm] (basılı kaynakta gerçekten mm). Aynen: i007 "446".
- Bölüm 10: not yok. Aynen: Tablo 10.1 başlığı krikotiroidotomi, metin trakeostomi diyor. ABCDE: Exposure → Soyma (exposure), Disability → Nörolojik durum.
- Bölüm 11: i006 RAPD "pupiller" [kaynakta: papillary]; i027 perikondriyum [kaynakta: periosteum]. "ABCs" → "ABC".
- Bölüm 12: not yok; Şekil 12.1 altyazısı kaynakta boş. Aynen: Sınıf II tanımı i015 ile i026 arasında çelişkili.
- Bölüm 13: i009 daha lateraldeki masseter [kaynakta: more medial]; i043 orta kraniyal fossa [kaynakta: medial]; i052 Kirschner [kaynakta: Kirchner].
- extract4: asılı girintili paragraflar (ilk satır sıfır, diğerleri 12 pt içeride; ör. Bölüm 12 Sınıf I–IV) tek paragraf.
- Bölüm 14: i015 Şekil 14.9 [kaynakta: Fig. 14.8]. Aynen: i008 "pterygomaxillary fossa".
- Bölüm 15: not yok; "topical™" kaynakta bozuk marka adı.
- Bölüm 16: p211_cap1 Gillies [kaynakta: Gilles]. Şekil 16.1 ve 12.1 altyazıları açılış sayfasında sağ sütunda (eskiden yanlışlıkla "keep" sayılıyordu; düzeltildi).
- extract4: (cid:129) madde imi; madde imi hizasındaki paragraf ve kısa madde sonrası paragraf artık ayrı öğe (Bölüm 2, 3, 7, 15 yeniden eşlendi).
- Bölüm 17: i009 inferior orbital fissür [kaynakta: infraorbital fissure]. Aynen: Şekil 17.9 "lateral rectus" (metin inferior rektus diyor); i065 supraorbital foramen/fissür. Şekil 17.4'te üst üste basılmış satır altyazıya eklendi, p217_c25–c31 boş.
- Bölüm 18: not yok. Aynen: i020 inferior duvara 1,0 mm, medial duvara 1,5 mm plak; i022 "4-0 suture wire". Şekil 18.8 "Frankfurt" → Frankfort.
- Bölüm 19: p246_cap2 Şekil 19.7 [kaynakta: Fig. 5.7]; β2-transferrin.
- Bölüm 20: i006 krikotiroidotomi [kaynakta: cricoidotomy]; i012 bilgisayarlı tomografi [kaynakta: computer topography]; i027 apertura piriformis [kaynakta: piriform sinus]. Aynen: "2.0 silk" (muhtemelen 2-0); i039 "deep temporal fascia of the temporal nerve".
- Bölüm 21: i013 krikotiroidotomi [kaynakta: cricothyroidectomy]; i015 PVA [kaynakta: PDA foam]. Aynen: i007 hız iki katı → kinetik enerji "karesi" (fizikte dört kat); i017 yüzdeler toplamı 100 değil; i024 "(63)".
- Bölüm 22: i096 hemostaz [kaynakta: homeostasis]. Aynen: i079 "transversalis muscle".
- extract4: STIX/KozMin/Symbol 10 pt glifler (β, ʼ, ″, “ ”) gövde metninin parçası; STIX-Bold başlık glifi h2. Önceden orijinal yerinde ayrıca çiziliyordu (Bölüm 2, 4, 5, 7, 8, 13, 19 yeniden kuruldu).
- Bölüm 23: i015 CN III [kaynakta: CN II]. Şekil 23.2'nin eğik eksen etiketleri İngilizce kalır (döndürülmüş metin artık çıkarılmıyor). CREF açılmamış.
- Bölüm 24: not yok. Aynen: Şekil 24.2 sol ZMC / sağ orbita çelişkisi; i050 yüklemsiz cümle tamamlandı.
- Bölüm 25: not yok; Şekil 25.3 sağ sütun devamı (kaynakça sayfasında) artık altyazıda.
- Bölüm 26: i027 genetik [kaynakta: genital]. Aynen: Şekil 26.2–26.4 altyazıları resimlerle uyuşmuyor; i021 MRD çelişkisi; i023 "nine subunits" altı ad.
- extract4: kaynakça sayfasında iki sütunlu altyazının sağ sütunu artık altyazı; eğik (döndürülmüş) karakterler çıkarılmaz, orijinal kalır.
- Bölüm 27: i011 Riedel/Ricketts/Sassouni [kaynakta: Reidel/Rickets/Sasouni]; i048 subnazale (Sn) [kaynakta: SN]; p334_cap1 Gonzalez-Ulloa [kaynakta: Gonzalez-Uolla]; p336_cap3 genial tüberkül [kaynakta: Genital tubercule]. Aynen: i045 "Fig. 27.16", i105 "Fig. 27.34" şüpheli; p361 "FH to mand. lower borders"; i075 voksel ifadesi bozuk.
- Bölüm 28: p367_cap1 Proffit [kaynakta: Profitt]; i027 Angle Sınıf II bölüm 2 [kaynakta: Class I]. Aynen: Şekil 28.10 bozuk altyazı.
- Bölüm 29: i004 depressor anguli oris [kaynakta: angularis]. Aynen: mental foramen 14,61 vs 14 mm; i015 overbite (overjet?); i072 "daha önce belirtildiği gibi".
- Bölüm 30: i030 infraorbital foramen [kaynakta: inferior orbital]; p406_cap1 [kaynakta: so as to interference]. Aynen: i011 pterygopalatine fissure; i072 sol taraf; i105 greater palatine vessels.
- Bölüm 31: i028 ortodromik [kaynakta: orthodontic]; göz kırpma refleksi [kaynakta: blind reflex].
- Bölüm 32: i065 mandibular [kaynakta: maxillary]; i116 nörotmezis [kaynakta: neurapraxia]. Aynen: iğne mesafesi 3 cm; madde 8 numarasız.
- Bölüm 33: p446_cap1 Şekil 33.8 [kaynakta: 36.7].
- Bölüm 34: i016 lingula [kaynakta: lingua].
- Bölüm 35: i064/i065 Steinmann [kaynakta: Steinman]. Aynen: i044 50 °C üstünde priz süresi "kısalır".
- extract4: numaralı listede numara 5 pt içeriden başlayabilir (Bölüm 27, 30, 32 yeniden eşlendi). SINGLECOL / ALLCELLS ortam değişkenleri ön kısım için. assemble.py tüm kitabı birleştirir.
- Altyazılardaki "(Example proposed from <kaynak>)" → "(Örnek kaynağı: <kaynak aynen>)"; checks4 bunu atıf değişikliği diye işaretler (yanlış alarm). ".75 %" → "%0,75" ve büyük harfli uyarı sözcükleri (AVOID → KAÇININ) da yanlış alarm.
- Basit yazım hataları (bellow, groves, yolk sack, reminder, potion, Grater horn) Türkçede doğal olarak düzelir; not eklenmez.

## Kullanım günlüğü
- 2026-12-21: Bölüm 8–18 paralel alt ajanlarla (bölüm başına ≈ 110–180k token).
- 2026-12-21: extract4: iki sütuna yayılan altyazıların sağ sütun satırları artık altyazıya ekleniyor (önceden hücre olarak çevriliyordu; Bölüm 4, 7, 8 yeniden kuruldu).
- 2026-12-21: extract4 düzeltmeleri: Myriad-Bold 10,5–11 alt başlıklar artık h3 (önceden hücre sayılıyordu → paragraflar başlık üstünden akıyordu; Bölüm 2–5, 7 yeniden kuruldu). Çerçevesiz girintili bloklar (ör. Bölüm 6 Sonuç) tek paragraf. Bölüm 4'te atlanmış iki paragraf (Malar Çıkıntı, Mandibula) eklendi. Her bölümden sonra öğe bazında TR/EN harf oranı (0,8–1,5) kontrolü yapılmalı.
- 2026-12-21: Bölüm 4 (12 s.) ≈ 117k, Bölüm 5 (14 s.) ≈ 130k token, paralel alt ajanlar. extract4: kenar altyazılarının sağ sınırı artık vektör grafikleri de hesaba katıyor.
- 2026-12-13: Bölüm 3 (15 sayfa) alt ajanla ≈ 150k token.
- 2026-12-13: Bölüm 2 (34 sayfa) tek alt ajanla çevrildi ≈ 260k token.
- 2026-12-13: oturum başı %0–25 (haftalık bildirilmedi); Bölüm 1 (12 sayfa) ana oturumda çevrildi; Springer betikleri (extract4/layout4) bu oturumda yazıldı.
