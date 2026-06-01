import pandas as pd
import os
from datetime import datetime


class ExcelReport:
    SHEET_NAMES = {
        "kapasite_artisi":    "Kapasite Artışı",
        "mevsimsel_analiz":   "Mevsimsel Analiz",
        "iskele_mevsim":      "İskele-Mevsim",
        "turistik_mudavim":   "Turistik-Müdavim",
        "yillik_toplam":      "Yıllık Toplam",
        "en_yogun_iskeleler": "En Yoğun İskeleler",
        "aylik_trend":        "Aylık Trend",
    }

    def __init__(self, results: dict, output_dir: str = "data/output"):
        if not results:
            raise ValueError("Dışa aktarılacak analiz sonuçları boş.")
        self.results    = results
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def _style_header(self, worksheet, workbook, df: pd.DataFrame):
        header_fmt = workbook.add_format({
            "bold":     True,
            "bg_color": "#1F4E79",
            "color":    "#FFFFFF",
            "border":   1,
            "align":    "center",
            "valign":   "vcenter",
        })
        alt_fmt = workbook.add_format({"bg_color": "#EBF3FB", "border": 1})
        num_fmt = workbook.add_format({"num_format": "#,##0", "border": 1})

        for col_num, col_name in enumerate(df.columns):
            worksheet.write(0, col_num, col_name, header_fmt)

        for row_num in range(1, len(df) + 1):
            for col_num, col_name in enumerate(df.columns):
                val = df.iloc[row_num - 1, col_num]
                if isinstance(val, (int, float)) and col_name in ("YOLCU_SAYISI", "TOPLAM_YOLCU",
                                                                    "MUTLAK_ARTIS", "ILK_YIL",
                                                                    "SON_YIL", "YILLIK_ORT",
                                                                    "YAZ_ORT", "KIS_ORT", "ORT_YOLCU"):
                    fmt = num_fmt
                elif row_num % 2 == 0:
                    fmt = alt_fmt
                else:
                    fmt = None
                worksheet.write(row_num, col_num, val, fmt)

        for col_num, col_name in enumerate(df.columns):
            max_len = max(df[col_name].astype(str).map(len).max(), len(col_name)) + 3
            worksheet.set_column(col_num, col_num, min(max_len, 40))

    def _add_summary_sheet(self, writer):
        wb  = writer.book
        ws  = wb.add_worksheet("Özet")
        writer.sheets["Özet"] = ws

        title_fmt = wb.add_format({"bold": True, "font_size": 16, "color": "#1F4E79"})
        sub_fmt   = wb.add_format({"bold": True, "font_size": 11, "bg_color": "#BDD7EE"})
        val_fmt   = wb.add_format({"num_format": "#,##0", "font_size": 11})
        label_fmt = wb.add_format({"font_size": 11})

        ws.write("B2", "İBB Deniz İskeleleri Yolcu Analizi", title_fmt)
        ws.write("B3", f"Oluşturulma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}", label_fmt)
        ws.set_column("B:B", 35)
        ws.set_column("C:C", 20)

        row = 5
        ws.write(row, 1, "Metrik", sub_fmt)
        ws.write(row, 2, "Değer", sub_fmt)
        row += 1

        if "yillik_toplam" in self.results:
            df_yillik = self.results["yillik_toplam"]
            ws.write(row, 1, "Toplam Yolcu (5 Yıl)", label_fmt)
            ws.write(row, 2, int(df_yillik["TOPLAM_YOLCU"].sum()), val_fmt)
            row += 1
            ws.write(row, 1, "En Yüksek Yıl", label_fmt)
            best = df_yillik.loc[df_yillik["TOPLAM_YOLCU"].idxmax()]
            ws.write(row, 2, f"{int(best['YIL'])} ({int(best['TOPLAM_YOLCU']):,})", label_fmt)
            row += 1

        if "en_yogun_iskeleler" in self.results:
            df_top = self.results["en_yogun_iskeleler"]
            ws.write(row, 1, "En Yoğun İskele", label_fmt)
            ws.write(row, 2, df_top.iloc[0]["ISTASYON_ADI"], label_fmt)
            row += 1

        if "turistik_mudavim" in self.results:
            df_tur = self.results["turistik_mudavim"]
            for kat in ("Turistik", "Müdavim", "Karma"):
                sayi = (df_tur["KATEGORI"] == kat).sum()
                ws.write(row, 1, f"{kat} İskele Sayısı", label_fmt)
                ws.write(row, 2, sayi, val_fmt)
                row += 1

    def generate(self, filename: str = None) -> str:
        if filename is None:
            ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"ibb_deniz_iskeleleri_rapor_{ts}.xlsx"

        filepath = os.path.join(self.output_dir, filename)

        try:
            with pd.ExcelWriter(filepath, engine="xlsxwriter",
                                engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
                self._add_summary_sheet(writer)

                for key, df in self.results.items():
                    sheet_name = self.SHEET_NAMES.get(key, key[:31])
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    ws = writer.sheets[sheet_name]
                    self._style_header(ws, writer.book, df)

            print(f"Excel raporu oluşturuldu: {filepath}")
            return filepath

        except Exception as e:
            raise IOError(f"Excel dosyası yazılamadı: {e}")
