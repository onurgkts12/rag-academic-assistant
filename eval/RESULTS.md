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
