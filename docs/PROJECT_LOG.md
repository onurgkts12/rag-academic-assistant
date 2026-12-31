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

## 29.12.2026: Bütün test setiyle cevap ölçümü (taslak)

- RAG 88 sorunun 60'ını (%68), aynı model belgesiz 8'ini (%9) tam doğru cevapladı. Yanlış bilgi içeren cevap %62'den %27'ye indi. Puanlar henüz onaylanmadı.
- Cevabı olmayan sorularda fark çıkmadı (ikisi de 15/18). RAG'in kazancı bilinmeyeni söylemekte değil, var olan bilgiyi doğru vermekte.
- Test setinde onaylanmamış 86 sorunun 68'inde beklenen cevap kaynağıyla karşılaştırıldı, yanlış bulunmadı. İki soruda belirsizlik var: s028 (yönergedeki "aile sporcu indirimleri" ifadesi) ve s029 (isteğe bağlı hazırlık istisnası).

| Bulunan hata türü | Örnek |
|---|---|
| Doğru madde bulundu, içindeki yanlış kural seçildi | s016: çift anadal için yandalın yarıyıl sınırı; s031: 36 yerine 45 AKTS; s078: yasak olan derse "evet" |
| Takvimde komşu satırın tarihi alındı | s024: başvuru yerine sonuç ilanı; s030: başvuru yerine kayıt tarihi (başvuru satırı aramada gelmedi) |
| Kural yanlış öğrenci grubuna bağlandı | s075: hazırlık sınıfının kesintisi; s012 ve s027: "yalnızca lisansüstü" |
| Bilgi birkaç belgeye dağılınca eksik kaldı | s058, s062, s068 |

Mevcut değer denetimi bu hataların hiçbirini yakalamadı: yazılan sayı veya tarih kaynakta gerçekten geçiyor, ama başka bir kurala ait.

**Hata nedeni:** 28 kusurlu cevabın 17'sinde doğru metin modelin önündeydi. Aynı model yalnızca doğru parçayla 17 sorunun 14'ünü doğru cevapladı.
Yani asıl sorun modelin bilgisi değil, benzer ama ilgisiz parçaların onu yanıltması. Planlanan ilk deneme: cevaptan önce ilgili parçaları seçtirmek.

**Deneme, eklenmedi:** Cevaptan önce ilgili parçaları seçtirmek doğruluğu artırmadı (60'tan 61'e, 88 soru). 11 soru düzeldi, 10 soru bozuldu. Küçük model seçerken de hata yapıyor ve gereken metni bazen eliyor.
Kalan hataların bir bölümü tek parçanın içindeki benzer kurallardan geliyor (s016, s022, s031). Yalnızca hatalı soruların ağırlıkta olduğu bir grupla ölçmek yanıltıcı çıktı; karar bütün setle verilmeli.
Ek bulgu: değer düzeltme adımı bir cevaba kendi talimatından bir cümle karıştırdı (s072), henüz düzeltilmedi.

**Deneme, eklenmedi:** Maddeleri fıkra ve bentlere bölmek (12 parça) doğruluğu 60'tan 68'e çıkardı, ama aynı uzunlukta metin alan mevcut dizin 69'a çıktı. Küçük parçaların kendi katkısı görülmedi. Kontrol koşusu olmasaydı kazanç yanlış nedene bağlanacaktı.
**Karar:** Modele 6 yerine 10 parça veriliyor. Doğru cevap 60'tan 69'a (88 soru), yanlış bilgi içeren cevap 24'ten 15'e indi; ortanca süre 18 saniyeden 23 saniyeye çıktı. Deney dizini karşılaştırma için duruyor, sistem onu kullanmıyor.
Denenen dört ayarın hiçbirinde düzelmeyen sorular: s024, s026, s031, s057, s059, s062, s068, s079.

## 29.12.2026: Final seti taslağı

