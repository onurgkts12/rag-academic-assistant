# Proje günlüğü

Projeyi anlatırken kullanılacak notlar: ne yapıldı, hangi sorun çıktı, nasıl çözüldü, sonuç ne oldu.
Ayrıntılı ölçüm tabloları [eval/RESULTS.md](../eval/RESULTS.md) dosyasındadır. Yeni kayıtlar altına eklenir, eskiler silinmez.

## Özet sayılar (28.12.2026)

| | |
|---|---|
| Metni işlenen belge | 3.043 (2.650 web sayfası, 247 PDF, 146 Office dosyası) |
| Güncellik etiketi | 107 güncel, 363 eski, 2.573 belirsiz |
| Arama dizini | 24.603 metin parçası (kataloglardan önce 12.943) |
| Ders katalogları | 142 program tamamlandı; envanterdeki 199 kaydın kalanı kapanmış, iki kez listelenmiş veya ders planı bulunmayan programlar |
| Test seti | 106 soru (44 doğrudan, 25 çok parçalı, 15 yorum, 4 güncellik, 18 cevapsız) |
| Arama isabeti | %64 → %77 (hibrit arama) → %81 (belge başına 4 parça) → %84 (düzey ve birim önceliği) → %83 (bütün kataloglar eklenince), 88 soru |
| Otomatik test | 131 |
| Cevap doğruluğu | Henüz ölçülmedi |

## Karşılaşılan sorunlar ve çözümler

| Sorun | Neden | Çözüm | Sonuç |
|---|---|---|---|
| Kaynakta "25 Ocak" yazarken cevapta "25 Nisan", sonra "25 Şubat" çıktı | Dil modeli tarihi yanlış aktardı; düzeltmesini istemek işe yaramadı | Cevaptaki tarih, yüzde ve ortalamalar kaynakla karşılaştırılıyor. Tutmazsa cevap alıntılardan yeniden yazılıyor, yine tutmazsa alıntı gösteriliyor | Denenen soruda tarih doğru çıktı |
| Kullanıcı cevabı kontrol edemiyordu | Yalnızca kaynak adı gösteriliyordu | Model yalnızca cümle numarası seçiyor, alıntı metnini kod belgeden alıyor. Link ilgili PDF sayfasını veya web sayfasındaki yeri açıyor | Alıntı metni model tarafından uydurulamaz |
| 2026-2027 yaz okulu sorusuna geçen yazın tarihleri verildi | Eski takvim sayfasında akademik yıl yazmıyordu | Yıl, sayfadaki tarihlerin çoğunluğundan çıkarılıyor; soruda yıl varsa başka yılın belgesi geriye alınıyor | Doğru yılın tarihi geldi; etiketi değişen tek belge o sayfa |
| Gelecekteki tarihler geçmiş zamanla anlatıldı | Model tarihi bugünle karşılaştırmıyordu | Karşılaştırma kuralı eklendi | Gelecek tarihlerde düzeldi; geçmiş tarihlerde bittiğini her zaman söylemiyor |
| Türkçe soruya İngilizce takvimden cevap geldi | İki dildeki belgeler birbirine çok benziyor | Sorunun dilindeki belge öne alınıyor | Türkçe kaynak öne geçti |
| Belirgin kelimeli sorularda ("Erasmus", ders adı) doğru belge bulunamadı | Vektör araması kelime eşleşmesini zayıf yakalıyor | BM25 ile hibrit arama | İsabet %64'ten %77'ye çıktı |
| Doğru belge bulunuyor, gereken maddesi gelmiyordu | Aynı belgeden en fazla 3 parça alma kuralı uzun yönetmelikleri kesiyordu | Sınır 4 yapıldı; 5, 6 ve 8 ek kazanç getirmedi | 68'den 71 soruya çıktı, ek süre yok |
| PDF'lerde harfler bozuktu (o + ¨) | Yaklaşık 20 belgede Türkçe harfler iki parça halinde kayıtlıydı | Metin çıkarırken harfler birleştiriliyor | Bölünmüş harf kalmadı |
| Ders kataloğu bir noktadan sonra veri vermiyordu | Önceki müfredat seçilince üniversite sitesi oturumu bozuyor | Her program için yeni oturum açılıyor | Kontrol edilen 11 ders siteyle aynı çıktı |
| Cevabı olmayan sorularda kullanıcı çıkmazda kalıyordu | Yalnızca "yok" deniyordu | En fazla 3 ilgili belge öneriliyor; yakın belge yoksa liste çıkmıyor | 18 cevapsız soruda öneriler denendi, ara sıra ilgisiz belge çıkıyor |
| Bilgisayarın belleği doldu, işler durdu | Yerel modeller, Docker ve diğer programlar aynı belleği paylaşıyor | İndirmeler kaldığı yerden devam edecek şekilde yazıldı | Veri kaybı olmadı |
| Her soruda modeller yeniden yükleniyordu | Embedding ve dil modeli 8 GB ekran kartına birlikte sığmıyor, sırayla birbirini atıyor | Tek sorunun vektörü işlemcide hesaplanıyor, modeller 15 dakika bellekte kalıyor | Yeniden yükleme (yaklaşık 8 sn) kalktı; vektörler aynı (benzerlik 0,9999998) |
| Yürürlükten kalkmış 2011 Yandal Yönergesi "güncel" görünüyor ve kaynak gösteriliyordu | Sürümler yalnızca aynı başlıkla eşleştiriliyordu; yeni yönergenin adı farklı | "Yürürlükten kaldırılmıştır" maddelerindeki ad ve onay tarihi okunuyor | Yalnızca bu belge "eski" oldu; arama isabeti değişmedi (74/88) |
| Geçmiş sınav için "yapılacaktır" deniyordu | Model bugünün tarihini her zaman dikkate almıyor | Zaman hatası kodla yakalanıyor, modele yalnızca fiil düzelttiriliyor; tarih veya sayı değişirse düzeltme reddediliyor | Final sorusunda düzeldi; testleri yazıldı |
| "Peki yandal için?" gibi devam sorularında konu kayboluyordu | Her soru tek başına işleniyordu | Soru, önceki soruya bakılarak tam cümleye çevriliyor ve ekranda "Şöyle anladım" diye gösteriliyor | 16 örneğin 12'si doğru; önceki soruyu aynen tekrarladığı 3 örnek için kural eklendi |
| Aynı ders onlarca programda tekrar ediyordu | Her programın kataloğu ayrı indiriliyor | Bilgileri birebir aynı olan dersler tek kayıtta birleştirildi, ortak programlar yazıldı | 10.631 ders kaydı 6.937'ye indi |
| Bölüm sorulduğunda başka bölümlerin dersleri geliyordu | "Bitirme Projesi" gibi dersler her bölümde var | Soruda geçen bölüm adı tanınıyor, diğerleri geriye alınıyor | Doğru bölümün dersi ilk sıraya çıktı; genel isabet %83 |
| Aynı takvimin eski ve yeni kopyası birlikte kaynak gösteriliyordu | İki sürüm de aramada çıkıyor | Güncel sürüm varken eskisi listeden çıkarılıyor | Gereksiz "eski dönem" uyarısı kalktı |

