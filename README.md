# RAG Tabanlı Akademik Bilgi ve Öğrenci Destek Sistemi

Üniversite yönetmelikleri, akademik takvimler ve diğer resmî belgeler üzerinden öğrenci sorularını **kaynak göstererek** cevaplamayı hedefleyen bir RAG (Retrieval-Augmented Generation) sistemi. Proje, farklı chunking, retrieval, reranking ve halüsinasyon azaltma yöntemlerini deneysel olarak karşılaştırır.

> **Durum:** Geliştirme aşamasında. Veri toplama, metin çıkarma, otomatik güncelleme ve kaynaklı soru-cevabın ilk sürümü çalışıyor; ölçüm ve arayüz henüz yok.

## Öne çıkan özellikler

- **Kaynaklı cevap:** Her cevap belgeye, maddeye ve sayfaya bağlanır; bilgi belgelerde yoksa bunu söyler.
- **Güncel kalan bilgi tabanı:** Üniversite sitesini düzenli olarak kontrol edip yalnızca yeni ve değişen belgeleri işler ([ayrıntı](#bilgi-tabanını-güncel-tutma)).
- **Güncellik farkındalığı:** Belgeler `guncel`, `eski` veya `belirsiz` olarak etiketlenir; güncel olan aramada öne çıkar, eski kaynak kullanılırsa kullanıcı uyarılır.
- **Yerel çalışma:** Dil modeli ve embedding kendi bilgisayarınızda çalışır, ücretli API gerekmez.

## Araştırma soruları

1. Chunking stratejisi RAG tabanlı akademik soru cevaplamayı nasıl etkiler?
2. Reranking retrieval kalitesini anlamlı biçimde iyileştirir mi?
3. Kaynak doğrulama halüsinasyonu azaltır mı?
4. Retrieval doğruluğu ile cevap kalitesi arasındaki ilişki nedir?

## Planlanan mimari

```mermaid
flowchart LR
    A[Resmî belgeler] --> B[Metin çıkarma]
    B --> C[Chunking]
    C --> D[Embedding: bge-m3]
    D --> E[(Qdrant)]
    Q[Soru] --> R[Retrieval]
    E --> R
    R --> K[Reranking]
    K --> L[LLM: Ollama]
    L --> V[Kaynak doğrulama]
    V --> Y[Kaynaklı cevap]
```

## Teknolojiler

| Katman | Araç |
|---|---|
| LLM | Ollama, `qwen3:8b` |
| Embedding | BAAI/bge-m3 |
| Vektör veritabanı | Qdrant |
| İlişkisel veritabanı | PostgreSQL 16 |
| Backend | Python 3.13, FastAPI (planlı) |
| Arayüz | Next.js (planlı) |

## Kurulum

Gerekenler: Python 3.13, Docker Desktop, [Ollama](https://ollama.com).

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
- [ ] Veri toplama (diğer bölümlerin ders katalogları)
- [x] Metin çıkarma ve temizleme
- [x] Kaynaklı soru-cevap (ilk sürüm)
- [x] Değişen belgeleri bulan güncelleme aracı
- [ ] Test seti
- [ ] Baseline: RAG'siz LLM ve temel RAG
- [ ] Chunking, embedding, retrieval ve reranking deneyleri
- [ ] Kaynak doğrulama
- [ ] API ve web arayüzü
- [ ] Değerlendirme ve rapor

## Teknik kararlar

| Karar | Gerekçe |
|---|---|
| Qdrant | Hibrit aramayı destekler, Docker ile kolay kurulur |
| bge-m3 | Çok dilli, 1024 boyutlu vektör üretir |
| Ollama ile yerel LLM | API maliyeti yok, deneyler aynı modelle tekrarlanabilir |