**Neden:** Modele 10 parça verme kararı, geliştirme setinin (`eval/test_set.json`) sonuçlarına bakılarak alındı. Aynı set artık tarafsız bir sonuç vermez.
**Yapılan:** `eval/final_set.json` için 36 soru yazıldı: 14 doğrudan, 9 çok parçalı, 5 yorum, 2 güncellik, 6 cevapsız. Sorular sistem çalıştırılmadan, yalnızca belgelerden yazıldı. Hepsi onay bekliyor.
**Denetim:** Bütün alıntılar belgelerde birebir bulundu, geliştirme setiyle ortak soru veya alıntı yok. `eval/check_test_set.py` artık dosya adı alıyor ve bu ortaklığı da arıyor.
**Kural:** Final seti onaylanmadan ölçülmeyecek, sonucuna bakılarak ayar değiştirilmeyecek.
**Sınır:** Soruları yazan, sistemin hatalarını da biliyordu; konu seçimi tam tarafsız sayılmaz. 36 soru küçük farkları göstermeye yetmez.

## 29.12.2026: Final seti ölçümü (taslak)

- RAG 30 sorunun 18'ini (%60), aynı model belgesiz hiçbirini tam doğru cevapladı. Geliştirme setindeki %78 tekrarlanmadı; raporlanacak sonuç final setininki.
- En sık hata: ana cevap doğru, yanına başka bir gruba veya döneme ait kural ekleniyor (f014 doktora kuralı, f024 dışarıdan gelen öğrencinin ücreti, f015 güz yerine bahar tarihleri).
- f017 ve f015'te gereken metnin bir kısmı aramada gelmedi. Model f017'de "üst sınır belirtilmemiş" dedi; eksik metni "kural yok" diye yorumladı.
- Yeni bulgu: Tez Kılavuzu 2026 ile Lisansüstü Yönetmeliği tez izleme komitesinin kişi sayısında çelişiyor (dört ve üç). Set hazırlanırken yapılan çelişki taraması bunu kaçırdı. Sistem de çelişkiyi bildirmiyor.
- Bu set artık görüldü. Bundan sonraki ayarlar için kullanılmayacak; yeni bir iyileştirmenin bağımsız kanıtı için yeni sorular gerekir.

## 29.12.2026: Doğruluğu artırma araştırması

| Çalışma | Bulgu | Bize etkisi |
|---|---|---|
| Heihe Üniversitesi, öğrenci yönetmelikleri, 4-9B modeller (doi.org/10.47772/IJRISS.2026.101200166) | Hibrit arama + reranker + madde bazlı parça; cevaplanabilir sorularda 0,88-0,93. 19 seçilmiş belge | Mimari bizimkiyle aynı; en belirgin fark belge sayısı (bizde 3.043) |
| RAGTurk, Türkçe (arXiv 2602.03652) | Reranker + komşu parça + sıralama 78,7'den 84,6'ya; altı modülü üst üste koymak 79,6'da kaldı | Tek tek ekle, ölç |
| The Distracting Effect (arXiv 2505.06914) | Konuya yakın ama ilgisiz parçalar, doğru metin varken de doğruluğu düşürüyor | Bizim en sık hatamız |
| LLMQuoter (arXiv 2501.05554) | Yalnızca doğru alıntı verilince 3B model %58'den %83'e; alıntıyı seçen model ayrıca eğitilmiş | Eğitimsiz seçim bizde kazandırmadı |

- Heihe yarım doğruya 0,5 puan veriyor. Aynı hesapla bizim sonuç geliştirme setinde 0,88, final setinde 0,75. Puanlayan ve sorular farklı olduğu için bire bir kıyas değil.
- Reranker daha önce denendi: aramada 1 soru kazandırdı, soru başına yaklaşık 16 saniye ekledi. Cevap doğruluğuna etkisi ölçülmedi.
- Final setinde doğru cevapların ortanca uzunluğu 208, kusurluların 530 karakter. Uzun cevaplarda sorulmayan ekler hata getiriyor olabilir; soru zorluğu da etkili olabileceği için neden-sonuç kanıtı değil.