## Kararlar

| Karar | Gerekçe |
|---|---|
| Yalnızca yerel model (Ollama, qwen3:8b) | Ücret yok, veri bilgisayardan çıkmıyor |
| 1.600 karakterlik, belge yapısına göre bölme | Yönetmelik maddeleri bütün kalıyor |
| Aramayı alıntıyla ölçmek | Aynı metin birden çok belgede var; belge kimliğiyle ölçmek yanıltıyor |
| Haftalık ve dönemlik güncelleme hazır, varsayılan olarak kapalı | Site yalnızca istendiğinde taranıyor |

## Örnek karşılaştırma

"Yaz okulunda en fazla kaç ders alabilirim?" sorusuna aynı modelin iki cevabı (28.12.2026):

- **Belgelerle:** "En fazla 3 ders" (Yaz Öğretimi Yönetmeliği, Madde 9; doğru), 19 saniye.
- **Belgesiz:** "En fazla 18 kredilik ders" (yanlış), 11 saniye.

Tek örnektir; genel karşılaştırma bütün test setiyle yapılacak.

## Test setinin doğrulanması

- Her alıntının kaynak belgede birebir geçtiği otomatik denetleniyor.
- İlk 20 soru elle onaylandı. Bunlar internetten de karşılaştırıldı ve çelişki çıkmadı: 11'i Resmî Gazete'den doğrulandı, 8'inde kaynak daha zayıf, 1'i üniversitenin sitesi dışında bulunamadı.
- Kalan 86 soru internetten ayrıca kontrol edilmedi.

## Bilinen sınırlar

- Staj sorularında doğru belge çoğunlukla ilk 6 parçaya girmiyor.
- Bilgi birkaç belgeye dağılınca bir kısmı eksik kalabiliyor.
- Lisans sorusunda bazen lisansüstü yönetmeliği kaynak gösteriliyor.
- Bir cevap denemelerde 12-51 saniye sürdü (RTX 4060, 8 GB; 5 belgeli cevap, 28.12.2026).
- Birkaç koşul iç içe geçince cümle bozulabiliyor ("Çift anadala hangi yarıyıllarda başvurabilirim?" cevabında lisans ve ön lisans koşulları karıştı).
- Devam sorusunda yalnızca bir önceki soruya bakılıyor; model bazen soruyu yanlış tamamlayabiliyor.
- 11 taranmış PDF ve 12 eski Word dosyası henüz okunamıyor.
- Değer denetimi yazıyla yazılmış sayıları ve kaynakta başka yerde geçen yanlış bir tarihi yakalayamaz.

## Denemeler

| Deneme | Durum |
|---|---|
| Vektör araması | Başlangıç: %64 |
| Hibrit arama | %77, eklendi |
| Belge başına 4 parça | %81, eklendi |
| Düzey ve birim önceliği | %84, eklendi. Lisansüstü ağırlığı 0,10 olunca iki soru geriledi, bu yüzden 0,05 seçildi |
| Modele 15 parça vermek | Arama isabeti artıyor (%86) ama 18 soruluk denemede cevaplar iyileşmedi, ortanca süre 29'dan 47 saniyeye çıktı. **6 parçada kalındı** |
| Reranking (bge-reranker-v2-m3) | En iyi ayarda %78, soru başına yaklaşık 16 saniye ek süre. Kazanç küçük olduğu için **eklenmedi** |
