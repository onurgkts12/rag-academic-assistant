"""Kategori / karar önerisi: sadece URL yolu ve başlığa bakar (içeriğe bakmaz)."""
import re
import unicodedata
from urllib.parse import unquote

KATEGORILER = [
    "yonetmelik_yonerge", "akademik_takvim", "bolum_ders_icerigi", "ogrenci_isleri",
    "burs_ucret", "erasmus_degisim", "staj_kariyer", "kutuphane", "saglik_danismanlik",
    "kampus_ulasim_iletisim", "kulup_etkinlik", "form_dilekce", "sss_kilavuz", "duyuru",
    "haber_arsiv", "personel_akademik", "kurumsal_diger",
]


def _fold(s: str) -> str:
    s = (s or "").lower().replace("ı", "i")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


# (regex, kategori) — sırayla denenir, ilk eşleşen kazanır. URL + başlık birleşik metin üzerinde.
KURALLAR = [
    (r"yonetmelik|yonerge|mevzuat|usul-ve-esas|esaslar|regulation|directive|bylaw", "yonetmelik_yonerge"),
    (r"akademik-takvim|academic-calendar|onemli-tarihler|sinav-takvim|ders-programi|haftalik-program", "akademik_takvim"),
    (r"erasmus|degisim|exchange|farabi|mevlana|ikili-isbirligi|uluslararasi-ogrenci|international-student", "erasmus_degisim"),
    (r"burs|ucret|odeme|taksit|indirim|tuition|scholarship|fee", "burs_ucret"),
    (r"staj|kariyer|career|internship|mezun|is-ilan", "staj_kariyer"),
    (r"kutuphane|library", "kutuphane"),
    (r"saglik|psikolojik|danisma|rehberlik|engelli|counsel|health|disability", "saglik_danismanlik"),
    (r"dilekce|form(?:lar)?(?:$|[-/.])|basvuru-form|petition|\.docx?(?:$|\?)", "form_dilekce"),
    (r"sikca-sorulan|sss|kilavuz|rehber|guide|faq|nasil", "sss_kilavuz"),
    (r"kayit-kabul|kayit|ogrenci-isleri|ogrenci-dekanligi|ders-kayit|mezuniyet|yatay-gecis|dikey-gecis|"
     r"cift-anadal|yandal|taban-puan|tercih|registrar|admission|aday-ogrenci", "ogrenci_isleri"),
    (r"program(?:i|lar)?(?:$|[-/])|bolum|ders-icerik|mufredat|akts|ects|curriculum|course|fakulte|"
     r"yuksekokul|enstitu|faculty|department|akademik/", "bolum_ders_icerigi"),
    (r"iletisim|ulasim|yerleske|kampus|yemek|yurt|contact|campus|transport|dormitor", "kampus_ulasim_iletisim"),
    (r"kulup|topluluk|etkinlik|event|club|sosyal|spor", "kulup_etkinlik"),
    (r"duyuru|announcement", "duyuru"),
    (r"haber|gundemdekiler|news|medya|basin", "haber_arsiv"),
    (r"akademik-kadro|akademisyen|ozgecmis|kadro|faculty-member|atama|ilan|ihale|bap\b|proje", "personel_akademik"),
]

DEPO_KLASORLERI = re.compile(r"/(?:default-document-library|form-kutuphanesi|librariesprovider\d+)(?=/)", re.I)

HARIC_KALIPLARI = [
    (r"danisma[-_ ]*kurul(?:u|lari)[-_ ]*.*(?:toplanti|tutanak|tutanag)", "danışma kurulu tutanağı"),
    # Kişi adı içeren listeler: kişisel veri, bilgi tabanına alınmaz
    (r"(?:ogrenci|aday|asil|yedek|kazanan|basvuru|sinav|katilimci)[-_ ]*(?:isim[-_ ]*)?liste|appointment[-_ ]*list|student[-_ ]*list|"
     r"on[-_ ]*degerlendirme|degerlendirme[-_ ]*(?:tablosu|sonuc)|nihai[-_ ]*degerlendirme|yerlestirme[-_ ]*sonuc|"
     r"sonuc[-_ ]*(?:liste|tablo)|kazananlar", "kişi listesi (kişisel veri)"),
    (r"oz[-_ ]*degerlendirme[-_ ]*rapor|bildiri[-_ ]*(?:ozet|kitab)|abstract[-_ ]*book|teknik[-_ ]*sartname|ilan no", "rapor/bildiri/şartname"),
    (r"ihale|atama|akademik-kadro-ilan|personel-alim|bap\b|bilimsel-arastirma-proje|basin-kiti|basin-bulten", "personel/BAP/ihale/basın"),
    (r"/haberler/(19|20)\d\d|/news/(19|20)\d\d|arsiv|archive", "eski haber arşivi"),
    (r"akademik-kadro|akademisyen", "akademik personel listesi"),
    (r"/yasal-zorunluluklar/|kisisel-verilerin|cerez|gizlilik|erisilebilirlik|privacy|cookie", "yasal metin (öğrenci sorusu dışı)"),
]

DAHIL_KATEGORILER = {
    "yonetmelik_yonerge", "akademik_takvim", "bolum_ders_icerigi", "ogrenci_isleri", "burs_ucret",
    "erasmus_degisim", "staj_kariyer", "kutuphane", "saglik_danismanlik", "kampus_ulasim_iletisim",
    "form_dilekce", "sss_kilavuz",
}


def siniflandir(url: str, baslik: str = "", anchor: str = "") -> tuple[str, str, str]:
    """-> (onerilen_kategori, onerilen_karar, gerekce)"""
    # Türkçe karakterler adreste kodlu gelir (%C4%B0hale); dosya deposu klasörleri konu bildirmez
    url = DEPO_KLASORLERI.sub("/", unquote(url))
    metin = _fold(f"{url} {baslik} {anchor}")
    yol = _fold(re.sub(r"^https?://[^/]+", "", url))

    if re.search(r"akademik-kadro|academic-staff", yol):
        return "personel_akademik", "dahil", "akademik kadro: ders hocası/öğretim elemanı soruları için (kullanıcı kararı)"

    for kalip, neden in HARIC_KALIPLARI:
        if re.search(kalip, yol) or re.search(kalip, _fold(baslik)):
            kat = "haber_arsiv" if "haber" in neden else (
                "personel_akademik" if "personel" in neden or "akademik" in neden else "kurumsal_diger")
            return kat, "hariç", f"yol/başlık kalıbı: {neden}"

    for kalip, kat in KURALLAR:
        if re.search(kalip, metin):
            if kat in DAHIL_KATEGORILER:
                return kat, "dahil", f"yol/başlık anahtar sözcüğü → {kat}"
            if kat in ("duyuru", "kulup_etkinlik"):
                return kat, "kontrol_et", "duyuru/etkinlik: güncelliği ve öğrenciyle ilgisi belirsiz"
            if kat == "haber_arsiv":
                return kat, "hariç", "haber/medya sayfası"
            return kat, "kontrol_et", f"zayıf eşleşme → {kat}"
    if re.search(r"hakkimizda|about-us|kurumsal|yonetim|universitemiz|kalite", metin):
        return "kurumsal_diger", "kontrol_et", "kurumsal tanıtım sayfası"
    return "kurumsal_diger", "kontrol_et", "kural eşleşmedi"