## 29.12.2026: Yanlış kapsam etiketi

**Sorun:** Burs Yönergesi bütün öğrencileri kapsıyor, ama dosyası enstitünün sitesinde durduğu için modele "yalnızca lisansüstü" diye veriliyordu. Model de "%30 başarı bursu lisansüstü içindir" yazıyordu (s012). Kapsam, dosyanın durduğu siteden çıkarılıyordu.
**Çözüm:** Başlığı "Doğuş Üniversitesi ... Yönergesi/Yönetmeliği" olan ve birim adı geçmeyen belge, hangi sitede dursa da üniversite geneli sayılıyor. Beş belgenin etiketi değişti.
**Sonuç:** 3 cevap düzeldi (s012, s027, s079), 1 cevap bozuldu (s025); cevapsız sorulardan s089 da düzeldi.

## 29.12.2026: Kısa cevap kuralı (kazandırmadı)

**Deneme:** Sistem mesajına "yalnızca sorulanı cevapla" kuralı eklendi, 106 sorunun tamamı ölçüldü.
**Sonuç:** 8 cevap düzeldi, 8 cevap bozuldu. Sorulmayan yanlış ekler azaldı (s033, s063, s077); buna karşılık model koşulları kısaltırken hata yaptı (s027 "ücretlidir", s072 "en fazla 6 yarıyıl", s075 bahar ücreti).
**Karar:** Seçenek kodda duruyor (`--concise`), varsayılan kapalı.

## 29.12.2026: Source verification ön denemesi (kazandırmadı)

**Deneme:** `backend/generation/check.py`, kayıtlı cevabı cümlelere bölüyor ve `qwen3:8b`'ye atıf yapılan kaynaklarla karşılaştırtıyor. Desteklenmeyen ek cümleler siliniyor, ilk cümle yalnızca bildiriliyor.

| Yöntem | Sonuç |
|---|---|
| Her cümleye gerekçe, düşünmesiz (6 kusurlu cevap) | Cevap başına 11-21 sn; 4 cevapta hiçbir hata bulmadı |
| Yalnızca hatalı cümleler, düşünmesiz (14 cevap) | 2-10 sn; doğru cümleleri de hatalı saydı (s001, s002, s067, s071) |
| Yalnızca hatalı cümleler, düşünmeli (7 kusurlu, 4 doğru cevap) | Ortanca 31 sn; kusurlu cevapların hiçbiri tam düzelmedi, 4 doğru cevabın 2'sinden doğru cümle sildi |

**Ayrıntı:** Düşünmeli yöntem s031'de ana cevabın hatalı olduğunu bildirdi. s033'te yanlış cümleyi buldu, ama yanında üç doğru cümleyi de sildi. s025, s062, s067 ve s099'daki hataları kaçırdı.
**Karar:** Adım cevap akışına bağlanmadı. Cevabı yazan küçük model kendi hatasını güvenilir biçimde bulamadı.
**Sınır:** Örnek küçük ve cevaplar seçilerek alındı; tüm set ölçülmedi. Kontrole yalnızca atıf yapılan kaynaklar verildi, yanlış atıfta doğru cümle de desteksiz görünebilir.

## 29.12.2026: Kalan hataların incelenmesi ve takvim düzeltmeleri

**İnceleme:** Kusurlu 17 cevabın 12'sinde gereken metin modele eksiksiz ulaşıyor. 5'inde (s024, s030, s057, s068, s098) arama metnin bir kısmını veya tamamını getiremiyor.

**Bulunan hatalar ve çözümler:**
- Bu yılın takviminin iki sürümü birden modele gidiyordu. Yerine yenisi gelen 5 belge artık gösterilmiyor; soru "eski", "önceki" diyorsa veya geçmiş bir yılı soruyorsa gösteriliyor.
- "Önemli Tarihler" sayfası 2025-2026 takvimiydi, ama "28 Oca 2026" gibi kısaltılmış aylar tanınmadığı için "belirsiz" kalmıştı. Kısaltmalar eklendi.
- Takvimdeki "BAHAR DÖNEMİ", "YAZ ÖĞRETİMİ", "DOKTORA" başlıkları parçalama sırasında atılıyordu ve dönemler aynı parçada karışıyordu. Artık dönem ve düzey her parçanın başlığında yazıyor. Tek hücrede kaldığı için kaybolan tarihli satırlar da ekleniyor.

