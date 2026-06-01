import pandas as pd
import numpy as np


class Analyzer:
    TOURIST_RATIO_THRESHOLD  = 0.35
    REGULAR_RATIO_THRESHOLD  = 0.65

    def __init__(self, df: pd.DataFrame):
        if df is None or df.empty:
            raise ValueError("Analiz için boş DataFrame gönderilemez.")
        self.df = df.copy()

    def capacity_growth(self) -> pd.DataFrame:
        pivot = (
            self.df.groupby(["ISTASYON_ADI", "YIL"])["YOLCU_SAYISI"]
            .sum()
            .reset_index()
        )
        ilk_yil = pivot["YIL"].min()
        son_yil = pivot["YIL"].max()

        base = pivot[pivot["YIL"] == ilk_yil][["ISTASYON_ADI", "YOLCU_SAYISI"]].rename(
            columns={"YOLCU_SAYISI": "ILK_YIL"}
        )
        last = pivot[pivot["YIL"] == son_yil][["ISTASYON_ADI", "YOLCU_SAYISI"]].rename(
            columns={"YOLCU_SAYISI": "SON_YIL"}
        )

        merged = base.merge(last, on="ISTASYON_ADI", how="inner")
        merged["MUTLAK_ARTIS"]  = merged["SON_YIL"] - merged["ILK_YIL"]
        merged["YUZDE_DEGISIM"] = ((merged["SON_YIL"] - merged["ILK_YIL"]) / merged["ILK_YIL"].replace(0, np.nan) * 100).round(2)
        merged["ILK_YIL_LABEL"] = ilk_yil
        merged["SON_YIL_LABEL"] = son_yil
        return merged.sort_values("YUZDE_DEGISIM", ascending=False).reset_index(drop=True)

    def seasonal_analysis(self) -> pd.DataFrame:
        seasonal = (
            self.df.groupby(["MEVSIM", "YIL"])["YOLCU_SAYISI"]
            .sum()
            .reset_index()
            .rename(columns={"YOLCU_SAYISI": "TOPLAM_YOLCU"})
        )
        mevsim_sirasi = {"Kış": 1, "İlkbahar": 2, "Yaz": 3, "Sonbahar": 4}
        seasonal["MEVSIM_SIRA"] = seasonal["MEVSIM"].map(mevsim_sirasi)
        return seasonal.sort_values(["YIL", "MEVSIM_SIRA"]).reset_index(drop=True)

    def seasonal_by_station(self) -> pd.DataFrame:
        return (
            self.df.groupby(["ISTASYON_ADI", "MEVSIM"])["YOLCU_SAYISI"]
            .mean()
            .round()
            .reset_index()
            .rename(columns={"YOLCU_SAYISI": "ORT_YOLCU"})
            .sort_values(["ISTASYON_ADI", "ORT_YOLCU"], ascending=[True, False])
        )

    def tourist_vs_regular(self) -> pd.DataFrame:
        monthly = (
            self.df.groupby(["ISTASYON_ADI", "AY"])["YOLCU_SAYISI"]
            .mean()
            .reset_index()
        )

        def kategorize(grp):
            toplam  = grp["YOLCU_SAYISI"].sum()
            if toplam == 0:
                return pd.Series({"KATEGORI": "Belirsiz", "YILLIK_ORT": 0,
                                   "YAZ_ORT": 0, "KIS_ORT": 0, "MEVSIMSELLIK": 0})
            yaz_aylar = grp[grp["AY"].isin([6, 7, 8])]["YOLCU_SAYISI"].mean()
            kis_aylar = grp[grp["AY"].isin([12, 1, 2])]["YOLCU_SAYISI"].mean()
            oran = yaz_aylar / (kis_aylar + 1)

            if oran >= (1 / self.TOURIST_RATIO_THRESHOLD):
                kategori = "Turistik"
            elif oran <= self.REGULAR_RATIO_THRESHOLD:
                kategori = "Müdavim"
            else:
                kategori = "Karma"

            return pd.Series({
                "KATEGORI":      kategori,
                "YILLIK_ORT":    grp["YOLCU_SAYISI"].mean().round(),
                "YAZ_ORT":       round(yaz_aylar, 1),
                "KIS_ORT":       round(kis_aylar, 1),
                "MEVSIMSELLIK":  round(oran, 2),
            })

        result = monthly.groupby("ISTASYON_ADI").apply(kategorize, include_groups=False).reset_index()
        return result.sort_values("MEVSIMSELLIK", ascending=False).reset_index(drop=True)

    def yearly_totals(self) -> pd.DataFrame:
        return (
            self.df.groupby("YIL")["YOLCU_SAYISI"]
            .sum()
            .reset_index()
            .rename(columns={"YOLCU_SAYISI": "TOPLAM_YOLCU"})
        )

    def top_stations(self, n: int = 10) -> pd.DataFrame:
        return (
            self.df.groupby("ISTASYON_ADI")["YOLCU_SAYISI"]
            .sum()
            .reset_index()
            .rename(columns={"YOLCU_SAYISI": "TOPLAM_YOLCU"})
            .sort_values("TOPLAM_YOLCU", ascending=False)
            .head(n)
            .reset_index(drop=True)
        )

    def monthly_trend(self) -> pd.DataFrame:
        return (
            self.df.groupby(["YIL", "AY"])["YOLCU_SAYISI"]
            .sum()
            .reset_index()
            .rename(columns={"YOLCU_SAYISI": "TOPLAM_YOLCU"})
            .sort_values(["YIL", "AY"])
        )

    def run_all(self) -> dict:
        print("Analizler çalıştırılıyor...")
        results = {
            "kapasite_artisi":    self.capacity_growth(),
            "mevsimsel_analiz":   self.seasonal_analysis(),
            "iskele_mevsim":      self.seasonal_by_station(),
            "turistik_mudavim":   self.tourist_vs_regular(),
            "yillik_toplam":      self.yearly_totals(),
            "en_yogun_iskeleler": self.top_stations(10),
            "aylik_trend":        self.monthly_trend(),
        }
        print(f"{len(results)} analiz tamamlandı.")
        return results
