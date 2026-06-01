import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import os


class Visualizer:
    PALETTE = {
        "Turistik":  "#E74C3C",
        "Müdavim":   "#2980B9",
        "Karma":     "#27AE60",
        "Kış":       "#5DADE2",
        "İlkbahar":  "#58D68D",
        "Yaz":       "#F39C12",
        "Sonbahar":  "#E59866",
    }

    def __init__(self, results: dict, output_dir: str = "data/output/plots"):
        self.results    = results
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        plt.rcParams.update({
            "font.family":    "DejaVu Sans",
            "axes.spines.top":    False,
            "axes.spines.right":  False,
            "figure.dpi":         150,
        })

    def _save(self, fig, filename: str) -> str:
        path = os.path.join(self.output_dir, filename)
        fig.savefig(path, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f"Grafik kaydedildi: {path}")
        return path

    def plot_capacity_growth(self) -> str:
        df = self.results.get("kapasite_artisi")
        if df is None or df.empty:
            raise ValueError("Kapasite artışı verisi bulunamadı.")

        top15 = df.nlargest(15, "YUZDE_DEGISIM")
        fig, ax = plt.subplots(figsize=(12, 7))
        colors = ["#E74C3C" if x > 0 else "#2980B9" for x in top15["YUZDE_DEGISIM"]]
        bars = ax.barh(top15["ISTASYON_ADI"], top15["YUZDE_DEGISIM"], color=colors, edgecolor="white", height=0.6)

        for bar, val in zip(bars, top15["YUZDE_DEGISIM"]):
            ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                    f"%{val:+.1f}", va="center", fontsize=9)

        ilk = int(top15["ILK_YIL_LABEL"].iloc[0])
        son = int(top15["SON_YIL_LABEL"].iloc[0])
        ax.set_title(f"İskele Kapasite Artışı ({ilk}–{son})\nYüzde Değişim – İlk 15 İskele",
                     fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Yüzde Değişim (%)", fontsize=11)
        ax.axvline(0, color="gray", linewidth=0.8, linestyle="--")
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"%{x:.0f}"))
        fig.tight_layout()
        return self._save(fig, "kapasite_artisi.png")

    def plot_seasonal_trend(self) -> str:
        df = self.results.get("mevsimsel_analiz")
        if df is None or df.empty:
            raise ValueError("Mevsimsel analiz verisi bulunamadı.")

        fig, ax = plt.subplots(figsize=(11, 6))
        for mevsim, grp in df.groupby("MEVSIM"):
            color = self.PALETTE.get(mevsim, None)
            ax.plot(grp["YIL"], grp["TOPLAM_YOLCU"] / 1e6,
                    marker="o", linewidth=2.2, markersize=6,
                    label=mevsim, color=color)
            for _, row in grp.iterrows():
                ax.annotate(f"{row['TOPLAM_YOLCU']/1e6:.1f}M",
                            (row["YIL"], row["TOPLAM_YOLCU"] / 1e6),
                            textcoords="offset points", xytext=(0, 8),
                            ha="center", fontsize=8, color=color)

        ax.set_title("Mevsimsel Yolcu Sayısı Değişimi (Yıllara Göre)",
                     fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Yıl", fontsize=11)
        ax.set_ylabel("Toplam Yolcu (Milyon)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}M"))
        ax.legend(title="Mevsim", fontsize=10)
        ax.set_xticks(df["YIL"].unique())
        fig.tight_layout()
        return self._save(fig, "mevsimsel_trend.png")

    def plot_tourist_vs_regular(self) -> str:
        df = self.results.get("turistik_mudavim")
        if df is None or df.empty:
            raise ValueError("Turistik/müdavim verisi bulunamadı.")

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        # Sol: pasta grafik – kategori dağılımı
        kategori_counts = df["KATEGORI"].value_counts()
        colors = [self.PALETTE.get(k, "#95A5A6") for k in kategori_counts.index]
        wedges, texts, autotexts = axes[0].pie(
            kategori_counts.values,
            labels=kategori_counts.index,
            colors=colors,
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
        )
        for at in autotexts:
            at.set_fontsize(11)
            at.set_fontweight("bold")
        axes[0].set_title("İskele Kategori Dağılımı", fontsize=13, fontweight="bold")

        # Sağ: kutu grafik – yaz vs kış ortalama yolcu
        top20 = df.nlargest(20, "YILLIK_ORT")
        x = range(len(top20))
        width = 0.35
        axes[1].bar([i - width / 2 for i in x], top20["YAZ_ORT"] / 1e3,
                    width=width, label="Yaz Ort.", color="#F39C12", edgecolor="white")
        axes[1].bar([i + width / 2 for i in x], top20["KIS_ORT"] / 1e3,
                    width=width, label="Kış Ort.", color="#5DADE2", edgecolor="white")
        axes[1].set_xticks(list(x))
        axes[1].set_xticklabels(top20["ISTASYON_ADI"], rotation=45, ha="right", fontsize=8)
        axes[1].set_ylabel("Ortalama Yolcu (Bin)", fontsize=11)
        axes[1].set_title("En Yoğun 20 İskele: Yaz vs Kış Ort.", fontsize=13, fontweight="bold")
        axes[1].legend(fontsize=10)
        axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}K"))

        fig.suptitle("Turistik vs Müdavim İskele Analizi", fontsize=15, fontweight="bold", y=1.02)
        fig.tight_layout()
        return self._save(fig, "turistik_mudavim.png")

    def plot_yearly_totals(self) -> str:
        df = self.results.get("yillik_toplam")
        if df is None or df.empty:
            raise ValueError("Yıllık toplam verisi bulunamadı.")

        fig, ax = plt.subplots(figsize=(9, 5))
        bars = ax.bar(df["YIL"].astype(str), df["TOPLAM_YOLCU"] / 1e6,
                      color="#2980B9", edgecolor="white", width=0.55)
        for bar, val in zip(bars, df["TOPLAM_YOLCU"]):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                    f"{val/1e6:.1f}M", ha="center", fontsize=10, fontweight="bold")

        ax.set_title("Yıllık Toplam Yolcu Sayısı", fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Yıl", fontsize=11)
        ax.set_ylabel("Toplam Yolcu (Milyon)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}M"))
        fig.tight_layout()
        return self._save(fig, "yillik_toplam.png")

    def plot_heatmap(self) -> str:
        df = self.results.get("aylik_trend")
        if df is None or df.empty:
            raise ValueError("Aylık trend verisi bulunamadı.")

        pivot = df.pivot(index="AY", columns="YIL", values="TOPLAM_YOLCU") / 1e6
        ay_labels = ["Oca", "Şub", "Mar", "Nis", "May", "Haz",
                     "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
        pivot.index = [ay_labels[i - 1] for i in pivot.index]

        fig, ax = plt.subplots(figsize=(10, 6))
        sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrRd",
                    linewidths=0.5, ax=ax,
                    cbar_kws={"label": "Yolcu Sayısı (Milyon)"})
        ax.set_title("Aylık Yolcu Yoğunluğu Isı Haritası (Milyon)", fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Yıl", fontsize=11)
        ax.set_ylabel("Ay", fontsize=11)
        fig.tight_layout()
        return self._save(fig, "aylik_heatmap.png")

    def plot_top_stations(self) -> str:
        df = self.results.get("en_yogun_iskeleler")
        if df is None or df.empty:
            raise ValueError("En yoğun iskeleler verisi bulunamadı.")

        fig, ax = plt.subplots(figsize=(11, 6))
        palette = sns.color_palette("Blues_r", len(df))
        bars = ax.bar(df["ISTASYON_ADI"], df["TOPLAM_YOLCU"] / 1e6,
                      color=palette, edgecolor="white")

        for bar, val in zip(bars, df["TOPLAM_YOLCU"]):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                    f"{val / 1e6:.1f}M", ha="center", fontsize=8.5, fontweight="bold")

        # Hizalamaya dikkat: Bu satırlar 'def'in 2 tık (8 boşluk) içerisinde olmalı
        ax.set_xticks(range(len(df["ISTASYON_ADI"])))
        ax.set_xticklabels(df["ISTASYON_ADI"], rotation=40, ha="right", fontsize=9)

        ax.set_title("En Yoğun 10 İskele (5 Yıl Toplam Yolcu)", fontsize=14, fontweight="bold", pad=15)
        ax.set_ylabel("Toplam Yolcu (Milyon)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}M"))

        fig.tight_layout()
        return self._save(fig, "en_yogun_iskeleler.png")

    def generate_all(self) -> dict:
        print("\nGrafikler oluşturuluyor...")
        paths = {}
        tasks = [
            ("kapasite_artisi",    self.plot_capacity_growth),
            ("mevsimsel_trend",    self.plot_seasonal_trend),
            ("turistik_mudavim",   self.plot_tourist_vs_regular),
            ("yillik_toplam",      self.plot_yearly_totals),
            ("aylik_heatmap",      self.plot_heatmap),
            ("en_yogun_iskeleler", self.plot_top_stations),
        ]
        for key, func in tasks:
            try:
                paths[key] = func()
            except Exception as e:
                print(f"[UYARI] '{key}' grafiği oluşturulamadı: {e}")
        print(f"{len(paths)}/{len(tasks)} grafik başarıyla oluşturuldu.")
        return paths