**Ara sonuç:** İlk iki düzeltmeden sonra s069 bozuldu (bahar yerine yaz tarihleri); dönem başlıkları eklenince düzeldi.
**Sonuç:** s024'ün tarihleri ve s030 düzeldi, toplam doğru sayısı 71'de kaldı. Düzeltmeler veri hatası giderdiği için kalıyor.
**Denendi, eklenmedi:** Birbirine çok benzeyen parçaları ayıklamak. 75'ten fazla sorunun metnini değiştirdi, aramada ek kazanç getirmedi.

## 29.12.2026: İkinci final seti taslağı

**Neden:** İlk final seti görüldü ve hataları incelendi; düzeltmelerin etkisi onunla tarafsız ölçülemez.
**Yapılan:** Hiç kullanılmamış 40 soru yazıldı (`eval/final_set_2.json`): 15 doğrudan, 10 çok parçalı, 6 yorum, 2 güncellik, 7 cevapsız. Sorular sistem çalıştırılmadan, yalnızca belgelerden yazıldı. `check_test_set.py` artık öbür bütün setlerle ortak soru ve alıntı arıyor.
**Elenen sorular:** Türkçe düzeyi (yönerge B2, enstitü sayfası C1 istiyor), hazırlık sınıfının kampüsü ve ikamet izni süresi. Belgeler bu konularda birbirinden farklı bilgi veriyor.
**Durum:** 40 soru onaylandı ve ölçümden önce donduruldu.
**Ölçüm planı (ölçümden önce yazıldı):** Üç sistem 40 soruyu birer kez cevaplar: önceki sürüm (`9b1c516`: 6 parça, eski kapsam etiketi ve eski takvim dizini), şimdiki sürüm (10 parça ve düzeltmeler), belgesiz düz LLM. Üçünde de `qwen3:8b`. Cevaplar sistem adı gizlenip karıştırılarak puanlanır. Sonuca göre soru veya ayar değiştirilmez.

## 29.12.2026: Son ölçüm

**Sonuç:** Cevabı olan 33 soruda önceki sürüm 26, şimdiki sürüm 23, belgesiz düz LLM 0 tam doğru cevap verdi. RAG'in düz LLM'e üstünlüğü açık; son düzeltmelerin doğruluğu artırdığı doğrulanmadı (p = 0,45).
**Anlamı:** Geliştirme setinde 10 parçayla görülen kazanç (60'tan 69'a) yeni sorularda tekrarlanmadı. Ayar o sete fazla uymuş olabilir; ayrı ayrı ölçülmediği için kesin değil.
**Tekrarlanan model hataları:** Devamsızlık istisnasını ters okuma (g028), Abitur notunda küçüğün daha iyi olduğunu gözden kaçırma (g006), yürürlükten kaldırma maddesini yanlış yorumlama (g033). Üçü de iki sürümde var ve gereken metin modelin önündeydi.
**Yeni bulgu:** g032'de şimdiki sürüm 2024 YKS puanını 2026, 2025 DGS puanını 2025 YKS puanı diye, kaynak numarası vermeden yazdı. Sayılar belgelerde geçtiği için sayı kontrolü uyarı vermedi. Kaynaksız cevap durumu ayrıca ele alınmalı.
**Karar:** Bu sete bakılarak ayar değiştirilmedi. Etiket ve takvim düzeltmeleri veri hatası giderdiği için kalıyor. 6 mı 10 parça mı sorusu açık.

## 29.12.2026: Kaynaksız cevap uyarısı

