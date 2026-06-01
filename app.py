import streamlit as st
import pandas as pd
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from data_collector import DataCollector
from data_cleaner   import DataCleaner
from analyzer       import Analyzer
from excel_report   import ExcelReport
from visualizer     import Visualizer

st.set_page_config(
    page_title = "İBB Deniz İskeleleri Analizi",
    page_icon  = "⛴️",
    layout     = "wide",
)

CLEAN_CSV = "data/output/temiz_veri.csv"


@st.cache_data(show_spinner=False)
def load_or_fetch_data() -> pd.DataFrame:
    if os.path.exists(CLEAN_CSV):
        df = pd.read_csv(CLEAN_CSV)
        return df
    collector = DataCollector()
    df_raw    = collector.fetch_all()
    cleaner   = DataCleaner(df_raw)
    df_clean  = cleaner.clean()
    os.makedirs("data/output", exist_ok=True)
    df_clean.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    return df_clean


def render_sidebar(df: pd.DataFrame):
    st.sidebar.title("⛴️ Filtreler")
    yillar = sorted(df["YIL"].unique())
    secili_yillar = st.sidebar.multiselect("Yıl Seçin", yillar, default=yillar)

    otoriteler = ["Tümü"] + sorted(df["OTORITE_ADI"].unique().tolist())
    secili_otorite = st.sidebar.selectbox("Otorite", otoriteler)

    iskeleler = ["Tümü"] + sorted(df["ISTASYON_ADI"].unique().tolist())
    secili_iskele = st.sidebar.selectbox("İskele", iskeleler)

    filtered = df[df["YIL"].isin(secili_yillar)]
    if secili_otorite != "Tümü":
        filtered = filtered[filtered["OTORITE_ADI"] == secili_otorite]
    if secili_iskele != "Tümü":
        filtered = filtered[filtered["ISTASYON_ADI"] == secili_iskele]

    return filtered


def render_metrics(df: pd.DataFrame):
    col1, col2, col3, col4 = st.columns(4)
    toplam    = int(df["YOLCU_SAYISI"].sum())
    iskele_n  = df["ISTASYON_ADI"].nunique()
    en_yogun  = df.groupby("ISTASYON_ADI")["YOLCU_SAYISI"].sum().idxmax() if not df.empty else "-"
    yillik_ort = int(toplam / df["YIL"].nunique()) if df["YIL"].nunique() > 0 else 0

    col1.metric("Toplam Yolcu",       f"{toplam:,}")
    col2.metric("Aktif İskele Sayısı", iskele_n)
    col3.metric("En Yoğun İskele",    en_yogun)
    col4.metric("Yıllık Ort. Yolcu",  f"{yillik_ort:,}")


def render_tab_kapasite(df: pd.DataFrame):
    st.subheader("📈 Kapasite Artışı (İlk Yıl → Son Yıl)")
    analyzer = Analyzer(df)
    df_cap   = analyzer.capacity_growth()
    st.dataframe(df_cap, use_container_width=True, height=400)

    st.markdown("---")
    col1, col2 = st.columns(2)
    top5_artan  = df_cap.nlargest(5, "YUZDE_DEGISIM")[["ISTASYON_ADI", "YUZDE_DEGISIM"]]
    top5_azalan = df_cap.nsmallest(5, "YUZDE_DEGISIM")[["ISTASYON_ADI", "YUZDE_DEGISIM"]]
    col1.markdown("**En Çok Büyüyen 5 İskele**")
    col1.dataframe(top5_artan, use_container_width=True)
    col2.markdown("**En Çok Küçülen 5 İskele**")
    col2.dataframe(top5_azalan, use_container_width=True)


def render_tab_mevsim(df: pd.DataFrame):
    st.subheader("🌊 Mevsimsel Yolcu Değişimi")
    analyzer = Analyzer(df)
    df_mev   = analyzer.seasonal_analysis()

    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 5))
    PALETTE = {"Kış": "#5DADE2", "İlkbahar": "#58D68D", "Yaz": "#F39C12", "Sonbahar": "#E59866"}
    for mev, grp in df_mev.groupby("MEVSIM"):
        ax.plot(grp["YIL"], grp["TOPLAM_YOLCU"] / 1e6,
                marker="o", label=mev, color=PALETTE.get(mev), linewidth=2)
    ax.set_xlabel("Yıl")
    ax.set_ylabel("Toplam Yolcu (Milyon)")
    ax.legend()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    st.dataframe(df_mev.pivot(index="MEVSIM", columns="YIL", values="TOPLAM_YOLCU"),
                 use_container_width=True)


