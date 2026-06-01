# İBB Deniz İskeleleri Yolcu Analizi — Proje Açıklaması

## Proje Genel Bakış
İstanbul Büyükşehir Belediyesi'nin açık veri portalından (data.ibb.gov.tr) deniz
iskelelerine ait 2021–2025 yolcu verileri API üzerinden çekilmekte, temizlenmekte,
analiz edilmekte ve hem Excel raporu hem de Streamlit arayüzüyle sunulmaktadır.

---

## Dosya Yapısı

```
proje/
├── data_collector.py   → API'den veri çekme
├── data_cleaner.py     → Veri temizleme ve dönüştürme
├── analyzer.py         → İstatistiksel analizler
├── excel_report.py     → Excel çıktı üretimi
├── visualizer.py       → Grafik oluşturma
├── automation.py       → Tüm adımları birleştiren pipeline
├── main.py             → Komut satırı giriş noktası
├── app.py              → Streamlit web arayüzü
├── requirements.txt    → Bağımlılıklar
└── data/
    ├── raw/            → Ham CSV dosyaları
    └── output/
        ├── temiz_veri.csv
        ├── ibb_deniz_iskeleleri_rapor_*.xlsx
        └── plots/      → PNG grafik dosyaları
```

---

## Sınıf Açıklamaları

### DataCollector (data_collector.py)
IBB CKAN API'sini kullanarak 5 yılın verisini indirir.

**Önemli özellikler:**
- `RESOURCE_IDS` dict'i: IBB portalındaki her yılın benzersiz kaynak ID'si
- `_get_download_url(resource_id)`: CKAN API'den `/resource_show` endpoint'i ile
  gerçek CSV indirme bağlantısını dinamik olarak alır. Bu sayede IBB URL'leri
  değişse bile kod bozulmaz.
- `fetch_year(year)`: Tek yıl indirir; UTF-8, UTF-8-sig, Latin-1, CP1254
  sırasıyla deneyerek Türkçe karakter sorunlarını çözer.
- `fetch_all()`: Tüm yılları döngüyle çeker; bir yıl başarısız olursa
  uyarı vererek diğerlerine devam eder (kısmi veri kaybını önler).
- `save_raw()`: Ham veriyi `data/raw/ham_veri.csv` olarak kaydeder.

**Hata yönetimi:**
- `requests.RequestException` → `ConnectionError` ile sarılır, anlamlı mesaj verilir.
- Desteklenmeyen yıl → `ValueError`.
- Tüm yıllar başarısız → `RuntimeError`.

---

### DataCleaner (data_cleaner.py)
Yöntem zinciri (method chaining) deseniyle çalışır; her metod `self`
döndürerek akıcı bir API sağlar.

**Adımlar (clean() içinde sırayla çalışır):**

1. `normalize_columns()`: Türkçe sütun isimlerini (Yıl, Otorite Adı…)
   sabit İngilizce anahtarlara (YIL, OTORITE_ADI…) çevirir.
   Eksik zorunlu sütun varsa `ValueError` fırlatır.

2. `fix_month()`: AY sütunu "Ocak"/"January" gibi string geliyorsa
   `MONTH_MAP` ile tamsayıya çevirir.

3. `fix_passenger_count()`: Nokta/virgüllü sayıları (1.234.567) temizler,
   negatif değerleri NaN yapar.

4. `drop_nulls()`: Zorunlu sütunlarda null olan satırları siler.

5. `drop_duplicates()`: (YIL, AY, ISTASYON, OTORITE) dörtlüsü aynı
   olan tekrar kayıtları kaldırır.

6. `normalize_station_names()`: İskele isimlerini büyük harfe, ASCII'ye
   çevirir (I/İ, G/Ğ vb.). Farklı yıllarda aynı iskelenin farklı
   yazılmış olması durumunda birleşmeyi sağlar.

7. `add_derived_columns()`: MEVSIM sütunu ekler (Kış/İlkbahar/Yaz/Sonbahar).

---

### Analyzer (analyzer.py)

**`capacity_growth()`**
İlk yıl (2021) ve son yılı (2025) karşılaştırarak yüzde değişimi hesaplar.
Formül: `(son - ilk) / ilk × 100`. Sıfıra bölme koruması `np.nan` ile sağlanır.

**`seasonal_analysis()`**
Mevsim × Yıl gruplamasıyla toplam yolcu sayılarını döndürür.
Mevsim sırası (Kış→Yaz) için numerik sıra sütunu eklenir.

**`seasonal_by_station()`**
Her iskele için mevsim başına ortalama yolcu hesaplar.
Hangi iskelede hangi mevsim yoğun olduğunu gösterir.