**Sorun:** Model bazen cevap verip hiç kaynak numarası yazmıyor; arayüzde uyarı çıkmıyordu. Kayıtlı 10 parçalı cevaplarda geliştirme setinde hiç yok, ikinci final setinde 40 cevabın 3'ünde var (g007, g032, g038; üçü de taban puan sorusu).
**Çözüm:** Geçerli kaynak numarası olmayan ve "belgelerde yok" demeyen cevapta "Cevapta kaynak gösterilmedi, yanlış olabilir" uyarısı gösteriliyor. Cevabın metni değişmiyor, bu yüzden doğruluk puanı da değişmez.
**Sınır:** Uyarı cevabın yanlış olduğunu göstermez: g007'nin cevabı doğruydu. Birkaç cümleden yalnızca birinde kaynak eksikse uyarı çıkmaz.

## 29.12.2026: 6 ve 10 parça karşılaştırması

**Neden:** Son ölçümde parça sayısı ile düzeltmeler birlikte değişmişti; hangisinin etkili olduğu bilinmiyor.
**Ölçüm planı (sonuç görülmeden yazıldı):** Geliştirme setinin 106 sorusu, bütün düzeltmeler açıkken 6 parçayla yeniden cevaplanır; 10 parçalı cevaplar önceki ölçümden alınır. İki cevap ayar adı gizlenerek puanlanır.
**Karar kuralı:** 6 parçanın tam doğru sayısı en az 10 parçanınki kadarsa ve yanlış bilgi içeren cevabı daha fazla değilse 6'ya dönülür (daha hızlı ve sade); yoksa 10 kalır.

**Sonuç:** Cevabı olan 88 soruda 6 parça 66, 10 parça 72 tam doğru; yanlış bilgi içeren cevap 18'e karşı 11. Kural gereği 10 parça kaldı (p = 0,18; fark kesin kanıtlanmış değil).
**Öğrenilen:** Aynı 10 parçalı cevaplar ikinci kez, kör puanlandığında 106 sorunun 7'sinde puan değişti. Birkaç soruluk farklar yorumlanırken bu pay hesaba katılmalı.

## 29.12.2026: Önerilen örnekleme ayarları denemesi

**Neden:** Tekrarlanabilirlik için sıcaklık 0 kullanılıyordu. Qwen3 belgesi düşünme açıkken bunu önermiyor (performans kaybı, tekrar döngüsü); önerilen: sıcaklık 0,6, top_p 0,95, top_k 20. Bu ayar hiç ölçülmemişti.
**Ölçüm planı (sonuç görülmeden yazıldı):** Geliştirme setinin 106 sorusu `--seed 1` ile bir kez cevaplanır, 10 parçalı sıcaklık 0 cevaplarıyla ayar adı gizlenerek birlikte puanlanır. Düzeltme adımları sıcaklık 0'da kalır.
**Karar kuralı:** Tam doğru sayısı daha yüksekse ve yanlış bilgi artmamışsa iki tohumla daha tekrarlanır; ortalaması da yüksekse ayar değişir. Yoksa sıcaklık 0 kalır.
**Plan değişikliği (sonuç görülmeden):** 106 soruluk ölçüm 6 soruda durduruldu. Önce sıcaklık 0 ile kusurlu olan 17 soru denenir. Yalnızca kusurlu sorular seçildiği için bu deneme iyileşmeyi olduğundan büyük gösterir; ayar kararı bununla verilmez.
**Küçük test 1 (17 kusurlu soru, tohum 1, puanlar açık verildi):** 6'sı düzeldi (s031, s033, s056, s060, s076, s099), 11'i kusurlu kaldı. s026 yeni bir yanlış tarih yazdı.
**Küçük test 2 (sonuç görülmeden yazıldı):** Sıcaklık 0 ile doğru olan 72 cevaplanabilir sorudan rastgele 20'si (`random.Random(20)`) aynı ayarla denenir. Net kazanç, 72 soruya oranlanan bozulma düzelen 6'dan azsa vardır.
**Sonuç:** 20 doğru cevabın 3'ü bozuldu (s010, s023, s078). Oranlanınca bozulma düzelmeden fazla olduğu için sıcaklık 0 kaldı; 106 soruluk ölçüm yapılmadı. Seçenek kodda kapalı duruyor (`--seed`).
**Öğrenilen:** Yalnızca kusurlu sorularda denemek yanıltıcı: 17'de 6 düzelme tek başına başarı gibi görünüyordu.

