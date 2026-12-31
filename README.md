# RAG Tabanlı Akademik Bilgi ve Öğrenci Destek Sistemi

Üniversite yönetmelikleri, akademik takvimler ve diğer resmî belgeler üzerinden öğrenci sorularını **kaynak göstererek** cevaplamayı hedefleyen bir RAG (Retrieval-Augmented Generation) sistemi. Proje, farklı chunking, retrieval, reranking ve halüsinasyon azaltma yöntemlerini deneysel olarak karşılaştırır.

> **Durum:** Sistem uçtan uca çalışıyor, planlanan deneyler tamamlandı. Son ölçümde, ayarda kullanılmamış 33 soruda RAG 23 (%70), aynı modelin belgesiz hali 0 tam doğru cevap verdi ([ayrıntı](eval/RESULTS.md)).
>
> Bağımsız bir öğrenci projesidir, Doğuş Üniversitesinin resmî hizmeti değildir.

## Ekran görüntüleri

Aynı modelin belgelerle ve belgeler olmadan verdiği cevap. Doğrusu, yönetmeliğin 9. maddesindeki gibi 3 derstir:

![Belgeli ve belgesiz cevabın yan yana karşılaştırması](docs/images/karsilastirma.png)

| Açılış | Kaynaklı cevap | Belgelerde olmayan bilgi |
|---|---|---|
| ![Telefonda açılış ekranı ve örnek sorular](docs/images/telefon-acilis.png) | ![Telefonda alıntı ve güncellik etiketiyle cevap](docs/images/telefon-cevap.png) | ![Telefonda bilginin belgelerde olmadığını söyleyen cevap](docs/images/telefon-bulunamadi.png) |

## Öne çıkan özellikler

