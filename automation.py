import pandas as pd
import os
from datetime import datetime

from data_collector import DataCollector
from data_cleaner   import DataCleaner
from analyzer       import Analyzer
from excel_report   import ExcelReport
from visualizer     import Visualizer


class Automation:
    def __init__(self, raw_dir: str = "data/raw", output_dir: str = "data/output"):
        self.raw_dir    = raw_dir
        self.output_dir = output_dir
        self.df_raw     = None
        self.df_clean   = None
        self.results    = None
        self.plot_paths = {}
        self.excel_path = None

    def _step(self, num: int, name: str):
        print(f"\n{'='*55}")
        print(f"  ADIM {num}: {name}")
        print(f"{'='*55}")

    def run_pipeline(self) -> dict:
        start = datetime.now()
        print(f"\n{'#'*55}")
        print(f"  IBB Deniz İskeleleri Analiz Pipeline'ı Başladı")
        print(f"  {start.strftime('%d.%m.%Y %H:%M:%S')}")
        print(f"{'#'*55}")

        self._step(1, "Veri Toplama (API)")
        try:
            collector    = DataCollector(save_dir=self.raw_dir)
            self.df_raw  = collector.fetch_all()
            collector.save_raw(self.df_raw)
        except Exception as e:
            raise RuntimeError(f"Veri toplama başarısız: {e}")

        self._step(2, "Veri Temizleme")
        try:
            cleaner       = DataCleaner(self.df_raw)
            self.df_clean = cleaner.clean()
            clean_path    = os.path.join(self.output_dir, "temiz_veri.csv")
            os.makedirs(self.output_dir, exist_ok=True)
            self.df_clean.to_csv(clean_path, index=False, encoding="utf-8-sig")
            print(f"Temiz veri kaydedildi: {clean_path}")
        except Exception as e:
            raise RuntimeError(f"Veri temizleme başarısız: {e}")

        self._step(3, "Analizler")
        try:
            analyzer     = Analyzer(self.df_clean)
            self.results = analyzer.run_all()
        except Exception as e:
            raise RuntimeError(f"Analiz başarısız: {e}")

        self._step(4, "Excel Raporu")
        try:
            reporter        = ExcelReport(self.results, output_dir=self.output_dir)
            self.excel_path = reporter.generate()
        except Exception as e:
            print(f"[UYARI] Excel raporu oluşturulamadı: {e}")

        self._step(5, "Grafikler")
        try:
            viz             = Visualizer(self.results, output_dir=os.path.join(self.output_dir, "plots"))
            self.plot_paths = viz.generate_all()
        except Exception as e:
            print(f"[UYARI] Grafikler oluşturulamadı: {e}")

        elapsed = (datetime.now() - start).seconds
        print(f"\n{'#'*55}")
        print(f"  Pipeline Tamamlandı — {elapsed} saniye")
        print(f"{'#'*55}\n")

        return {
            "df_clean":   self.df_clean,
            "results":    self.results,
            "excel_path": self.excel_path,
            "plot_paths": self.plot_paths,
        }

    def get_clean_data(self) -> pd.DataFrame:
        if self.df_clean is None:
            raise RuntimeError("Önce run_pipeline() çalıştırın.")
        return self.df_clean

    def get_results(self) -> dict:
        if self.results is None:
            raise RuntimeError("Önce run_pipeline() çalıştırın.")
        return self.results
