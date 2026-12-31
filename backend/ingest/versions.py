"""Güncelleme sırasında yerine yenisi gelen, kaldırılan veya onay bekleyen belgelerin kaydı."""
import json
from pathlib import Path

UPDATES = Path(__file__).resolve().parent.parent.parent / "data" / "updates"
PENDING_PATH = UPDATES / "pending.json"        # yeni belge kimliği -> onay bekleyen kayıt
SUPERSEDED_PATH = UPDATES / "superseded.json"  # eski belge kimliği -> yeni kimlik; kaldırıldıysa null

# Kuralların göremediği, belge okunarak verilen etiketler. Kimlik içerikten üretilir: dosya değişirse etiket kendiliğinden düşer
MANUAL_LABELS = {
    # Lisansüstü ücret iadesi (2021): iade kurallarını b018c22ad0ff (2026) değiştirdi. Bazı ayrıntılar (personel
    # yakını oranı gibi) yalnızca burada yazdığı için yeni_surum verilmez; verilseydi belge aramada hiç çıkmazdı
    "51f9ce354f4e": "eski",
    # Yabancı uyruklu öğrenci kabul yönergesi: Türkçe dosya siteden kalktı, aynı kararın İngilizcesi yayında
    "ffe5a973bbdf": "belirsiz",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    temporary.replace(path)


def active_rows(rows: list[dict], pending: dict, superseded: dict) -> list[dict]:
    """Onay bekleyenleri ve yerine yenisi gelen web sayfalarını çıkarır. Dosyaların eski sürümü kalır."""
    return [r for r in rows if r["sha256"][:12] not in pending
            and not (r["tur"] == "html" and superseded.get(r["sha256"][:12]))]


def apply_versions(docs: list[dict], superseded: dict) -> None:
    for d in docs:
        if d["id"] in superseded:
            d["guncellik"], d["yeni_surum"] = "eski", superseded[d["id"]]
        elif d["id"] in MANUAL_LABELS:
            d["guncellik"] = MANUAL_LABELS[d["id"]]