- **Kaynaklı cevap:** Her cevap belgeye, maddeye ve sayfaya bağlanır; bilgi belgelerde yoksa bunu söyler.
- **Güncel kalan bilgi tabanı:** Güncelleme aracı üniversite sitesini kontrol edip yalnızca yeni ve değişen belgeleri işler; istenirse haftalık ve dönemlik zamanlanabilir ([ayrıntı](#bilgi-tabanını-güncel-tutma)).
- **Hibrit arama:** Anlam araması (bge-m3) ile kelime araması (BM25) birleştirilir. Ölçümler: [eval/RESULTS.md](eval/RESULTS.md)
- **Güncellik farkındalığı:** Belgeler `guncel`, `eski` veya `belirsiz` olarak etiketlenir; güncel olan aramada öne çıkar, eski kaynak kullanılırsa kullanıcı uyarılır.
- **Yerel çalışma:** Dil modeli ve embedding kendi bilgisayarınızda çalışır, ücretli API gerekmez.

## Araştırma soruları

1. Chunking stratejisi RAG tabanlı akademik soru cevaplamayı nasıl etkiler?
2. Reranking retrieval kalitesini anlamlı biçimde iyileştirir mi?
3. Kaynak doğrulama halüsinasyonu azaltır mı?
4. Retrieval doğruluğu ile cevap kalitesi arasındaki ilişki nedir?

## Sonuçlar

Cevaplar tek tek okunarak puanlandı ve resmî kaynaklarla yeniden kontrol edildi; bağımsız bir insan puanlayıcı yok. Bütün ölçümler: [eval/RESULTS.md](eval/RESULTS.md)

**RAG ile aynı modelin belgesiz hali** (ayarda kullanılmamış iki soru seti, cevabı belgelerde olan sorular)

| | Final seti 1 (30 soru) | Final seti 2 (33 soru) |
|---|---|---|
| RAG, tam doğru | **18 (%60)** | **23 (%70)** |
| Düz LLM, tam doğru | 0 | 0 |
| RAG, en az bir yanlış bilgi | 11 (%37) | 10 (%30) |
| Düz LLM, en az bir yanlış bilgi | 22 (%73) | 23 (%70) |

**Araştırma sorularının cevapları** (geliştirme seti, cevabı belgelerde olan 88 soru)

| Soru | Bulgu |
|---|---|
| 1. Chunking | Aramayı belirgin etkiliyor: eşit metinde maddeye göre bölme 77, sabit 256, 512 ve 1024 token'lık parçalar 74, 64 ve 58 soruda bütün alıntıları buldu. Küçük parçalı ve mevcut dizin, benzer metin uzunluğunda cevap doğruluğunda eşit çıktı (68 ve 69) |
| 2. Reranking | Anlamlı kazanç görülmedi: 1 soru fazla, soru başına yaklaşık 16 saniye ek süre |
| 3. Kaynak doğrulama | Güvenilir değil: aynı model 17 hatalı cevabın 10'unu yakaladı, 74 hatasız cevabın 24'ünü de işaretledi |
| 4. Arama ve cevap | Gereken alıntıların hepsi bulunduğunda 77 sorunun 67'si (%87), bir kısmı eksik kaldığında 11 sorunun 5'i (%45) tam doğru |

## Sınırlılıklar

- Sonuçlar, 31.12.2026'da iki belgenin güncellik etiketi düzeltilmeden önceki dizinle ölçüldü ([ayrıntı](eval/RESULTS.md)).
- Final setleri küçük (30 ve 33 soru). İkincisinde %70'in %95 güven aralığı %53-83.
- Bağımsız bir insan puanlayıcı yok. Aynı cevaplar ikinci kez puanlandığında 106 sorunun 7'sinde puan değişti; kaynak kontrolünde 5 cevapta daha gözden kaçmış yanlış bilgi bulundu.
- Yaklaşık üç cevaptan birinde en az bir yanlış bilgi var; önemli işlemlerden önce ilgili birime danışılmalı.
- Hatalı cevapların çoğunda gereken metin modele ulaşıyor. Kalan sorun büyük ölçüde 8B modelin metni yorumlamasında.
- Sonuçlar tek üniversitenin belgelerine ve tek dil modeline dayanıyor.

## Nasıl çalışır?

**1. Bilgi tabanının hazırlanması**

```mermaid
flowchart LR
    A["Üniversite sitesi"] --> B["Tarayıcı<br/>robots.txt denetimi"]
    B --> C["Metin çıkarma<br/>PDF, Word, Excel, HTML"]
    C --> D["Güncellik etiketi<br/>güncel, eski, belirsiz"]
    D --> E["Belge yapısına göre bölme"]
    E --> F["Embedding<br/>bge-m3"]
    F --> G[("Qdrant")]
```

**2. Bir sorunun cevaplanması**

```mermaid
flowchart TD
    Q["Soru"] --> S["Devam sorusuysa<br/>tam soruya çevirme"]
    S --> R["Hibrit arama<br/>anlam + kelime"]
    G[("Qdrant")] --> R
    R --> P["Güncellik, dil, düzey ve<br/>birime göre sıralama"]
    P --> L["Cevap üretme<br/>Ollama, qwen3:8b"]
    L --> V["Denetim<br/>kaynak numarası, tarih, sayı, fiil zamanı"]
    V --> Y["Alıntı ve belge linkiyle cevap"]
    Y --> W["Web arayüzü"]
    Y --> K[("PostgreSQL<br/>cevap ve geri bildirim")]
```

## Teknolojiler

| Katman | Araç |
|---|---|
| LLM | Ollama, `qwen3:8b` |
| Embedding | BAAI/bge-m3 |
| Vektör veritabanı | Qdrant |
| İlişkisel veritabanı | PostgreSQL 16 |
| Backend | Python 3.13, FastAPI |
| Arayüz | Next.js 16, TypeScript, Tailwind CSS |

## Kurulum

Gerekenler: Python 3.13, Node.js, Docker Desktop, [Ollama](https://ollama.com).

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env   # değerleri doldurun
docker compose up -d
ollama pull qwen3:8b
ollama pull bge-m3

python backend\check_setup.py
```

### Örnek veriyle denemek

Repoda 10 belge hazırdır ([liste](sample_data/README.md)); belge toplamadan sistemi denemek için yeterlidir:

```powershell
python scripts\build_index.py --sample
```

Örneğin "Tek ders sınavına kimler girebilir?" sorulabilir. Ders içerikleri, duyurular ve diğer belgeler bu sette yoktur; ölçüm sonuçları bütün belgelerle alınmıştır. Tam dizin kuruluysa komut hiçbir şeyi değiştirmeden durur.

### API ve arayüzü Docker ile açmak

```powershell
docker compose --profile app up -d --build   # http://localhost:3000
```

Bu komut Qdrant, PostgreSQL, API ve arayüzü birlikte başlatır. Ollama ekran kartını kullanabilmesi için bilgisayarda çalışır. `--profile app` yazılmazsa yalnızca iki veritabanı açılır. Soru sormadan önce örnek veri yüklenmeli veya aşağıdaki veri toplama, metin çıkarma ve dizin kurma adımları tamamlanmalıdır.

## Veri toplama

```powershell
python scripts\crawl_site.py --max-urls 30   # deneme
python scripts\crawl_site.py                 # tam tarama, kaldığı yerden devam eder
```

Tarayıcı `robots.txt` kurallarını denetler, istekler arasında 1,5 saniye bekler ve giriş gerektiren sistemleri atlar. Toplanan belgeler repoya dahil değildir.

## Metin çıkarma

```bash
python scripts/extract_text.py
```

İndirilen PDF, Word, Excel ve HTML dosyalarını yapısı korunmuş metne çevirir: yönetmelikler maddelere, takvimler tarihli kayıtlara ayrılır. Her belgeye güncellik etiketi (`guncel`, `eski`, `belirsiz`) verilir. Menüler ve tekrarlar temizlenir, kişi listesi içeren belgeler kapsam dışı bırakılır.

## Soru sorma

```powershell
python scripts\build_index.py                 # parçaları Qdrant'a yükler; yalnızca değişenleri işler
python scripts\ask.py "Çift anadal için ortalama kaç olmalı?"
```

Cevabın altında, dayandığı cümleler ve belgenin ilgili yerini açan link gösterilir (PDF'te sayfa, web sayfasında cümle). Model alıntıyı yazmaz, yalnızca kaynaktaki cümlenin numarasını seçer; metin doğrudan belgeden alınır. Cevaptaki tarih, yüzde ve ortalamalar kaynaklarla karşılaştırılır; kaynakta geçmeyen değer varsa cevap alıntılardan yeniden yazılır.

Cevapta kullanılmayan yakın belgeler, en fazla üç tane, "ilgili olabilecek belgeler" olarak ayrıca listelenir. Belgelerde cevap yoksa bu açıkça söylenir.

## API

```powershell
uvicorn backend.api.main:app --host 127.0.0.1 --port 8000   # belgeleri: http://127.0.0.1:8000/docs
```

| Uç nokta | Görevi |
|---|---|
| `POST /ask` | Soruyu cevaplar. `mode: "plain"` belgeler olmadan cevap verir (karşılaştırma için) |
| `GET /answers/{id}` | Kaydedilmiş cevabı getirir |
| `POST /answers/{id}/feedback` | Cevabın işe yarayıp yaramadığını kaydeder |
| `GET /health` | Ollama, Qdrant ve PostgreSQL durumunu gösterir |

Sorular ve cevaplar yerel PostgreSQL veritabanında saklanır; IP adresi veya kullanıcı kimliği tutulmaz. Veritabanı kapalıysa sistem cevap vermeye devam eder, yalnızca kayıt yapılmaz.

## Web arayüzü

API açıkken ayrı bir terminalde:

```powershell
cd frontend
npm install
npm run dev   # http://localhost:3000
```

Cevap; alıntıları, belge linkleri, güncellik etiketi ve ilgili belgelerle birlikte gösterilir. "Belgesiz cevapla karşılaştır" seçeneği aynı modelin belgeler olmadan verdiği cevabı yanına koyar. API başka bir adresteyse `API_URL` ortam değişkeniyle belirtilir.

"Peki yandal için?" gibi devam soruları bir önceki soruya bakılarak tamamlanır; sistemin soruyu nasıl anladığı cevabın üstünde yazar.

## Bilgi tabanını güncel tutma

```powershell
python scripts\update_site.py                 # haftalık: duyuru, takvim, yönetmelik, ücret, öğrenci işleri
python scripts\update_site.py --full          # dönem başı: kapsamdaki bütün sayfalar ve ders katalogları
python scripts\update_site.py --approve all   # bekleyen yönetmelikleri yürürlüğe alır
```

1. Sayfalar kayıtlı sürümleriyle **metin düzeyinde** karşılaştırılır; menü ve sayfa kodu farkları değişiklik sayılmaz.
2. Yalnızca yeni ve değişen belgeler indirilir, etiketlenir ve yeniden indekslenir.
3. Eski sürümler silinmez: dosyalar `eski` olarak etiketlenir, web sayfalarının önceki hali arşivde kalır. Art arda üç kontrolde ve en az iki hafta boyunca bulunamayan sayfa kaldırılmış sayılır.
4. Yeni veya değişen yönetmelik dosyaları **onay verilene kadar** cevaplarda kullanılmaz.
5. Her çalıştırma `data/updates/` altına bir rapor yazar.

İlk çalıştırmada 523 sayfa 18 dakikada kontrol edildi ve akademik takvimde değişen yatay geçiş başvuru tarihleri yakalandı.

Dönem başı kontrolü ayrıca her programın ders kataloğunu yeniden indirir, önceki dönemi arşivler ve müfredattaki farkları raporlar.

İki kontrol de istenirse kendiliğinden çalışabilir: haftalık olan her pazartesi, dönemlik olan 15 Eylül ve 15 Şubat'ta. **Varsayılan olarak ikisi de kapalıdır:**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\schedule_update.ps1 enable weekly   # veya: term
powershell -ExecutionPolicy Bypass -File scripts\schedule_update.ps1 disable weekly  # status ile durumu görülür
```

## Yol haritası

- [x] Geliştirme ortamı
- [x] Veri toplama (güncel programların ders katalogları dahil)
- [x] Metin çıkarma ve temizleme
- [x] Kaynaklı soru-cevap (ilk sürüm)
- [x] Değişen belgeleri bulan güncelleme aracı
- [x] Test seti (106 soru; ilk 20'si elle onaylandı)
- [x] Hibrit arama ve reranking denemesi ([sonuçlar](eval/RESULTS.md))
- [x] API ve web arayüzü
- [x] RAG ve RAG'siz cevap doğruluğu ([sonuçlar](#sonuçlar))
- [x] Denemek için örnek veri ([sample_data](sample_data/README.md))
- [x] Cevap puanlarının resmî kaynaklarla kontrolü ([sonuçlar](eval/RESULTS.md))
- [x] Chunking ve embedding deneyleri ([sonuçlar](eval/RESULTS.md))
- [x] API ve arayüz için Docker paketi
- [x] Kaynak doğrulamanın halüsinasyona etkisinin ölçülmesi ([sonuçlar](eval/RESULTS.md))
- [ ] Demo videosu ([senaryo](docs/DEMO.md))

## Teknik kararlar

Karşılaşılan sorunlar, çözümler ve denemeler: [docs/PROJECT_LOG.md](docs/PROJECT_LOG.md)

| Karar | Gerekçe |
|---|---|
| Qdrant | Hibrit aramayı destekler, Docker ile kolay kurulur |
| bge-m3 | Çok dilli, 1024 boyutlu vektör üretir; mevcut hibrit ayarda 88 sorunun 77'sinde bütün alıntıları buldu (arctic-embed2 74, qwen3-embedding:0.6b 70) |
| Belgeleri madde ve bölüme göre bölmek | Yaklaşık eşit uzunlukta metinde 77 soru; sabit 256, 512 ve 1024 token'lık parçalarla 74, 64 ve 58 |
| Cevabı aynı modele denetletmemek | 12 hatalı cevabın 7'sini yakaladı, ama 79 hatasız cevabın 27'sini de işaretledi |
| Ollama'yı Docker dışında çalıştırmak | Ekran kartına ek ayar yapmadan erişir; API ve arayüz isteğe bağlı `app` profilinde |
| Ollama ile yerel LLM | API maliyeti yok, deneyler aynı modelle tekrarlanabilir |
| Modele 6 yerine 10 parça vermek | 88 soruda tam doğru cevap 60'tan 69'a (%78) çıktı; ayarda kullanılmamış 30 soruda 18 (%60); ikinci final setinde 6 parçalı önceki sürüm 26/33, 10 parçalı sürüm 23/33, yani kazanç orada doğrulanmadı; yalnızca parça sayısı değiştirilen kör karşılaştırmada 88 soruda 6 parça 66, 10 parça 72 doğru (p = 0,18), 10 kaldı (taslak puanlama, `eval/RESULTS.md`) |
| Kapsamı dosyanın durduğu siteden değil, belge başlığından okumak | Enstitü sitesinde duran genel Burs Yönergesi "yalnızca lisansüstü" sanılıyordu; düzeltmeyle 88 soruda doğru cevap 69'dan 71'e çıktı (taslak puanlama) |
| Takvim parçalarına dönem ve düzey yazmak, yerine yenisi gelen belgeyi göstermemek | Aynı işlem her dönem yinelendiği için model tarihleri karıştırıyordu |