## 30.12.2026: Chunking deneyi

**Neden:** 1. araştırma sorusu (chunking soru cevaplamayı nasıl etkiler?) yalnızca iki yapısal yöntemle ölçülmüştü; yapıya bakmayan sabit boyutlu bölme hiç denenmemişti.
**Ölçüm planı (sonuç görülmeden yazıldı):** Belgeler 1.070, 2.140 ve 4.280 karakterlik parçalara bölünür (yaklaşık 256, 512, 1024 token; bge-m3 ile 256 parçalık örnekte 1 token 4,18 karakter), örtüşme yaklaşık %12,5. 2.140 bir kez de örtüşmesiz ölçülür. Ders katalogları, embedding, kelime ağırlığı ve sıralama kuralları aynı kalır.
**Karşılaştırma:** Aynı 88 soruda, hem parça sayısı hem modele giden metin uzunluğu dikkate alınır; asıl karşılaştırma yaklaşık eşit metin uzunluğundadır (mevcut ayar: 10 parça, ortalama 11.400 karakter).
**Karar kuralı:** Bir yöntem eşit metinde mevcut dizinden en az 3 soru fazla bulursa cevapları da ölçülür. Yoksa mevcut dizin kalır.

**Sonuç:** Yaklaşık eşit metinde bütün alıntıların bulunduğu soru: yapısal bölme 77, sabit 1.070 karakter 74, sabit 2.140 karakter 64, sabit 4.280 karakter 58. Karar kuralı gereği yapısal bölme kaldı. Örtüşme kazandırmadı.

## 30.12.2026: Embedding deneyi

**Neden:** bge-m3 hiç başka bir modelle karşılaştırılmadı. Planlanan multilingual-e5 Ollama'nın resmî kütüphanesinde yok ve kurulu PyTorch yalnızca işlemcide çalışıyor; yerine `snowflake-arctic-embed2` ve `qwen3-embedding:0.6b` seçildi.
**Ölçüm planı (sonuç görülmeden yazıldı):** Aynı 24.633 parça her modelle ayrı koleksiyona yazılır. Soruya modelin kendi belgesindeki ön ek konur. Kelime ağırlığı ve sıralama cezaları bge-m3'e göre ayarlandığı için iki ölçüm yapılır: yalnızca vektör (cezasız) ve mevcut hibrit ayar.
**Karar kuralı:** Hibrit ayarda 10 parçada en az 3 soru fazla bulan model olursa cevapları da ölçülür. Yoksa bge-m3 kalır.

## 30.12.2026: Toplu embedding işlemcide kalıyordu

**Sorun:** İlk deney dizini 30 dakikada bitmedi; Ollama bge-m3'ü %100 işlemcide çalıştırıyordu. Tek sorular bilerek işlemcide vektörleniyor. Hemen ardından gelen toplu iş kartı açıkça istemediği için bellekteki işlemci kopyası kullanılmaya devam ediyordu.
**Çözüm:** `embed` toplu işte artık ekran kartını açıkça istiyor (`num_gpu`). İşlemcide bir soru çalıştırıldıktan sonra denendi: model %100 kartta, aynı metnin iki vektörü arasındaki benzerlik 0,99999.
**Etkisi:** Arama sonuçları değişmez, yalnızca dizin kurma süresi etkileniyordu.

**Embedding deneyinin sonucu:** Mevcut hibrit ayarda 10 parçada bge-m3 77, arctic2 74, qwen3-embedding:0.6b 70 soru. bge-m3 kaldı. Yalnızca vektör aramasında ise arctic2 71, bge-m3 54: kelime araması ve sıralama kuralları olmasaydı seçim farklı olurdu.

