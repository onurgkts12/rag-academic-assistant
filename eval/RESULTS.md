# Ölçüm sonuçları

Her satır aynı test setiyle ölçülür. Yeni bir deneme yapıldığında eski satır silinmez, altına eklenir.

## Arama isabeti

**Ne ölçülüyor?** Sorunun cevabını içeren alıntıların, modele verilen metin parçalarında bulunup bulunmadığı. Üretilen cevabın doğruluğu değildir.
Aynı bilgi başka bir belgede farklı cümleyle geçiyorsa "bulunamadı" sayılır; gerçek isabet biraz daha yüksek olabilir.

**Test seti:** 106 soru; ölçüme cevabı belgelerde olan 88 soru girer, 18 cevapsız soru girmez.

| Tarih | Yöntem | Parça sayısı | Bütün alıntılar bulundu | En az biri bulundu |
|---|---|---|---|---|
| 28.12.2026 | **Başlangıç:** vektör arama (bge-m3, 1600 karakter), güncellik + dil + yıl sıralaması | 6 | 56/88 (%64) | 63/88 (%72) |
| 28.12.2026 | Aynı yöntem | 15 | 68/88 (%77) | 77/88 (%88) |
| 28.12.2026 | **Hibrit arama:** vektör + kelime (BM25, ağırlık 0,15) | 6 | **68/88 (%77)** | 75/88 (%85) |
| 28.12.2026 | Hibrit + reranking (bge-reranker-v2-m3, ilk 30 aday, yalnızca reranker puanı) | 6 | 67/88 (%76) | 77/88 (%88) |
| 28.12.2026 | Hibrit + reranking (ilk 20 aday, hibrit puanı + 0,4 × reranker; 15 ayarın en iyisi) | 6 | 69/88 (%78) | 79/88 (%90) |
| 28.12.2026 | Hibrit, aynı belgeden en fazla **4** parça (önce 3) | 6 | **71/88 (%81)** | 77/88 (%88) |
| 28.12.2026 | Hibrit, aynı belgeden en fazla 4 parça | 10 | 72/88 (%82) | 80/88 (%91) |
| 28.12.2026 | Hibrit, aynı belgeden en fazla 4 parça | 15 | 76/88 (%86) | 84/88 (%95) |
| 28.12.2026 | Hibrit, belge başına 4 parça, **düzey ve birim önceliği** (lisansüstü 0,05, birim 0,08) | 6 | **74/88 (%84)** | 81/88 (%92) |

Başlangıç ölçümünün soru türüne göre dağılımı (6 parça):

| Tür | Soru | Bütün alıntılar | En az biri |
|---|---|---|---|
| Doğrudan | 44 | 33 (%75) | 33 (%75) |
| Çok parçalı | 25 | 12 (%48) | 16 (%64) |
| Yorum | 15 | 11 (%73) | 12 (%80) |
| Güncellik | 4 | 0 (%0) | 2 (%50) |

Hibrit aramada dağılım (6 parça): doğrudan 40/44 (%91), çok parçalı 14/25 (%56), yorum 12/15 (%80), güncellik 2/4 (%50).
13 soru düzeldi, 1 soru (s064) geriledi. Kelime ağırlığı 0,10-0,20 arasında sonuç değişmedi. Ağırlık bu test setinde seçildiği için
yeni sorularda kazanç bir miktar düşük çıkabilir.

**Reranking kullanılmadı:** En iyi ayar yalnızca 1 soru kazandırdı (2 düzeldi, 1 geriledi). Buna karşılık 30 adayı puanlamak işlemcide
soru başına ortanca 15,7 saniye sürdü. Gereken metin ilk 30 adayda bile 88 sorunun 77'sinde tam olarak bulunuyor.

Koşullar: dizinde 12.943 parça vardı, ders kataloglarının yalnızca küçük bir bölümü ekliydi. Katalogların tamamı eklenince başlangıç ölçümü de yenilenmelidir; sayılar ancak aynı dizin üzerinde karşılaştırılabilir.

Tekrar ölçmek için: `python eval/retrieval.py --limit 6`

### Bütün ders katalogları eklendikten sonra (28.12.2026)

Dizin 12.943'ten 24.603 parçaya çıktı (142 program). 6 parça, aynı 88 soru:

