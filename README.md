# RAG Tabanlı Akademik Bilgi ve Öğrenci Destek Sistemi

Üniversite yönetmelikleri, akademik takvimler ve diğer resmî belgeler üzerinden öğrenci sorularını **kaynak göstererek** cevaplamayı hedefleyen bir RAG (Retrieval-Augmented Generation) sistemi. Proje, farklı chunking, retrieval, reranking ve halüsinasyon azaltma yöntemlerini deneysel olarak karşılaştırır.

> **Durum:** Geliştirme aşamasında. Altyapı ve veri toplama scriptleri hazır, soru-cevap sistemi henüz yok.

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

## Yol haritası

- [x] Geliştirme ortamı
- [ ] Veri toplama (son kontroller)
- [x] Metin çıkarma ve temizleme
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