## 30.12.2026: Source verification, bütün geliştirme seti

**Neden:** Ön deneme seçilmiş birkaç cevapla yapılmıştı; 3. araştırma sorusu için bütün set gerekiyor.
**Ölçüm planı (sonuç görülmeden yazıldı):** 10 parçalı kayıtlı cevaplar `qwen3:8b` ile düşünme açıkken, yalnızca atıf yapılan kaynaklara karşı kontrol edilir. "Belgelerde yok" diyen cevaplar atlanır. Doğru yanıt olarak ayar adı gizlenerek verilmiş puanlar (`rag_10_kor`, `yanlis_bilgi`) alınır: kaç hatalı cevap yakalandı, kaç hatasız cevap boşuna işaretlendi?
**Karar kuralı:** Hatalı cevapların en az yarısını yakalar ve hatasızların en çok %10'unu işaretlerse arayüzde uyarı olarak kullanılır. Yoksa akışa bağlanmaz.

**Sonuç:** 12 hatalı cevabın 7'si yakalandı, 79 hatasız cevabın 27'si boşuna işaretlendi. Karar kuralı sağlanmadı, adım akışa bağlanmadı. Bu yöntemle 3. araştırma sorusunun cevabı: aynı 8B modelin kendi cevabını denetlemesi halüsinasyonu güvenilir biçimde azaltmıyor.
**Ölçüm sırasında:** Ollama istek bağlamlarını bellekte biriktirdiği için bilgisayarın belleği doldu ve ölçüm bir kez durdu. `--count` seçeneği eklendi; model her 8 cevapta bir boşaltılarak kaldığı yerden tamamlandı.

## 30.12.2026: Docker paketi

**Yapılan:** API ve arayüz için Dockerfile yazıldı; `docker compose --profile app up -d --build` bütün sistemi başlatıyor. Qdrant 1.19.2 sürümüne sabitlendi. Portlar yalnızca bu bilgisayardan erişilebilir. Ollama, ekran kartı için kutunun dışında kalıyor.
**Denemede çıkan sorunlar:**
- API image'ında `pymupdf` eksikti; alıntının PDF sayfasını bulmak için gerekiyor.
- API, Qdrant dizinleri yüklemeden başlayınca ilk soru 503 aldı. Healthcheck eklendi, API artık iki veritabanını da bekliyor.
**Doğrulama:** Soru arayüzün adresinden soruldu, kaynaklı cevap 44 saniyede geldi. Kutular durdurulup yeniden açıldığında API hatasız başladı.
**Açık konu:** Repoda örnek veri yok; projeyi klonlayan kişinin belgeleri kendisinin toplaması gerekiyor.

## 31.12.2026: Sonuç özeti ve demo senaryosu

**Yapılan:** README'ye araştırma sorularının cevapları ve sınırlılıklar eklendi. Demo için 6 cevap Docker'daki sistemde denendi, senaryo `docs/DEMO.md` dosyasına yazıldı.
**Kontrol edilen cevap:** "Peki doktorada?" sorusuna sistem savunma süresinin belgelerde olmadığını söyledi. Lisansüstü belgelerinde arandı; süre yalnızca yüksek lisans için (45-90 dakika) yazıyor, cevap doğru.
**Hesap:** Kör puanlanan 10 parçalı cevaplarda gereken alıntıların hepsi bulunduğunda 77 sorunun 67'si, eksik kaldığında 11 sorunun 5'i tam doğru.

## 31.12.2026: Örnek veri