| Durum | Bütün alıntılar bulundu | En az biri bulundu |
|---|---|---|
| Kataloglardan önce | 74 (%84) | 81 (%92) |
| Kataloglar eklendi | 73 (%83) | 79 (%90) |
| + bölüm adı kuralı (son hali) | **73 (%83)** | **80 (%91)** |

Son halin dağılımı: doğrudan 42/44 (%95), çok parçalı 16/25 (%64), yorum 13/15 (%87), güncellik 2/4 (%50).
Bölüm adı kuralı: soruda bölüm adı geçiyorsa başka bölümlerin dersleri geriye alınır. Kuraldan önce "Bilgisayar Mühendisliğinde bitirme projesi"
sorusunda ilk altı sonucun hepsi başka bölümlerin dersiydi. Test setinde bölüm adı geçen soru az olduğu için kazanç toplam sayıya yansımadı.

### Chunking: yapısal ve sabit boyutlu bölme (30.12.2026, geliştirme seti)

Yalnızca belgelerin bölünme yöntemi değişti; ders katalogları, bge-m3, kelime ağırlığı ve sıralama kuralları aynı. Parça sayıları, modele yaklaşık eşit uzunlukta metin (11.000-11.700 karakter) gidecek biçimde seçildi.

| Yöntem | Dizindeki parça | Modele verilen | Ort. karakter | Bütün alıntılar (88) | En az biri | Alıntı recall | MRR |
|---|---|---|---|---|---|---|---|
| **Yapısal (madde ve bölüm), en çok 1.600 karakter: mevcut** | 24.633 | 10 | 11.362 | **77 (%88)** | 83 | 0,911 | 0,737 |
| Sabit 1.070 (~256 token), örtüşme 135 | 27.005 | 12 | 11.563 | 74 (%84) | 81 | 0,883 | 0,665 |
| Aynısı, belge başına en çok 8 parça | 27.005 | 12 | 11.587 | 76 (%86) | 82 | 0,900 | 0,666 |
| Sabit 2.140 (~512 token), örtüşme 270 | 22.067 | 7 | 11.579 | 64 (%73) | 74 | 0,786 | 0,654 |
| Sabit 2.140, örtüşmesiz | 21.892 | 7 | 11.685 | 66 (%75) | 78 | 0,820 | 0,681 |
| Sabit 4.280 (~1024 token), örtüşme 540 | 19.916 | 4 | 11.293 | 58 (%66) | 67 | 0,710 | 0,623 |

Diğer yöntemlerde belge başına en çok 4 parça alınıyor. MRR: gereken alıntılardan herhangi birini içeren ilk parçanın sırası.

