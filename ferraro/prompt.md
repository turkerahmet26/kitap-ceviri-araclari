# Çeviri görevi — Ferraro's Fundamentals of Maxillofacial Surgery (İngilizce → Türkçe, tıbbi)

Kaynak: `<bölüm>/source.md`. Her blok `<<id>> ...` biçiminde. Çıktı: `<bölüm>/tr.json` — kaynaktaki HER id için bir giriş (eksik id bırakma, yeni id ekleme).
- Gövde öğeleri `<<iNNN>> [tür] metin` → `"iNNN": "Türkçe metin"` (tür etiketini [p]/[li]/[h2]/[h3]/[h4] yazma; HER ÖĞE AYRI çevrilir, içerik bir öğeden diğerine kaydırılmaz ya da atlanmaz — uzun öğelerde sonunda İngilizce ile Türkçe cümle sayısını karşılaştır; numaralı liste numaraları kaynakta zaten ayrılmıştır, ekleme).
- Altyazılar `<<pN_capK>> **Fig. 2.1** | metin` → `"pN_capK": ["Şekil 2.1", "Türkçe metin"]` ("Table" → "Tablo").
- Hücreler/şekil etiketleri `<<pN_cK>> metin` → `"pN_cK": "Türkçe"`. Çok satırlı etiketler satır satır ayrı hücrelerdir: Türkçeyi aynı satır sayısına doğal biçimde böl, her parça kendi hücresine. Yalnızca kısaltma/harf/sayı olan hücreleri aynen bırak. Hücre çevirilerini kısa tut (kutuya sığmalı).
- Sayfa başlıkları `<<pN_rh>>` → "<bölüm no> <Türkçe bölüm adı>"; bölüm başlığı `<<pN_h1>>`.
- Etiketler: `<i>…</i>`, `<b>…</b>`, `<sup>…</sup>`, `<sub>…</sub>` kaynaktaki sayıda ve aynı içerikle (sup/sub içeriği değişmez) korunur; italik terimi Türkçe karşılığında italik tut.
- JSON'u büyük bölümlerde parça parça yaz (ör. `tr_a.json`, `tr_b.json` …) ve sonunda python ile tek `tr.json`'da birleştir; geçerli JSON olduğunu `python3 -c "import json;json.load(open(...))"` ile doğrula.

## Kurallar
1. Türk tıp fakülteleri ve hakemli dergilerde kullanılan güncel standart Türkçe tıp terimlerini kullan (Terminologia Anatomica'ya uygun Türkçe anatomi adları; klinisyenlerin kullandığı yerleşik biçim, ör. "fasiyal sinir", "parotis bezi", "mandibula", "orbita"). Sözcük sözcük çeviri ya da halk dili yok.
2. Önemli bir teknik terim bölümde ilk geçtiğinde Türkçeden sonra İngilizce özgün terimi parantezde ver, ör. "pterigopalatin fossa (pterygopalatine fossa)"; sonra tekrarlama. Yeni, uydurulmuş ya da emin olmadığın terimlerde her zaman İngilizceyi parantezde ver ve bunları sonda listele.
3. Kısaltmalar kaynaktaki gibi kalır (CN, SMAS, CT, TMJ, MRI…); Türkçe kısaltma ÜRETME. Bölümde ilk kullanımda Türkçe açılım + parantezde kısaltma: "yüzeyel muskuloaponörotik sistem (SMAS)"; sonra yalnız kısaltma, ek kesme işaretiyle ("SMAS'ın").
4. Sayılar/değerler aynen korunur: ondalık virgül (1.7 cm → 1,7 cm), binlik nokta (1,000 → 1.000), yüzde Türkçe yazımla (50 % → %50). Rakam ekleme/çıkarma/yuvarlama yok; birim dönüştürme yok. Roma rakamları aynen.
5. Klinik anlam aynen: olumsuzluklar, "may/should/must", "contraindicated" yumuşatılmaz/güçlendirilmez. Kaynakta olmayan açıklama ekleme. Cümle, altyazı, hücre atlama.
6. Kaynak hataları: bağlamdan açıkça anlaşılan hata (yanlış şekil numarası, sinir numarası çelişkisi, yanlış yazılmış terim) → düzeltilmiş biçim + hemen arkasına `[kaynakta: <özgün biçim>]`. Emin değilsen kaynaktaki gibi çevir, not ekleme. Doz/sayıları asla kendi yargınla değiştirme. Basit İngilizce yazım hataları (Türkçede doğal olarak kaybolan) için not gerekmez.
7. Kaynakça girdileri source.md'de yoktur (orijinal kalır); yalnızca başlık: "References" → "Kaynaklar", "Bibliography" → "Kaynakça".
8. Biçimsel ifadeler: "(see Fig. 2.3)" → "(bkz. Şekil 2.3)"; "Figs. 2.1 and 2.2" → "Şekil 2.1 ve 2.2"; "Table" → "Tablo"; "et al." → "ve ark."; "Operating Notes"/"Operative Notes" → "Ameliyat Notları"; "Clinical Correlate" → "Klinik Bağlantı". Üslup resmi ve akademik; anlaşılır, akıcı Türkçe.
9. Kitap sözlüğü `Ferraro_sozluk.json` ve stil dosyası `Ferraro_stil.md` bağlayıcıdır: sözlükteki terimleri aynen kullan.

## Bitirince
`python3 checks4.py <bölüm>/layout.json <bölüm>/tr.json Ferraro_sozluk.json` çalıştır; her PROBLEM'i düzelt (yalnızca italik sayısı farkı kabul edilebilir). Yanıt olarak yalnızca şunları ver: kısa bir "bitti" notu, eklediğin `[kaynakta: …]` notlarının listesi, emin olmadığın terimler (İngilizce → Türkçe) ve sözlüğe eklenmesi gereken yeni önemli terimlerin listesi (İngilizce → Türkçe, en fazla 80).
