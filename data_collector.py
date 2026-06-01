import requests
import pandas as pd
import os
from io import BytesIO


class DataCollector:
    DATASET_ID = "istanbul-deniz-iskeleleri-yolcu-sayilari"
    CKAN_BASE  = "https://data.ibb.gov.tr/api/3/action"

    RESOURCE_IDS = {
        2021: "634727f0-dadf-40fb-a359-c4c4eeb40ee0",
        2022: "6fbdd928-8c37-43a4-8e6a-ba0fa7f767fb",
        2023: "994e619c-9efa-4ce9-853e-7828502bf9f7",
        2024: "00686466-bb9f-4e32-897a-0c7efeb31686",
        2025: "569932a5-96c3-455c-ba57-31893965af12",
    }

    def __init__(self, save_dir: str = "data/raw"):
        self.save_dir = save_dir
        os.makedirs(self.save_dir, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "IBB-OOP-Project/1.0"})

    def _get_download_url(self, resource_id: str) -> str:
        url    = f"{self.CKAN_BASE}/resource_show"
        params = {"id": resource_id}
        try:
            resp = self.session.get(url, params=params, timeout=30)
            resp.raise_for_status()
            result = resp.json()
            if result.get("success"):
                return result["result"]["url"]
            raise ValueError(f"CKAN API başarısız: {result.get('error')}")
        except requests.RequestException as e:
            raise ConnectionError(f"API'ye bağlanılamadı: {e}")

    def fetch_year(self, year: int) -> pd.DataFrame:
        if year not in self.RESOURCE_IDS:
            raise ValueError(f"Desteklenmeyen yıl: {year}. Geçerli: {list(self.RESOURCE_IDS.keys())}")

        resource_id  = self.RESOURCE_IDS[year]
        download_url = self._get_download_url(resource_id)

        try:
            resp = self.session.get(download_url, timeout=60)
            resp.raise_for_status()
        except requests.RequestException as e:
            raise ConnectionError(f"{year} verisi indirilemedi: {e}")

        for enc in ("utf-8", "utf-8-sig", "latin-1", "cp1254"):
            try:
                df = pd.read_csv(BytesIO(resp.content), encoding=enc, sep=",")
                df["YIL_KONTROL"] = year
                print(f"[{year}] {len(df)} satır çekildi ({enc}).")
                return df
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue

        raise ValueError(f"{year} CSV dosyası okunamadı.")

    def fetch_all(self) -> pd.DataFrame:
        frames = []
        for year in self.RESOURCE_IDS:
            try:
                frames.append(self.fetch_year(year))
            except Exception as e:
                print(f"[UYARI] {year} yılı atlandı: {e}")

        if not frames:
            raise RuntimeError("Hiçbir yıldan veri çekilemedi. İnternet bağlantısını kontrol edin.")

        combined = pd.concat(frames, ignore_index=True)
        print(f"\nToplam {len(combined)} satır, {len(frames)} yıl başarıyla birleştirildi.")
        return combined

    def save_raw(self, df: pd.DataFrame, filename: str = "ham_veri.csv") -> str:
        path = os.path.join(self.save_dir, filename)
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"Ham veri kaydedildi: {path}")
        return path