- Eşit metinde parça büyüdükçe isabet düşüyor: 1.070, 2.140 ve 4.280 karakterde 74, 64 ve 58.
- Örtüşme 2.140 karakterde kazandırmadı (64'e karşı örtüşmesiz 66).
- Küçük sabit parçalar toplamda yapısal bölmeye yakın; 2-3 soruluk fark kanıt sayılmaz. MRR'de yapısal bölme önde.

**Karar:** Hiçbir yöntem mevcut dizini 3 soru geçmedi, önceden yazılan kurala göre yapısal bölme kaldı ve cevaplar ayrıca ölçülmedi.
Sınırlar: Bu, arama isabetidir; cevap doğruluğu değildir. Sıralama kuralları mevcut dizinle ayarlandığı için sonuç onun lehine olabilir. Alıntı iki parçaya bölünürse bulunamadı sayılır.
Tekrar: `python scripts/build_index.py --fixed 2140 --overlap 270`, `python eval/retrieval.py --collection bge-m3_fixed-2140-270 --limit 7`

### Embedding modelleri (30.12.2026, geliştirme seti)

Aynı 24.633 parça, yalnızca embedding modeli farklı. 10 parça, 88 soru; hücrelerde bütün alıntıların bulunduğu soru sayısı ve MRR.

| Model | Yalnızca vektör, cezasız | Hibrit, cezasız | Hibrit + sıralama kuralları (mevcut ayar) |
|---|---|---|---|
| **bge-m3 (mevcut)** | 54 (0,512) | 72 (0,666) | **77** (0,737) |
| snowflake-arctic-embed2 | **71** (0,692) | 74 (0,708) | 74 (**0,762**) |
| qwen3-embedding:0.6b | 60 (0,587) | 69 (0,680) | 70 (0,729) |

- Tek başına arctic2 belirgin biçimde daha iyi. Kelime araması ve sıralama kuralları bge-m3'ün açığını kapatıyor.
- Kelime ağırlığı 0,05-0,30 arasında yeniden denendi: bge-m3 72-77, arctic2 72-74. Sonuç ağırlık seçiminden kaynaklanmıyor.

**Karar:** Mevcut ayarda bge-m3'ü 3 soru geçen model olmadı; önceden yazılan kurala göre bge-m3 kaldı ve cevaplar ayrıca ölçülmedi.
Sınırlar: Sıralama cezaları bge-m3 ile bu sette ayarlandı, arctic2 için ayarlanmadı. 77 ile 74 arasındaki fark kanıt sayılmaz. qwen3-embedding'in yalnızca en küçük boyu denendi.
Tekrar: `python scripts/build_index.py --embedding arctic2`, `python eval/retrieval.py --collection arctic2_structure-1600 --limit 10`

## Cevap doğruluğu

Bütün test setiyle henüz ölçülmedi.

### Ön deneme: modele 6 mı, 15 parça mı verilmeli? (28.12.2026)

18 soru, qwen3:8b. Sorular rastgele değildir: 6'sı 15 parçada araması düzelenlerden, 8'i zaten doğru bulunanlardan, 4'ü cevapsızlardan seçildi.
Bu yüzden oranlar sistemin genel başarısı olarak kullanılamaz. Cevaplar beklenen cevapla elle karşılaştırıldı. Belge başına sınır bu denemede 3'tü.

| Parça | Doğru | Kısmen doğru veya karışık | Yanlış | Ortanca süre | En uzun süre |
|---|---|---|---|---|---|
| 6 | 13 | 2 (s016, s098) | 3 (s026, s041, s062) | 29 sn | 45 sn |
| 15 | 13 | 3 (s032, s036, s062) | 2 (s016, s041) | 47 sn | 138 sn |

**Karar: 6 parça.** 15 parça bazı eksikleri tamamladı (s026, s098), ama fazla metin modeli karıştırdı: çift anadal için yanlış yarıyıl yazdı (s016),
eski takvimin tarihini de ekledi (s036), D notunun ortalamaya katılmadığını söyledi (s032). Süre de belirgin uzadı.

### Bütün test seti: RAG ve düz LLM (29.12.2026, taslak)

Aynı model (qwen3:8b), aynı 106 soru. Tek fark, RAG'de modele 6 belge parçası verilmesi. Puanlar cevaplar tek tek okunarak verildi;
**proje sahibi henüz onaylamadı.** Gerekçeler: `eval/answer_grades.json`, özet: `python eval/score_answers.py`.
Test setinin 86 sorusu da henüz onaylanmadı; beklenen cevaplar kaynaklarıyla karşılaştırıldı, s028 ve s029 için karar bekleniyor.

Cevabı belgelerde olan 88 soru:

| | RAG | Düz LLM |
|---|---|---|
| Doğru | **60 (%68)** | 8 (%9) |
| Kısmen doğru | 21 (%24) | 23 (%26) |
| Yanlış | 7 (%8) | 39 (%44) |
| Bilgi vermedi | 0 | 18 (%20) |
| Soruyla ilgili en az bir yanlış bilgi | **24 (%27)** | 55 (%62) |

Cevabı belgelerde olmayan 18 soruda ikisi de 15 kez bilginin olmadığını doğru söyledi.
Ortanca süre (106 soru): RAG 18 sn, düz LLM 11 sn. En uzun: 75 sn ve 36 sn.

RAG, soru türüne göre tam doğru: doğrudan 38/44 (%86), çok parçalı 9/25 (%36), yorum 10/15 (%67), güncellik 3/4.

**Arama ile cevap ilişkisi:** Gereken alıntıların hepsi bulunduğunda 73 sorunun 56'sı (%77), bir kısmı eksik kaldığında 15 sorunun 4'ü (%27) tam doğru.

**Beklenen kaynağı gösterme:** 88 sorunun 69'unda (%78) beklenen belge ve maddelerin hepsi, 79'unda (%90) en az biri kaynaklar arasında.
Aynı bilgiyi içeren başka bir belge gösterildiğinde eşleşmediği için bu bir alt sınırdır; cümle-kaynak uyumu ayrıca ölçülmedi.

### Hataların kaynağı: arama mı, cevap üretme mi? (29.12.2026, taslak)

Tam doğru olmayan 28 cevabın 17'sinde gereken alıntıların hepsi modele verilen 6 parçadaydı; 11'inde arama en az birini getirmedi.
Bu 17 soru, aynı modele **yalnızca gereken parça** verilerek yeniden soruldu: 14'ü doğru, 3'ü (s016, s059, s061) kısmen doğru.

Bu bir üst sınır denemesidir, sistemin başarısı değildir: doğru parça test setinden bilinerek seçildi ve yalnızca hatalı sorular denendi.
14 sorunun hepsi gerçek sistemde de düzelseydi sonuç 60/88'den 74/88'e (%84) çıkardı.

### Deneme: cevaptan önce parça seçtirmek (29.12.2026, taslak)

15 aday parçadan en fazla 4'ü aynı modele seçtirildi, cevap yalnızca bunlardan yazıldı (`python eval/answers.py --select`). Diğer her şey aynı.

| Cevabı olan 88 soru | 6 parça (mevcut) | Seçimli |
|---|---|---|
| Doğru | 60 (%68) | 61 (%69) |
| Kısmen doğru | 21 | 18 |
| Yanlış | 7 | 7 |
| Bilgi vermedi | 0 | 2 |
| En az bir yanlış bilgi | 24 (%27) | 22 (%25) |
| Gereken alıntıların hepsi modele ulaştı | 73 | 66 |

Cevabı olmayan 18 soruda doğru: 15'ten 17'ye. Ortanca süre (106 soru): 18'den 21 saniyeye.
11 soru düzeldi, 10 soru bozuldu. Bozulan 10 sorunun 6'sında seçim adımı gereken metni elemişti (s009, s035, s042, s055, s064, s102).

**Karar: varsayılan olarak kapalı.** Kazanç 1 soru, gürültü düzeyinde. İlk 54 soruluk ara ölçümden yapılan %74 tahmini tutmadı: o grupta hatalı sorular fazlaydı.

### Deneme: küçük parçalar ve daha fazla metin (29.12.2026, taslak)

Küçük parçalı dizinde (`bge-m3_clause-500`, 26.282 parça) maddeler fıkra ve bentlere, takvimler kısa satır gruplarına bölündü.
Kontrol olarak mevcut dizin, yaklaşık aynı uzunlukta metin verecek biçimde 10 parçayla da çalıştırıldı.

Arama (88 soru, bütün alıntıları bulunan):

| Dizin | Parça | Ortalama metin | Tam bulunan |
|---|---|---|---|
| Mevcut | 6 | 6.827 karakter | 73 |
| Mevcut | 8 | 9.234 | 74 |
| Mevcut | 10 | 11.565 | 76 |
| Mevcut | 12 | 13.837 | 77 |
| Küçük parçalı | 6 | 5.375 | 68 |
| Küçük parçalı | 8 | 7.423 | 69 |
| Küçük parçalı | 12 | 11.589 | 74 |

Cevaplar:

| Cevabı olan 88 soru | Mevcut, 6 parça | Küçük parçalı, 12 | Mevcut, 10 parça |
|---|---|---|---|
| Doğru | 60 (%68) | 68 (%77) | **69 (%78)** |
| Kısmen doğru | 21 | 14 | 17 |
| Yanlış | 7 | 6 | 2 |
| En az bir yanlış bilgi | 24 (%27) | 19 (%22) | 15 (%17) |
| 6 parçaya göre düzelen / bozulan | - | 16 / 8 | 12 / 3 |
| Cevabı olmayan 18 soruda doğru | 15 | 16 | 15 |
| Ortanca süre (106 soru) | 18 sn | 22 sn | 23 sn |

6 parçadan 10 parçaya geçişte işaret testi p = 0,035; küçük parçalı dizinde p = 0,15. Birden çok ayar denendiği için p değeri kesin kanıt sayılmaz.

**Karar: mevcut dizin, 10 parça.** Kazancın kaynağı parça boyutu değil, modele verilen metnin artması: aynı uzunlukta metinde iki dizin eşit (69 ve 68).
Sınırlar: puanlar tek kişi tarafından ve hangi ayar olduğu bilinerek verildi, henüz onaylanmadı. Parça sayısı aynı test setine bakılarak seçildi, ayrı bir final setiyle doğrulanmalı.

### Final seti: ayarda kullanılmamış 36 soru (29.12.2026, taslak)

Sorular ölçümden önce onaylandı, iki sistem birer kez çalıştırıldı. Ayar: mevcut dizin, 10 parça, `qwen3:8b`.

| Cevabı olan 30 soru | RAG | Düz LLM |
|---|---|---|
| Doğru | **18 (%60)** | 0 |
| Kısmen doğru | 9 | 7 |
| Yanlış | 3 | 17 |
| Bilgi vermedi | 0 | 6 |
| En az bir yanlış bilgi | 11 (%37) | 22 (%73) |
| Cevabı olmayan 6 soruda doğru | 6 | 5 |
| Ortanca süre (36 soru) | 20 sn | 11 sn |

| RAG, soru türü | Doğru |
|---|---|
| Doğrudan | 12/14 |
| Çok parçalı | 5/9 |
| Yorum | 1/5 |
| Güncellik | 0/2 |

Geliştirme setinde aynı ayar %78 doğru vermişti. %60'ın %95 güven aralığı %42-75. İki set arasındaki fark için Fisher testi p = 0,06: gerçek bir düşüş olabilir, bu kadar soruyla kesinleşmiyor.
Bütün alıntılar 30 sorunun 25'inde modele ulaştı. 12 kusurlu cevabın 8'inde gereken metin modelin önündeydi.
Sınırlar: puanlar tek kişi tarafından, hangi sistem olduğu bilinerek verildi ve henüz onaylanmadı. Soruları yazan, sistemin hatalarını biliyordu. f019'da belgeler çelişiyor: yönetmelik tez izleme komitesini üç, Tez Kılavuzu 2026 dört kişi gösteriyor; beklenen cevapta yönetmelik esas alındı.

### Kapsam etiketi düzeltmesi ve kısa cevap kuralı (29.12.2026, geliştirme seti, taslak)

| Cevabı olan 88 soru | Önceki, 10 parça | Kapsam düzeltmesi | Kapsam düzeltmesi + kısa cevap |
|---|---|---|---|
| Doğru | 69 (%78) | **71 (%81)** | 71 (%81) |
| Kısmen doğru | 17 | 15 | 14 |
| Yanlış | 2 | 2 | 3 |
| En az bir yanlış bilgi | 15 | 14 | 12 |
| Bir önceki sütuna göre düzelen / bozulan | - | 3 / 1 | 8 / 8 |
| Cevabı olmayan 18 soruda doğru | 15 | 16 | 16 |

Kapsam düzeltmesinde yalnızca modele giden metni değişen 14 soru yeniden çalıştırıldı, diğerlerinin cevabı ve puanı aynı alındı. Aramada bütün alıntıların bulunduğu soru sayısı değişmedi (76/88).
Kısa cevap kuralında ortanca uzunluk 354'ten 231 karaktere, süre 23 saniyeden 19 saniyeye indi.
İşaret testi: kapsam düzeltmesi p = 0,63, kısa cevap p = 1. İki fark da bu kadar soruyla kanıtlanmış sayılmaz.

**Karar:** Kapsam düzeltmesi kalıyor, çünkü etiket belgeye göre yanlıştı. Kısa cevap kuralı kapalı kalıyor, doğru sayısını artırmadı.
Sınırlar: puanlar tek kişi tarafından, hangi ayar olduğu bilinerek verildi ve onaylanmadı.

### Eski sürüm ve takvim düzeltmeleri (29.12.2026, geliştirme seti, taslak)

Üç düzeltme birlikte: yerine yenisi gelen belgeler gösterilmiyor, "Önemli Tarihler" sayfası 2025-2026 olarak etiketlendi, takvim parçalarında dönem ve düzey yazıyor.

| Cevabı olan 88 soru | Kapsam düzeltmesi | Üç düzeltmeyle |
|---|---|---|
| Doğru | 71 (%81) | 71 (%81) |
| Kısmen doğru | 15 | 16 |
| Yanlış | 2 | 1 |
| En az bir yanlış bilgi | 14 | 14 |
| Cevabı olmayan 18 soruda doğru | 16 | 16 |
| Bütün alıntılar modele ulaştı | 76 | 77 |

Doğruya dönen: s030, s077. Doğruyken bozulan: s056, s079. s024 yanlıştan kısmen doğruya çıktı.
Yalnızca modele giden metni değişen sorular yeniden çalıştırıldı. s056, s077 ve s079 tarih sorusu değil; modele giden metin biraz değişince cevap da değişiyor.
Sınırlar: puanlar tek kişi tarafından, hangi ayar olduğu bilinerek verildi ve onaylanmadı.

### İkinci final seti: düzeltmelerden önce, sonra ve belgesiz (29.12.2026, taslak)

Hiç kullanılmamış 40 soru, ölçümden önce onaylandı ve commit edildi (`eval/final_set_2.json`). Üç sistem soruları birer kez cevapladı, hepsinde `qwen3:8b`. Puanlar sistem adı gizlenerek ve cevap sırası karıştırılarak verildi, adlar açıldıktan sonra değiştirilmedi (`eval/final_grades_2.json`).

- **Önceki sürüm:** `9b1c516`; 6 parça, eski kapsam etiketi, eski takvim dizini (ayrı koleksiyon)
- **Şimdiki sürüm:** 10 parça, kapsam, eski sürüm ve takvim düzeltmeleri

| Cevabı olan 33 soru | Önceki sürüm | Şimdiki sürüm | Düz LLM |
|---|---|---|---|
| Doğru | 26 (%79) | 23 (%70) | 0 |
| Kısmen doğru | 3 | 7 | 9 |
| Yanlış | 4 | 3 | 18 |
| Bilgi vermedi | 0 | 0 | 6 |
| En az bir yanlış bilgi | 7 (%21) | 10 (%30) | 23 (%70) |
| Doğru oranının %95 güven aralığı | %62-89 | %53-83 | %0-10 |
| Bütün alıntılar modele ulaştı | 26 | 27 | - |
| Cevabı olmayan 7 soruda doğru | 7 | 6 | 3 |
| Ortanca / en uzun süre (40 soru) | 18,5 / 271 sn | 21 / 74 sn | 13 / 22 sn |

**RAG ile düz LLM:** 23 soruda yalnızca RAG doğru, tersi hiç yok (işaret testi p < 0,001).
**Düzeltmelerin etkisi doğrulanmadı:** g007 ve g018 düzeldi; g015, g023, g026, g029 ve g032 bozuldu (p = 0,45). Fark rastlantı olabilir; iyileşme de kötüleşme de kanıtlanmış sayılmaz. Birden çok değişiklik birlikte ölçüldüğü için hangisinin etkili olduğu bu tablodan çıkmaz.
Şimdiki sürümün 10 kusurlu cevabının 7'sinde bütün alıntılar modelin önündeydi (g006, g015, g023, g028, g029, g032, g033).
Sınırlar: puanlar tek kişi tarafından verildi ve onaylanmadı. Düz LLM kaynak göstermediği için gizlemeye rağmen tanınabiliyordu. g029'da önceki sürümün içeriği doğru, ama cevap Türkçe soruya İngilizce geldi; doğru sayıldı. "Önemli Tarihler" sayfasının önceki güncellik etiketi, kayıtlardaki değerle elle geri kuruldu.

### 6 ve 10 parça, bütün düzeltmeler açıkken (29.12.2026, geliştirme seti, taslak)

106 soru 6 parçayla yeniden cevaplandı; 10 parçalı cevaplar önceki ölçümden alındı (metni değişen sorularda en son cevap). İki cevap ayar adı gizlenip karıştırılarak puanlandı, adlar açıldıktan sonra puan değiştirilmedi (`answer_grades.json`: `rag_6_kor`, `rag_10_kor`).

| Cevabı olan 88 soru | 6 parça | 10 parça |
|---|---|---|
| Doğru | 66 (%75) | 72 (%82) |
| Kısmen doğru | 16 | 14 |
| Yanlış | 6 | 2 |
| En az bir yanlış bilgi | 18 (%20) | 11 (%13) |
| Cevabı olmayan 18 soruda doğru | 15 | 17 |
| Bütün alıntılar modele ulaştı | 74 | 77 |
| Ortanca / en uzun süre (106 soru) | 17 / 75 sn | 20,6 / 70 sn |

Yalnızca 10 parçayla doğru: s010, s023, s029, s041, s058, s061, s071, s075, s078, s097. Yalnızca 6 parçayla doğru: s033, s056, s060, s076 (işaret testi p = 0,18).
**Karar:** Önceden yazılan kurala göre 10 parça kaldı. Yön 10 parçadan yana, ama fark rastlantıyla da açıklanabilir.
**Puanlamanın tutarlılığı:** 10 parçalı aynı cevaplar daha önce ayar adı bilinerek 71 doğru almıştı, kör puanlamada 72 aldı; 106 sorunun 7'sinde puan değişti (s002, s016, s025, s060, s063, s076, s080). Bu büyüklükte farklar yalnızca puanlamadan da doğabilir.
Sınırlar: puanlar tek kişi tarafından verildi ve onaylanmadı. Düzeltmeler bu setin hatalarına bakılarak ve 10 parçayla yapıldı; bu, 10 parçanın lehine olabilir.

### Deneme: Qwen3'ün önerdiği örnekleme ayarları (29.12.2026, geliştirme seti, küçük test, taslak)

Sıcaklık 0 yerine 0,6 (top_p 0,95, top_k 20; `python eval/answers.py --seed 1`). Diğer her şey aynı. Puanlar ayar bilinerek verildi.

| Grup | Soru | Sonuç |
|---|---|---|
| Sıcaklık 0 ile kusurlu olanlar | 17 | 6'sı düzeldi (s031, s033, s056, s060, s076, s099) |
| Sıcaklık 0 ile doğru olanlardan rastgele 20 | 20 | 3'ü bozuldu (s010, s023, s078) |

Bozulma oranı 72 doğru cevaba oranlanırsa yaklaşık 11 soru eder; düzelen 6'dan fazla. **Karar: sıcaklık 0 kaldı**, 106 soruluk ölçüm yapılmadı.
Sınır: 20 soruluk örnek küçük. Bozulanlardan yalnızca s078'de ana cevap kendisiyle çelişiyor; s010 ve s023'te ana cevap doğru, yanına yanlış bilgi eklenmiş. Ayarın kesin olarak zararlı olduğu değil, yararının görülmediği söylenebilir.

### Source verification: bütün geliştirme seti (30.12.2026, taslak)

Kayıtlı 10 parçalı cevaplar `qwen3:8b` ile düşünme açıkken, atıf yaptıkları kaynaklara karşı kontrol edildi. "Belgelerde yok" diyen 15 cevap atlandı. Hangi cevabın yanlış bilgi içerdiği, daha önce ayar adı gizlenerek verilmiş puanlardan alındı (`rag_10_kor`).

| 91 cevap | Sayı | İşaretlenen |
|---|---|---|
| Yanlış bilgi içeren | 12 | 7 (%58) |
| Yanlış bilgi içermeyen | 79 | **27 (%34)** |

- Kontrolün işaretlediği 34 cevabın 7'si gerçekten hatalı (%21). İşaretlenme oranları arasındaki fark kanıt sayılmaz (Fisher testi p = 0,12).
- Önerilen silmeler uygulansaydı hatasız 27 cevaptan 29 cümle çıkacaktı. s020'de işaretlenen cümle final sınavı tarihini veriyordu.
- 15 kontrol 2.048 token sınırında yarıda kaldı ve bulgu vermedi; 3'ü hatalı cevaptı (s031, s056, s057). Bunlar "hata bulunmadı" sayıldı, yani yakalama oranı daha uzun sınırla artabilir.
- Ortanca süre 31 sn; cevap süresini iki katından fazlasına çıkarır.

**Karar:** Önceden yazılan kural (hatalıların en az yarısı, hatasızların en çok %10'u) sağlanmadı; adım cevap akışına bağlanmadı.
Sınırlar: Yalnızca 12 hatalı cevap var. Puanlar tek kişi tarafından verildi ve onaylanmadı; puanlayanın gözden kaçırdığı desteksiz ekler "boşuna" sayılmış olabilir. Kontrol eden model, cevabı yazan modelle aynı.
Tekrar: `python eval/verify_answers.py`

### Puanların resmî kaynaklarla kontrolü (31.12.2026)

Üç setteki RAG cevapları (106 + 36 + 40, kullanılan ayar) yeniden okundu; şüpheli iddialar belge metniyle karşılaştırıldı. Beklenen cevapların dayandığı kaynaklar üniversitenin sitesinden yeniden indirildi. Belgesiz modelin puanları da gözden geçirildi, değişiklik gerekmedi.

| Kaynak | Sonuç |
|---|---|
| 39 belge ve sayfa | 38'i açıldı, dayanak alınan alıntılar yerinde (4 dosya kayıtlı kopyayla birebir aynı) |
| Yabancı uyruklu öğrenci kabul yönergesi (g015) | Türkçe dosya artık 404 veriyor; aynı kural sitedeki İngilizce sürümde doğrulandı |
| 16 ders | 15'inin ayrıntısı canlı katalogla aynı; COME 007'nin ayrıntı sayfası yok, canlı kontrol edilemedi |

| Set (cevabı olan sorular) | Tam doğru | En az bir yanlış bilgi |
|---|---|---|
| Geliştirme (88) | 72 (değişmedi) | 11 → **16 (%18)** |
| Final 1 (30) | 18 (değişmedi) | 11 (değişmedi) |
| Final 2 (33) | 23 (değişmedi) | 10 (değişmedi) |

Yanlış bilgi eklenen cevaplar: s025, s050, s063, s064, s072. Hepsinde ana cevap doğru, yanındaki ek açıklama yanlış. Yeni puanlar `rag_10_kontrol` adıyla eklendi; kör puanlar (`rag_10_kor`) değiştirilmedi.

- **6 ve 10 parça karşılaştırması eski kör puanlarla geçerlidir.** 6 parçalı cevaplar yeniden kontrol edilmedi; 18 ile 16 karşılaştırılamaz.
- **Source verification yeni puanlarla:** 17 hatalı cevabın 10'u (%59) yakalandı, 74 hatasız cevabın 24'ü (%32) işaretlendi (Fisher testi p = 0,05). Karar kuralının %10 sınırı yine aşıldı, karar değişmedi.

Sınırlar: Kontrol, ayar adı bilinerek yapıldı; bağımsız bir insan puanlayıcı yok. Test setinin 86 sorusunda `onay` alanı `false` kaldı, çünkü proje sahibi bunları tek tek onaylamadı.

### İki belgenin güncellik etiketi düzeltildi (31.12.2026)

2021 tarihli lisansüstü ücret iade esasları `guncel` → `eski`, siteden kalkan yabancı uyruklu öğrenci kabul yönergesi `guncel` → `belirsiz` oldu. Dizinde yalnızca bu iki belgenin 38 parçasının etiketi değişti.

- **Arama:** 182 soruda eski ücret belgesi önce 5 soruda ilk 10 parçadaydı (s053, s060, s064, f027, g005), şimdi yalnızca s060'ta.
- **Cevaplar:** Bu iki belgenin geçtiği 9 soru yeniden cevaplatıldı.

| Soru | Değişiklik |
|---|---|
| s064 | Eski %40 ve %80 kesinti oranları kalktı; ama model bu kez hazırlık sınıfının %50 kuralını genel örnek gibi verdi. Yanlış bilgi sürüyor |
| s060 | Ana cevap düzeldi (%10 → %50, Psikoloji hariç) |
| f027 | Gerekçedeki yanlış tarih aralığı düzeldi |
| g015 | Yanlış yıl şartı kalktı, açıklaması hâlâ bulanık |
| s053, g002, g004, g005 | Ana cevap aynı ve doğru |
| g023 | Doğru sonuca varıyor, ama sigorta açıklaması hâlâ karışık |

**Bu tablo bir doğruluk ölçümü değildir:** Sorular seçilerek alındı, değerlendirme kör değil ve modele verilen bugünün tarihi de eski cevaplardan farklı. Değişimin hepsi etikete bağlanamaz. Yayımlanan doğruluk sayıları etiket düzeltmesinden önceki dizine aittir ve değiştirilmedi.
