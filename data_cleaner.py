import pandas as pd
import numpy as np


class DataCleaner:
    COLUMN_MAP = {

        "Yıl": "YIL",
        "yıl": "YIL",
        "YIL": "YIL",
        "yil": "YIL",


        "Ay": "AY",
        "ay": "AY",
        "AY": "AY",


        "Otorite Adı": "OTORITE_ADI",
        "Otorite Adi": "OTORITE_ADI",
        "otorite_adi": "OTORITE_ADI",
        "OTORITE_ADI": "OTORITE_ADI",

        "İstasyon Adı": "ISTASYON_ADI",
        "Istasyon Adi": "ISTASYON_ADI",
        "istasyon_adi": "ISTASYON_ADI",
        "ISTASYON_ADI": "ISTASYON_ADI",


        "Yolcu Sayısı": "YOLCU_SAYISI",
        "Yolcu Sayisi": "YOLCU_SAYISI",
        "yolcu_sayisi": "YOLCU_SAYISI",
        "YOLCU_SAYISI": "YOLCU_SAYISI",
        "toplam_yolculuk_sayisi": "YOLCU_SAYISI"}

    REQUIRED_COLUMNS = ["YIL", "AY", "OTORITE_ADI", "ISTASYON_ADI", "YOLCU_SAYISI"]

    MONTH_MAP = {
        "Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4,
        "Mayıs": 5, "Haziran": 6, "Temmuz": 7, "Ağustos": 8,
        "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12,
        "January": 1, "February": 2, "March": 3, "April": 4,
        "May": 5, "June": 6, "July": 7, "August": 8,
        "September": 9, "October": 10, "November": 11, "December": 12,
"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
"7": 7, "8": 8, "9": 9, "10": 10, "11": 11, "12": 12,
"01": 1, "02": 2, "03": 3, "04": 4, "05": 5, "06": 6,
"07": 7, "08": 8, "09": 9,
    }

    SEASON_MAP = {1: "Kış", 2: "Kış", 3: "İlkbahar", 4: "İlkbahar",
                  5: "İlkbahar", 6: "Yaz", 7: "Yaz", 8: "Yaz",
                  9: "Sonbahar", 10: "Sonbahar", 11: "Sonbahar", 12: "Kış"}

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self._cleaning_log = []

    def _log(self, msg: str):
        print(f"  [Temizlik] {msg}")
        self._cleaning_log.append(msg)

    def normalize_columns(self) -> "DataCleaner":
        self.df.columns = [c.strip() for c in self.df.columns]
        self.df.rename(columns={c: self.COLUMN_MAP.get(c, c) for c in self.df.columns}, inplace=True)
        missing = [c for c in self.REQUIRED_COLUMNS if c not in self.df.columns]
        if missing:
            raise ValueError(f"Zorunlu sütunlar eksik: {missing}. Mevcut sütunlar: {list(self.df.columns)}")
        self._log("Sütun isimleri normalleştirildi.")
        return self

    def fix_month(self) -> "DataCleaner":


            self.df["AY"] = self.df["AY"].astype(str).str.strip()

            def convert(val):

                try:

                    num = int(float(val))
                    if 1 <= num <= 12:
                        return num
                except:
                    pass


                return self.MONTH_MAP.get(val)

            self.df["AY"] = self.df["AY"].apply(convert)


            self.df["AY"] = pd.to_numeric(self.df["AY"], errors="coerce")

            invalid = self.df["AY"].isna().sum()
            if invalid:
                self._log(f"{invalid} geçersiz ay değeri NaN yapıldı.")
            else:
                self._log("Tüm ay değerleri başarıyla eşleştirildi.")

            return self

    def fix_passenger_count(self) -> "DataCleaner":
        if self.df["YOLCU_SAYISI"].dtype == object:
            self.df["YOLCU_SAYISI"] = (
                self.df["YOLCU_SAYISI"]
                .str.replace(".", "", regex=False)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
        self.df["YOLCU_SAYISI"] = pd.to_numeric(self.df["YOLCU_SAYISI"], errors="coerce")
        negatif = (self.df["YOLCU_SAYISI"] < 0).sum()
        if negatif:
            self.df.loc[self.df["YOLCU_SAYISI"] < 0, "YOLCU_SAYISI"] = np.nan
            self._log(f"{negatif} negatif yolcu sayısı NaN yapıldı.")
        self._log("Yolcu sayısı sayısal tipe dönüştürüldü.")
        return self

    def drop_nulls(self) -> "DataCleaner":
        onceki = len(self.df)
        self.df.dropna(subset=self.REQUIRED_COLUMNS, inplace=True)
        sonraki = len(self.df)
        self._log(f"{onceki - sonraki} null satır silindi. Kalan: {sonraki}")
        return self

    def drop_duplicates(self) -> "DataCleaner":
        onceki = len(self.df)
        self.df.drop_duplicates(subset=["YIL", "AY", "ISTASYON_ADI", "OTORITE_ADI"], inplace=True)
        self._log(f"{onceki - len(self.df)} tekrarlanan satır silindi.")
        return self

    def normalize_station_names(self) -> "DataCleaner":
        self.df["ISTASYON_ADI"] = (
            self.df["ISTASYON_ADI"]
            .str.strip()
            .str.upper()
            .str.replace("İ", "I", regex=False)
            .str.replace("Ğ", "G", regex=False)
            .str.replace("Ü", "U", regex=False)
            .str.replace("Ş", "S", regex=False)
            .str.replace("Ö", "O", regex=False)
            .str.replace("Ç", "C", regex=False)
        )
        self.df["OTORITE_ADI"] = self.df["OTORITE_ADI"].str.strip().str.title()
        self._log("İstasyon ve otorite isimleri normalleştirildi.")
        return self

    def add_derived_columns(self) -> "DataCleaner":
        self.df["MEVSIM"] = self.df["AY"].map(self.SEASON_MAP)
        self.df["YIL"] = self.df["YIL"].astype(int)
        self.df["AY"]  = self.df["AY"].astype(int)
        self._log("Mevsim sütunu eklendi.")
        return self

    def clean(self) -> pd.DataFrame:
        print("\n--- Veri Temizleme Başladı ---")
        (self
         .normalize_columns()
         .fix_month()
         .fix_passenger_count()
         .drop_nulls()
         .drop_duplicates()
         .normalize_station_names()
         .add_derived_columns())
        print(f"--- Temizlik Tamamlandı: {len(self.df)} satır ---\n")
        return self.df.reset_index(drop=True)

    def get_log(self) -> list:
        return self._cleaning_log