**`tourist_vs_regular()`**
Sınıflandırma mantığı:
- Aylık ortalama alınır.
- `oran = yaz_ort / (kış_ort + 1)` hesaplanır.
- `oran ≥ 1/0.35 (~2.86)` → **Turistik** (yazın çok kalabalık)
- `oran ≤ 0.65` → **Müdavim** (yıl boyu dengeli)
- Arada → **Karma**

**`yearly_totals()`, `top_stations()`, `monthly_trend()`**
Genel istatistik yardımcıları; Streamlit ve Excel için temel veri sağlar.

**`run_all()`**
Tüm analizleri tek çağrıyla çalıştırır, sonuçları key-value dict olarak döndürür.

---

### ExcelReport (excel_report.py)
`xlsxwriter` motorunu kullanır.

- `_add_summary_sheet()`: İlk sekme olarak 5 yıllık KPI özeti ekler.
- `_style_header()`: Koyu mavi başlık satırı, alternatif satır rengi,
  sayı formatlaması (1.234.567), otomatik sütun genişliği uygular.
- Her analiz sonucu ayrı bir sekmeye yazılır.
- Dosya adı zaman damgalıdır; üzerine yazma riski yoktur.

---

### Visualizer (visualizer.py)
`matplotlib` + `seaborn` ile 6 grafik üretir.

| Grafik | Tür | Açıklama |
|---|---|---|
| `kapasite_artisi.png` | Yatay bar | İlk 15 iskelede % değişim |
| `mevsimsel_trend.png` | Çizgi | Mevsim × yıl yolcu trendi |
| `turistik_mudavim.png` | Pasta + çift bar | Kategori dağılımı + yaz/kış karşılaştırması |
| `yillik_toplam.png` | Dikey bar | Yıllara göre toplam yolcu |
| `aylik_heatmap.png` | Isı haritası | Ay × yıl yoğunluk matrisi |
| `en_yogun_iskeleler.png` | Dikey bar | Top 10 iskele |

Tüm grafikler `data/output/plots/` klasörüne PNG olarak kaydedilir.

---

### Automation (automation.py)
Pipeline koordinatörüdür. `run_pipeline()` metodu 5 adımı sırayla çalıştırır
ve her adım başında numaralı başlık yazdırır. Bir adım kritikse (`RuntimeError`
fırlatır), sonrakiler çalışmaz. Excel ve grafik adımları kritik değildir;
hata olursa uyarı verip devam edilir.

**`run_pipeline()` dönüş değeri:**
```python
{
    "df_clean":   pd.DataFrame,  # Temiz veri
    "results":    dict,          # Tüm analiz sonuçları
    "excel_path": str,           # Excel dosyası yolu
    "plot_paths": dict,          # Grafik dosyası yolları
}
```

---

### main.py
Sadece `Automation.run_pipeline()` çağırır.
Komut satırından çalıştırmak için: `python main.py`

---

### app.py (Streamlit)
`@st.cache_data` ile veri önbelleğe alınır; tekrar yüklemede API çağrısı yapılmaz.
Eğer `temiz_veri.csv` varsa diskten okur, yoksa API'den çeker.

**Sekmeler:**
1. **Kapasite Artışı** — Tablo + Top 5 büyüyen/küçülen iskeleler
2. **Mevsimsel** — Çizgi grafik + pivot tablo
3. **Turistik/Müdavim** — Metrikler + filtreli tablo + açıklama
4. **Grafikler** — PNG'leri 2 sütunlu ızgara ile gösterir
5. **Excel** — Rapor oluştur + indirme butonu
6. **Veri** — Ham veri görüntüleyici + arama

Sidebar filtreleri (yıl, otorite, iskele) tüm sekmelere uygulanır.

---

## Kurulum ve Çalıştırma

```bash
# Bağımlılıkları kur
pip install -r requirements.txt

# Pipeline'ı çalıştır (veri çek + analiz + excel + grafikler)
python main.py

# Streamlit arayüzünü başlat
streamlit run app.py
```

---

## Teknik Gereklilikler Karşılama Tablosu

| Gereklilik | Nerede |
|---|---|
| API kullanımı | DataCollector — CKAN API + CSV download |
| Veri temizleme | DataCleaner — 7 adımlı temizlik |
| CSV/Excel kaydetme | DataCollector.save_raw() + ExcelReport.generate() |
| 3+ görselleştirme | Visualizer — 6 farklı grafik |
| Streamlit arayüzü | app.py — 6 sekme, sidebar filtreler |
| Hata yönetimi | Her sınıfta try-except + anlamlı mesajlar |