def render_tab_turistik(df: pd.DataFrame):
    st.subheader("🧳 Turistik vs Müdavim İskele Analizi")
    analyzer = Analyzer(df)
    df_tur   = analyzer.tourist_vs_regular()

    col1, col2, col3 = st.columns(3)
    col1.metric("Turistik İskele", int((df_tur["KATEGORI"] == "Turistik").sum()))
    col2.metric("Müdavim İskele",  int((df_tur["KATEGORI"] == "Müdavim").sum()))
    col3.metric("Karma İskele",    int((df_tur["KATEGORI"] == "Karma").sum()))

    secili_kat = st.selectbox("Kategori Filtrele", ["Tümü", "Turistik", "Müdavim", "Karma"])
    goster     = df_tur if secili_kat == "Tümü" else df_tur[df_tur["KATEGORI"] == secili_kat]

    st.dataframe(goster[["ISTASYON_ADI", "KATEGORI", "YILLIK_ORT", "YAZ_ORT", "KIS_ORT", "MEVSIMSELLIK"]],
                 use_container_width=True, height=400)

    st.info("**Sınıflandırma Mantığı:** Yaz/Kış yolcu oranı yüksek iskeleler Turistik, "
            "düşük iskeleler Müdavim, arada olanlar Karma olarak sınıflandırılmıştır.")


def render_tab_grafikler(df: pd.DataFrame):
    st.subheader("📊 Tüm Grafikler")
    plot_dir = "data/output/plots"

    if not os.path.exists(plot_dir) or not os.listdir(plot_dir):
        if st.button("🎨 Grafikleri Oluştur"):
            with st.spinner("Grafikler hazırlanıyor..."):
                analyzer = Analyzer(df)
                results  = analyzer.run_all()
                viz      = Visualizer(results, output_dir=plot_dir)
                viz.generate_all()
            st.success("Grafikler oluşturuldu!")
            st.rerun()
    else:
        import glob
        png_files = sorted(glob.glob(os.path.join(plot_dir, "*.png")))
        for i in range(0, len(png_files), 2):
            cols = st.columns(2)
            for j, col in enumerate(cols):
                if i + j < len(png_files):
                    col.image(png_files[i + j], use_column_width=True)


def render_tab_excel(df: pd.DataFrame):
    st.subheader("📥 Excel Raporu İndir")
    if st.button("📊 Excel Raporu Oluştur"):
        with st.spinner("Rapor hazırlanıyor..."):
            try:
                analyzer = Analyzer(df)
                results  = analyzer.run_all()
                reporter = ExcelReport(results, output_dir="data/output")
                path     = reporter.generate()
                with open(path, "rb") as f:
                    st.download_button(
                        label     = "⬇️ Excel Dosyasını İndir",
                        data      = f,
                        file_name = os.path.basename(path),
                        mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                st.success(f"Rapor hazır: {os.path.basename(path)}")
            except Exception as e:
                st.error(f"Rapor oluşturulamadı: {e}")


def render_tab_veri(df: pd.DataFrame):
    st.subheader("🔍 Ham Veri Görüntüleyici")
    st.write(f"**{len(df):,} satır** gösteriliyor.")
    ara = st.text_input("İskele adına göre ara:")
    if ara:
        df = df[df["ISTASYON_ADI"].str.contains(ara.upper(), na=False)]
    st.dataframe(df, use_container_width=True, height=450)


def main():
    st.title("⛴️ İBB Deniz İskeleleri Yolcu Analizi (2021–2025)")
    st.markdown("İstanbul Büyükşehir Belediyesi Açık Veri Portalı • Bilgi İşlem Dairesi Başkanlığı")

    with st.spinner("Veriler yükleniyor..."):
        try:
            df_full = load_or_fetch_data()
        except Exception as e:
            st.error(f"Veri yüklenemedi: {e}")
            st.info("İnternet bağlantınızı kontrol edip sayfayı yenileyin.")
            st.stop()

    df = render_sidebar(df_full)

    if df.empty:
        st.warning("Seçilen filtreler için veri bulunamadı.")
        st.stop()

    render_metrics(df)
    st.markdown("---")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📈 Kapasite Artışı",
        "🌊 Mevsimsel",
        "🧳 Turistik / Müdavim",
        "📊 Grafikler",
        "📥 Excel",
        "🔍 Veri",
    ])

    with tab1: render_tab_kapasite(df)
    with tab2: render_tab_mevsim(df)
    with tab3: render_tab_turistik(df)
    with tab4: render_tab_grafikler(df)
    with tab5: render_tab_excel(df)
    with tab6: render_tab_veri(df)


if __name__ == "__main__":
    main()
