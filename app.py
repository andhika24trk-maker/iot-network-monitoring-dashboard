import time
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

DATA_URL = "https://huggingface.co/datasets/codymlewis/TON_IoT_network/resolve/main/train_test_network.csv"
OFFICIAL_URL = "https://research.unsw.edu.au/projects/toniot-datasets"
MIRROR_URL = "https://huggingface.co/datasets/codymlewis/TON_IoT_network"

st.set_page_config(page_title="IoT Network Monitoring", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.3rem; padding-bottom: 2rem;}
.hero {padding: 1.4rem; border-radius: 16px; color: white;
background: linear-gradient(120deg,#102a43,#165d75); margin-bottom: 1rem;}
.hero h1 {color:white; margin:0 0 .3rem 0;}
.hero p {color:#d9edf3; margin:0;}
div[data-testid="stMetric"] {background:rgba(128,128,128,.07);
border:1px solid rgba(128,128,128,.18); padding:12px; border-radius:12px;}
</style>
<div class="hero">
<h1>🛡️ IoT Network Monitoring</h1>
<p>Big Data Analytics & Intrusion Detection — ToN_IoT Network Dataset</p>
</div>
""", unsafe_allow_html=True)

@st.cache_data(ttl=86400, show_spinner=False)
def load_data(url):
    t0 = time.time()
    df = pd.read_csv(url, low_memory=False)
    raw_rows, raw_cols = df.shape
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing_before = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    if "label" not in df.columns:
        raise ValueError("Kolom label tidak ditemukan. Periksa sumber dataset ToN_IoT.")
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df.dropna(subset=["label"]).copy()
    df["label"] = df["label"].astype(int)
    df = df[df["label"].isin([0, 1])].copy()
    if "type" in df.columns:
        df["type"] = df["type"].astype("string").fillna("unknown").str.strip().str.lower()
    for col in df.columns:
        if col in {"label", "type"}:
            continue
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().mean() > .80:
            df[col] = converted.replace([np.inf, -np.inf], np.nan)
    if {"src_bytes", "dst_bytes"}.issubset(df.columns):
        df["total_bytes"] = pd.to_numeric(df["src_bytes"], errors="coerce").fillna(0) + pd.to_numeric(df["dst_bytes"], errors="coerce").fillna(0)
    if {"src_pkts", "dst_pkts"}.issubset(df.columns):
        df["total_packets"] = pd.to_numeric(df["src_pkts"], errors="coerce").fillna(0) + pd.to_numeric(df["dst_pkts"], errors="coerce").fillna(0)
    for col in df.columns:
        if col in {"label", "type"}:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            med = df[col].median()
            df[col] = df[col].fillna(0 if pd.isna(med) else med)
        else:
            df[col] = df[col].astype("string").fillna("unknown")
    df = df.replace([np.inf, -np.inf], np.nan)
    for col in df.select_dtypes(include=[np.number]).columns:
        med = df[col].median()
        df[col] = df[col].fillna(0 if pd.isna(med) else med)
    meta = {"raw_rows": raw_rows, "raw_cols": raw_cols, "clean_rows": len(df),
            "duplicates_removed": duplicate_count, "missing_before": missing_before,
            "missing_after": int(df.isna().sum().sum()), "etl_seconds": round(time.time()-t0, 2)}
    return df, meta

with st.sidebar:
    st.header("Navigasi")
    page = st.radio("Pilih halaman", [
        "Overview", "Descriptive Analytics", "Diagnostic Analytics",
        "Predictive Results", "Data Explorer", "Tentang Dataset"
    ])
    st.divider()
    st.link_button("Dataset resmi UNSW", OFFICIAL_URL, use_container_width=True)
    st.link_button("Dataset CSV mirror", MIRROR_URL, use_container_width=True)
    st.caption("Dataset publik ToN_IoT · UNSW Canberra")

with st.spinner("Mengunduh dan menyiapkan dataset publik ToN_IoT..."):
    try:
        df, meta = load_data(DATA_URL)
    except Exception as exc:
        st.error("Dataset tidak berhasil dimuat.")
        st.code(str(exc))
        st.info("Coba muat ulang halaman atau periksa akses ke sumber dataset.")
        st.stop()

total = len(df)
normal = int((df["label"] == 0).sum())
attack = int((df["label"] == 1).sum())
attack_pct = attack / total * 100 if total else 0.0

type_counts = (df["type"].astype(str).value_counts().rename_axis("Jenis").reset_index(name="Jumlah")
               if "type" in df.columns else pd.DataFrame(columns=["Jenis", "Jumlah"]))
proto_counts = (df["proto"].astype(str).value_counts().rename_axis("Protokol").reset_index(name="Jumlah")
                if "proto" in df.columns else pd.DataFrame(columns=["Protokol", "Jumlah"]))
state_counts = (df["conn_state"].astype(str).value_counts().head(12).rename_axis("Status").reset_index(name="Jumlah")
                if "conn_state" in df.columns else pd.DataFrame(columns=["Status", "Jumlah"]))

if page == "Overview":
    st.subheader("Ringkasan Monitoring")
    st.caption("Analisis network flow dari dataset penelitian ToN_IoT; bukan pemantauan live jaringan kampus.")
    a,b,c,d = st.columns(4)
    a.metric("Total Network Flows", f"{total:,}")
    b.metric("Normal Traffic", f"{normal:,}")
    c.metric("Attack Traffic", f"{attack:,}")
    d.metric("Attack Rate", f"{attack_pct:.2f}%")
    left, right = st.columns(2)
    with left:
        pie = pd.DataFrame({"Traffic":["Normal","Attack"],"Jumlah":[normal,attack]})
        st.plotly_chart(px.pie(pie,names="Traffic",values="Jumlah",hole=.5,title="Proporsi Trafik Normal dan Serangan"), use_container_width=True)
    with right:
        if not type_counts.empty:
            st.plotly_chart(px.bar(type_counts.sort_values("Jumlah"),x="Jumlah",y="Jenis",orientation="h",title="Distribusi Jenis Trafik / Serangan"), use_container_width=True)
    left, right = st.columns(2)
    with left:
        if not proto_counts.empty:
            st.plotly_chart(px.bar(proto_counts,x="Protokol",y="Jumlah",title="Distribusi Protokol Jaringan"), use_container_width=True)
    with right:
        if not state_counts.empty:
            st.plotly_chart(px.bar(state_counts.sort_values("Jumlah"),x="Jumlah",y="Status",orientation="h",title="Top Connection State"), use_container_width=True)
    st.subheader("Informasi EDA dan ETL")
    x1,x2,x3,x4 = st.columns(4)
    x1.metric("Raw rows", f"{meta['raw_rows']:,}")
    x2.metric("Clean rows", f"{meta['clean_rows']:,}")
    x3.metric("Duplikat dibuang", f"{meta['duplicates_removed']:,}")
    x4.metric("Missing setelah ETL", f"{meta['missing_after']:,}")
    st.caption(f"Pemrosesan data pada server aplikasi: {meta['etl_seconds']} detik saat cache dibuat.")

elif page == "Descriptive Analytics":
    st.subheader("Descriptive Analytics")
    st.markdown("**Pertanyaan: apa yang terjadi pada trafik jaringan IoT?**")
    a,b,c = st.columns(3)
    a.metric("Total Flow", f"{total:,}")
    b.metric("Normal", f"{normal:,}")
    c.metric("Attack", f"{attack:,}", f"{attack_pct:.2f}% dari total")
    st.markdown("#### Distribusi jenis trafik")
    st.dataframe(type_counts, use_container_width=True, hide_index=True)
    if not type_counts.empty:
        st.plotly_chart(px.bar(type_counts,x="Jenis",y="Jumlah",color="Jenis"),use_container_width=True)
    st.markdown("#### Distribusi protokol")
    st.dataframe(proto_counts, use_container_width=True, hide_index=True)
    st.markdown("#### Statistik fitur numerik")
    st.dataframe(df.select_dtypes(include=[np.number]).describe().T, use_container_width=True)

elif page == "Diagnostic Analytics":
    st.subheader("Diagnostic Analytics")
    st.markdown("**Pertanyaan: karakteristik apa yang berkaitan dengan trafik serangan?**")
    candidates = ["duration","src_bytes","dst_bytes","src_pkts","dst_pkts","src_ip_bytes","dst_ip_bytes","total_bytes","total_packets","missed_bytes","src_port","dst_port"]
    numeric_cols = [x for x in candidates if x in df.columns]
    if numeric_cols:
        med = df.groupby("label")[numeric_cols].median().T.reset_index()
        med = med.rename(columns={"index":"Fitur",0:"Normal",1:"Attack"})
        st.markdown("#### Perbandingan median")
        st.dataframe(med, use_container_width=True, hide_index=True)
        selected = st.selectbox("Pilih fitur", numeric_cols, index=numeric_cols.index("total_bytes") if "total_bytes" in numeric_cols else 0)
        plot = df[["label",selected]].copy()
        plot["Kategori"] = plot["label"].map({0:"Normal",1:"Attack"})
        if len(plot) > 30000:
            plot = plot.sample(30000, random_state=42)
        st.plotly_chart(px.box(plot,x="Kategori",y=selected,color="Kategori",points=False,title=f"Distribusi {selected}"),use_container_width=True)
        corr_cols = [x for x in numeric_cols if x not in {"src_port","dst_port"}][:9]
        corr = df[corr_cols+["label"]].corr(numeric_only=True)
        st.plotly_chart(px.imshow(corr,text_auto=".2f",aspect="auto",color_continuous_scale="RdBu_r",zmin=-1,zmax=1,title="Korelasi Fitur Numerik dan Label"),use_container_width=True)
        st.caption("Korelasi menunjukkan hubungan statistik, bukan bukti sebab-akibat.")

elif page == "Predictive Results":
    st.subheader("Predictive Analytics — Hasil Model")
    st.markdown("Model Random Forest dilatih pada notebook Google Colab. Halaman ini menampilkan ringkasan hasil eksperimen, bukan menjalankan ulang pelatihan.")
    a,b,c = st.columns(3)
    a.metric("Algoritma","Random Forest")
    b.metric("Accuracy","99.82%")
    c.metric("Data model","80.000")
    eval_df = pd.DataFrame([
        ["Training set","64.000"],["Testing set","16.000"],["Fitur","32"],
        ["Accuracy","0.9982 (99.82%)"],["Normal support (test)","3.531"],["Attack support (test)","12.469"]
    ],columns=["Metrik","Hasil"])
    st.dataframe(eval_df,use_container_width=True,hide_index=True)
    st.info("Hasil evaluasi disalin dari eksperimen notebook Colab. Performa pada dataset uji bukan jaminan hasil pada jaringan produksi.")
    st.plotly_chart(px.bar(pd.DataFrame({"Traffic":["Normal","Attack"],"Jumlah":[normal,attack]}),x="Traffic",y="Jumlah",color="Traffic",title="Distribusi Label Dataset"),use_container_width=True)

elif page == "Data Explorer":
    st.subheader("Data Explorer")
    filtered = df.copy()
    f1,f2,f3 = st.columns(3)
    if "type" in filtered.columns:
        opts = sorted(filtered["type"].astype(str).unique().tolist())
        with f1: selected = st.multiselect("Jenis trafik",opts,default=opts)
        filtered = filtered[filtered["type"].astype(str).isin(selected)]
    if "proto" in filtered.columns:
        opts = sorted(filtered["proto"].astype(str).unique().tolist())
        with f2: selected = st.multiselect("Protokol",opts,default=opts)
        filtered = filtered[filtered["proto"].astype(str).isin(selected)]
    if "conn_state" in filtered.columns:
        opts = sorted(filtered["conn_state"].astype(str).unique().tolist())
        with f3: selected = st.multiselect("Connection state",opts,default=opts)
        filtered = filtered[filtered["conn_state"].astype(str).isin(selected)]
    st.write(f"**Hasil filter: {len(filtered):,} flow**")
    cols = [c for c in ["label","type","proto","src_port","dst_port","duration","src_bytes","dst_bytes","src_pkts","dst_pkts","conn_state","total_bytes","total_packets"] if c in filtered.columns]
    st.dataframe(filtered[cols].head(500),use_container_width=True)
    st.download_button("Unduh hasil filter CSV",filtered[cols].to_csv(index=False).encode("utf-8"),"ton_iot_filtered_flows.csv","text/csv")

else:
    st.subheader("Tentang Dataset dan Metodologi")
    st.markdown("""
    **ToN_IoT Network Dataset** merupakan dataset penelitian berbasis testbed IoT/IIoT dari UNSW Canberra.
    Proyek ini menggunakan subset network traffic untuk mempelajari komunikasi jaringan dan membedakan trafik normal dari serangan.

    **Tahapan website:**
    1. Mengambil CSV publik dari mirror dataset.
    2. Normalisasi nama kolom dan menghapus duplikasi.
    3. Validasi label (0=Normal, 1=Attack).
    4. Membersihkan nilai numerik dan menangani nilai kosong.
    5. Membuat fitur turunan jumlah byte dan paket.
    6. Menyajikan descriptive, diagnostic, dan hasil predictive analytics.
    """)
    st.markdown(f"- Dataset resmi: {OFFICIAL_URL}")
    st.markdown(f"- Mirror: {MIRROR_URL}")
    st.markdown("- Jumlah data bersih pada eksperimen Colab: 190.474")
    st.warning("Dataset merupakan data penelitian/testbed, bukan live traffic kampus. Dashboard ditujukan untuk demonstrasi akademik, bukan sistem keamanan produksi.")

st.divider()
st.caption("Proyek akademik Big Data IoT Network Monitoring • ToN_IoT • Dashboard publik.")
