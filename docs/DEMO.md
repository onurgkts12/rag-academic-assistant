# Demo senaryosu

Yaklaşık 3 dakika. Sorular 31.12.2026'da Docker'daki sistemde denendi. Cevaplar 14-32 saniye sürüyor; videoda bekleme süreleri hızlandırılabilir, bu durumda ekrana "bekleme hızlandırıldı" yazılmalı.

## Hazırlık

```powershell
docker compose --profile app up -d
```

`http://localhost:3000` adresini açın. İlk cevap yavaş olabildiği için kayıttan önce bir soru sorun, sonra sayfayı yenileyin. Ekranda kişisel sekme ve bildirim kalmasın.

## Akış

| Süre | Ekranda | Anlatım |
|---|---|---|
| 0:00 | Açılış ekranı | "Üniversite kuralları yüzlerce belgeye dağılmış durumda. Bu sistem soruları o belgelerden, kaynağını göstererek cevaplıyor. Dil modeli kendi bilgisayarımda çalışıyor." |
| 0:20 | **"Yaz okulunda kaydolduğum dersi sonradan bırakabilir miyim, param iade edilir mi?"** Karşılaştırma açık | "Aynı model, solda belgelerle, sağda belgesiz. Belgesiz cevap kısmi iade uyduruyor. Belgelere göre ders bırakılamaz ve iade yapılmaz." |
| 1:00 | Kaynak kartı, alıntı, belge linki; sarı uyarı | "Her bilgi belgeye bağlı. Kaynağın güncelliği doğrulanamadıysa sistem bunu saklamıyor." |
| 1:20 | **"2026-2027 bahar döneminde lisans bitirme projesini en geç ne zaman teslim etmeliyim?"** Karşılaştırma kapalı | "Takvimde aynı işlem her dönem tekrar ediyor. Sistem doğru dönemi buluyor: 10 Mayıs 2027." |
| 1:40 | **"Yüksek lisans tez savunma sınavı kaç dakika sürer?"**, ardından **"Peki doktorada?"** | "Devam sorusunu önceki soruya bakarak tamamlıyor. Yönetmelik bu süreyi yalnızca yüksek lisans için yazıyor; sistem doktora için uydurmuyor, belgelerde olmadığını söylüyor." |
| 2:15 | README, Sonuçlar tablosu | "Ayarda kullanmadığım 33 soruda RAG 23, aynı modelin belgesiz hali 0 tam doğru cevap verdi. Yaklaşık üç cevaptan birinde hâlâ bir yanlış bilgi var." |
| 2:40 | Chunking ve kaynak doğrulama satırları | "Maddeye göre bölmek, büyük sabit parçalardan belirgin biçimde iyi çıktı. Modelin kendi cevabını denetlemesi ise işe yaramadı; bu sonucu da raporladım." |

Karşılaştırma mobil genişlikte alt alta görünür; anlatımdaki "solda, sağda" geniş ekran içindir.

## Gelebilecek sorular

- **Neden daha büyük bir model değil?** Hedef, 8 GB ekran kartında ücretsiz ve yerel çalışmasıydı.
- **%70 yeterli mi?** Tek başına değil. Bu yüzden her cevap kaynağını gösterir ve gerektiğinde uyarı verir.
- **Sonuç ne kadar kesin?** 33 soruda %70'in %95 güven aralığı %53-83. RAG ile belgesiz model arasındaki fark ise açık.
- **Puanları kim verdi?** Cevaplar tek tek okunarak puanlandı ve resmî kaynaklarla kontrol edildi. Bağımsız bir insan puanlayıcı yok; bu bir sınırlılık.