**Neden:** Repo klonlandığında belge ve dizin olmadığı için sistem denenemiyordu.
**Yapılan:** Herkese açık 9 yönetmelik, yönerge ve esas ile 2026-2027 lisans takvimi, metne çevrilmiş hâliyle `sample_data/` klasörüne eklendi (341 parça). `python scripts/build_index.py --sample` bunları yükler.
**Kişisel bilgi taraması:** Kimlik veya öğrenci numarası ve kişi listesi bulunmadı; tek e-posta kurumsal. Test her çalıştığında yeniden kontrol eder.
**Koruma:** Dizin kurma aracı listede olmayan parçaları siler. Koleksiyonda başka belge varsa örnek yükleme bu yüzden hiçbir şey yazmadan durur.
**Doğrulama:** `data/` olmayan temiz bir kopyada, ayrı bir Qdrant ile denendi: dizin 12 saniyede kuruldu, iki soru doğru kaynaklarla cevaplandı.
**Denemede çıkan sorun:** Sürümü sabit olmayan `qdrant-client` yeni kurulumda 1.21 geliyordu ve sunucu 1.19 ile uyumsuzluk uyarısı veriyordu; sürüm aralığı sınırlandı.

## 31.12.2026: Puanların resmî kaynaklarla kontrolü

**Karar:** Proje sahibi son kontrolü elle yapmak yerine resmî kaynaklarla karşılaştırılarak yapılmasını istedi. Bağımsız bir insan puanlayıcı olmadığı belgelerde açıkça yazıyor.
**Sonuç:** Tam doğru sayıları değişmedi (72/88, 18/30, 23/33). Geliştirme setinde 5 cevapta gözden kaçmış yanlış bilgi bulundu (11 → 16). Ortak nokta: ana cevap doğru, model sorulmayan bir ek bilgi eklerken hata yapıyor.
**Düzeltilen ifade:** README ve demo senaryosu puanların "elle" verildiğini söylüyordu; bağımsız bir insan puanlayıcı olmadığı eklendi.
**Bulunan veri sorunları:**
- Yabancı uyruklu öğrenci kabul yönergesinin Türkçe dosyası siteden kalkmış (404). Dizinde hâlâ `guncel`; İngilizce sürüm yayında ve aynı kuralı içeriyor.
- Lisansüstü ücret iade esaslarının 2021 sürümü, 2026 kararına dayanan yeni esaslarla çelişiyor ama `guncel` etiketli. s064'teki hatanın nedeni bu.
**Açık konu:** Bu iki belgenin etiketi düzeltilmedi; dizin ve cevaplar değişeceği için ayrı bir iş olarak ele alınmalı.

## 31.12.2026: İki belgenin güncellik etiketi

**Sorun:** Lisansüstü ücret iade esaslarının (2021) başlığı yeni belgeninkinden farklı, yeni belgede de onay tarihi yok. Başlık ve tarih karşılaştıran kural bu yüzden eskisini `guncel` saydı. Kabul yönergesinin Türkçe dosyası ise siteden kalktı.
**Karar:** `backend/ingest/versions.py` içine gerekçeli `MANUAL_LABELS` listesi eklendi. Belge kimliği içerikten üretildiği için dosya değişirse etiket kendiliğinden düşer.
- Ücret esasları `eski`, ama aramadan tamamen çıkarılmadı: personel yakını oranı gibi bazı ayrıntılar başka belgede bulunamadı.
- Kabul yönergesi `eski` değil `belirsiz`: aynı tarih ve sayılı kararın İngilizcesi hâlâ yayında.

**Düzeltilen varsayım:** Mezun indirimlerinin yalnızca eski belgede olduğu sanılmıştı. Deneme sorularında aynı indirimlerin güncel Burs Yönergesi'nde de olduğu ve artık onun öne çıktığı görüldü.
**Sonuç:** Eski kesinti oranları s064 cevabından kalktı, ama model yerine başka bir hata ekledi (`eval/RESULTS.md`). Etiket düzeltmesi yanlış kaynağı çözüyor, modelin kuralları karıştırmasını çözmüyor.
**Açık konu:** Ücret iade sayfası 2021 tarihli lisansüstü ve 2019 tarihli hazırlık esaslarına hâlâ bağlantı veriyor. Hazırlık belgesinin yeni esaslarla değişip değişmediği belgelerden anlaşılmıyor; etiketi değiştirilmedi.
