# Stil dosyası — Auricular Reconstruction (Firmin, Dusseldorp, Marchac; Thieme 2017) (TR)

## Genel
- Orta mod, orijinal sayfa düzeni, tıbbi çeviri modu. PDF 465 sayfa (calibre ile yeniden akıtılmış e-kitap, tek sütun). Sayfa numaraları PDF görüntüleyicisine göredir; dizin basılı sayfa numaralarını kullanır.
- Bölümler: 1 = s. 22–46; 2 = 47–86; 3 = 87–124; Kısım II s. 125; 4 = 126–181; 5 = 182–223; 6 = 224–247; 7 = 248–266; Kısım III s. 267; 8 = 268–289; 9 = 290–318; 10 = 319–341; Kısım IV s. 342; 11 = 343–353; 12 = 354–367; 13 = 368–379; Kısım V s. 380; 14 = 383–395; 15 = 396–410; Kısım VI s. 411; 16 = 412–428; 17 = 429–438; Ek 439–440; Dizin 441–465.
- s. 1–8 (kapak, e-kitap etkinleştirme, künye) çevrilmedi.
- Üslup: resmi, akademik; yazarın birinci çoğul sesi korunur.

## Araçlar
- calibre_extract.py → layout.json + source.md; çeviri tr.txt (`<<id>> metin`); calibre_build.py → PDF; calibre_check.py → denetim.
- Etiketler: `<b> <i> <a>` (mavi bağlantı) `<r>` (düz) `<br/>`. "Fig. x" ve "Video" satırları otomatik.
- Şekil içi etiketler: `<<p59_L1>>` veya kutu vererek `<<p59_L1@x0,y0,x1,y1>>`; satırlar " / " ile, sola hizalama "^" ile, renkli zemin "~r,g,b~" önekiyle, yalnız silme "-" ile; `~a~` zemin rengini otomatik alır; OCR'nin kaçırdığı etiket için yeni numara (L20+) ve kutu.

## Kısaltmalar (kitapta kısaltma listesi yok; bölümlerden toplandı; kaynaktaki gibi kalır)
- CT = bilgisayarlı tomografi; ENT = kulak burun boğaz; STA = yüzeyel temporal arter; TPF = temporoparietal fasya
- PI, PII, PIII = projeksiyon parçası I, II, III. Çatı tipleri "TİP I/II/III" (büyük harf), deri yaklaşımı "tip 1/2/3a/3b", ikinci aşama tekniği "tip A/B/C/D".

- HFM = hemifasiyal mikrozomi; TCF = Treacher Collins–Franceschetti; OMENS = sınıflandırma adı; SMAS = yüzeyel muskuloaponörotik sistem; Baha = marka adı (kemiğe sabitlenen işitme cihazı)

## Kurallar
- Fig. 1-1 → Şekil 1-1; (see Chapter 4) → (bkz. Bölüm 4); COMMANDMENT 7 → EMİR 7 (metni her yerde aynı); Pearl → İpucu; PART → KISIM; stage I → I. aşama.
- Ondalık virgül; sayı ile birim arasında bölünmez boşluk. Önemli terimin İngilizcesi her bölümde ilk geçişte parantezde.
- framework = çatı; sculpt = yontmak; carve = oymak; elevate = eleve etmek; harvest = almak; remnant = kalıntı; setback = geriye alma; Oriental = Doğu.

## On Emir (tekrar eden metinler, aynen kullanılır)
- 1: Bir auriküler defekt analiz edilirken ilk adım her zaman normal kulağın bir modelini yapmak ve bunu etkilenen tarafta ideal konuma yerleştirmektir.
- 6, 7, 9, 10 ve diğerleri: Bölüm 1 çevirisindeki (s. 23–24) biçimiyle.

## Kaynak hataları
- s. 75 (Şekil 2-26): PII "behind the antitragus" → antiheliks [kaynakta: antitragus]. s. 99: "scapel" → harmonik bistüri.
- s. 134: "HMF" → HFM. s. 147: "TCOf1" → TCOF1. s. 195 (Şekil 5-13): "TYPE I, PII, PII" → PI, PII.
- Düzeltilmeyen (Kısım II): s. 179 (Şekil 4-58) "type x", "TYPE X", "type A, B, C, and D"; s. 191 saçlı deri ve temporal fasyanın "removed" olması; s. 222 kafa bantlı cihaz için "Percutaneous"; s. 231 (Şekil 6-7) antitragus korunmuşken "TYPE I".
- Düzeltilmeyen, kullanıcıya bildirilen: s. 79 (Şekil 2-30) ossifiye kıkırdak "2-year-old patient".
- Bölüm 8–17'de düzeltilen: s. 298 "route" → heliks kökü (root); s. 381 "Part IV" → Kısım VI; s. 393 "Chapter 12" → Bölüm 16; s. 421 "helix" → antiheliks kuyruğu.
- Düzeltilmeyen (Bölüm 8–17): s. 278 (Şekil 8-9) antitragus altındaki parça "PII" (PIII beklenir); s. 284 protez için "Chapter 6" (Bölüm 10 beklenir); s. 332 madde 10 delme "speed" Ncm ile; s. 342 konjenital eksiklikler "Part III" (Kısım V beklenir); s. 354 konkal başlık altında "costal cartilage" cümlesi.
- Belirsiz terimler: pillar = dayanak çubuğu; unfolded helix = açılmış heliks; lifeboat procedure = kurtarma işlemi; anterior scoring = anterior çizme; overset-back ears = aşırı geriye alınmış kulaklar; constricted ear = konstrikte kulak; skin tag = deri takısı; fighting = mücadele.

## Dizin
- Türkçe alfabe sırasıyla yeniden dizildi; sayfa numaraları PDF görüntüleyicideki numaralara çevrildi (basılı numara e-kitapta yok).

## Kullanım günlüğü
- 2026-12-29: başlangıç oturum %0–25, haftalık %0–25; ön bölümler + Bölüm 1–3 (PDF s. 9–124) ana oturumda çevrildi, alt ajan yok. Sonraki: Kısım II ve Bölüm 4 (PDF s. 125'ten).
- 2026-12-30: başlangıç oturum %0–25, haftalık %0–25; Kısım II, Bölüm 4–7 (PDF s. 125–266) ana oturumda çevrildi, alt ajan yok. Sonraki: Kısım III ve Bölüm 8 (PDF s. 267'den).
- 2026-12-30 (2. oturum): başlangıç oturum %0–25, haftalık %0–25; Bölüm 8–17, Ek ve Dizin (PDF s. 267–465) ana oturumda çevrildi, alt ajan yok. Kitap tamamlandı.
