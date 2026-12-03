import pandas as pd
import plotly.express as px
import streamlit as st
import certifi
from pymongo import MongoClient

DB_NAME = "iot_network_monitoring"
COLLECTION_NAME = "network_flows_full"
OFFICIAL_URL = "https://research.unsw.edu.au/projects/toniot-datasets"
MIRROR_URL = "https://huggingface.co/datasets/codymlewis/TON_IoT_network"

st.set_page_config(page_title="IoT Network Monitoring", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.35rem; padding-bottom: 2rem;}
.hero {padding: 1.4rem 1.55rem; border-radius: 16px;
background: linear-gradient(120deg,#102a43,#165d75); color: white; margin-bottom: 1rem;}
.hero h1 {color:white; margin:0 0 .35rem 0;}
.hero p {color:#d9edf3; margin:0;}
div[data-testid="stMetric"] {background:rgba(128,128,128,.07);
border:1px solid rgba(128,128,128,.18); padding:12px 14px; border-radius:12px;}
</style>
<div class="hero"><h1>🛡️ IoT Network Monitoring</h1>
<p>Big Data Analytics & Intrusion Detection — ToN_IoT Network Dataset</p></div>
""", unsafe_allow_html=True)

def get_uri():
    try:
        return str(st.secrets["mongo"]["uri"]).strip()
    except Exception:
        pass
    try:
        return str(st.secrets["MONGODB_URI"]).strip()
    except Exception:
        return ""

@st.cache_resource(show_spinner=False)
def connect(uri):
    client = MongoClient(uri, tlsCAFile=certifi.where(),
                         serverSelectionTimeoutMS=15000,
                         connectTimeoutMS=15000, socketTimeoutMS=30000,
                         appName="IoTNetworkMonitoringDashboard")
    client.admin.command("ping")
    return client

@st.cache_data(ttl=300, show_spinner=False)
def overview(_collection):
    total = _collection.count_documents({})
    labels = list(_collection.aggregate([{"$group":{"_id":"$label","count":{"$sum":1}}}]))
    types = list(_collection.aggregate([
        {"$group":{"_id":{"$ifNull":["$type","unknown"]},"count":{"$sum":1}}},
        {"$sort":{"count":-1}}
    ]))
    protos = list(_collection.aggregate([
        {"$group":{"_id":{"$ifNull":["$proto","unknown"]},"count":{"$sum":1}}},
        {"$sort":{"count":-1}}
    ]))
    states = list(_collection.aggregate([
        {"$group":{"_id":{"$ifNull":["$conn_state","unknown"]},"count":{"$sum":1}}},
        {"$sort":{"count":-1}}, {"$limit":12}
    ]))
    label_map = {int(x["_id"]):int(x["count"]) for x in labels if x.get("_id") is not None}
    return {
        "total":int(total), "normal":label_map.get(0,0), "attack":label_map.get(1,0),
        "types":[{"category":str(x["_id"]),"count":int(x["count"])} for x in types],
        "protocols":[{"protocol":str(x["_id"]),"count":int(x["count"])} for x in protos],
        "states":[{"state":str(x["_id"]),"count":int(x["count"])} for x in states]
    }

@st.cache_data(ttl=300, show_spinner=False)
def diagnostic_sample(_collection, n=8000):
    projection = {"_id":0,"label":1,"type":1,"proto":1,"conn_state":1,
        "duration":1,"src_bytes":1,"dst_bytes":1,"src_pkts":1,"dst_pkts":1,
        "src_ip_bytes":1,"dst_ip_bytes":1,"total_bytes":1,"total_packets":1,
        "missed_bytes":1,"src_port":1,"dst_port":1}
    docs = list(_collection.aggregate([
        {"$sample":{"size":n}}, {"$project":projection}
    ], allowDiskUse=True))
    df = pd.DataFrame(docs)
    for col in df.columns:
        if col not in {"type","proto","conn_state"}:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

with st.sidebar:
    st.header("Navigasi")
    page = st.radio("Pilih halaman", [
        "Overview","Descriptive Analytics","Diagnostic Analytics",
        "Predictive Results","Data Explorer","Tentang Dataset"
    ])
    st.divider()
    st.link_button("Dataset resmi UNSW", OFFICIAL_URL, use_container_width=True)
    st.link_button("Halaman dataset", MIRROR_URL, use_container_width=True)
    st.caption("Sumber utama: MongoDB Atlas")

uri = get_uri()
if not uri:
    st.error("MongoDB Atlas belum dikonfigurasi pada Streamlit Secrets.")
    st.markdown("""
    ### Konfigurasi yang diperlukan
    Buka Streamlit Community Cloud → aplikasi → Manage app → Settings → Secrets.
    Masukkan URI dari user database khusus yang hanya memiliki izin read pada database proyek.

    ~~~toml
    [mongo]
    uri = "mongodb+srv://READ_ONLY_USER:URL_ENCODED_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority"
    ~~~

    Jangan masukkan URI atau password ke GitHub, README, notebook publik, atau screenshot.
    """)
    st.stop()

try:
    client = connect(uri)
    collection = client[DB_NAME][COLLECTION_NAME]
    collection.find_one({}, {"_id":1})
    data = overview(collection)
except Exception as exc:
    st.error("Website belum berhasil membaca MongoDB Atlas.")
    st.code(f"{type(exc).__name__}: {str(exc)[:1200]}")
    st.markdown("""
    Periksa Atlas Network Access, URI pada Streamlit Secrets, user database dengan izin read,
    nama database iot_network_monitoring, dan collection network_flows_full.
    """)
    st.stop()

total, normal, attack = data["total"], data["normal"], data["attack"]
attack_rate = attack / total * 100 if total else 0
type_df = pd.DataFrame(data["types"])
proto_df = pd.DataFrame(data["protocols"])
state_df = pd.DataFrame(data["states"])

st.success(f"Terhubung ke MongoDB Atlas · {DB_NAME}.{COLLECTION_NAME} · {total:,} dokumen", icon="✅")

if page == "Overview":
    st.subheader("Ringkasan Monitoring")
    st.caption("KPI dihitung dari seluruh dokumen MongoDB. Dataset berasal dari testbed penelitian ToN_IoT, bukan live traffic kampus.")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Network Flows",f"{total:,}")
    c2.metric("Normal Traffic",f"{normal:,}")
    c3.metric("Attack Traffic",f"{attack:,}")
    c4.metric("Attack Rate",f"{attack_rate:.2f}%")
    left,right = st.columns(2)
    with left:
        labels = pd.DataFrame({"Traffic":["Normal","Attack"],"Jumlah":[normal,attack]})
        st.plotly_chart(px.pie(labels,names="Traffic",values="Jumlah",hole=.52,
                               title="Proporsi Trafik Normal dan Serangan"),use_container_width=True)
    with right:
        if not type_df.empty:
            st.plotly_chart(px.bar(type_df.sort_values("count"),x="count",y="category",orientation="h",
                                   title="Distribusi Jenis Trafik / Serangan",
                                   labels={"count":"Jumlah flow","category":"Kategori"}),use_container_width=True)
    left,right = st.columns(2)
    with left:
        if not proto_df.empty:
            st.plotly_chart(px.bar(proto_df,x="protocol",y="count",title="Distribusi Protokol",
                                   labels={"protocol":"Protokol","count":"Jumlah flow"}),use_container_width=True)
    with right:
        if not state_df.empty:
            st.plotly_chart(px.bar(state_df.sort_values("count"),x="count",y="state",orientation="h",
                                   title="Top Connection State",
                                   labels={"count":"Jumlah flow","state":"Status koneksi"}),use_container_width=True)
    st.subheader("Ringkasan EDA dan ETL dari eksekusi Colab")
    e1,e2,e3,e4 = st.columns(4)
    e1.metric("Data mentah","211.043")
    e2.metric("Data setelah ETL","190.474")
    e3.metric("Duplikasi dihapus","20.569")
    e4.metric("Missing setelah ETL","0")
    st.caption("Metrik EDA dan ETL diambil dari log eksekusi notebook Google Colab.")

elif page == "Descriptive Analytics":
    st.subheader("Descriptive Analytics")
    st.markdown("**Pertanyaan: apa yang terjadi pada trafik jaringan IoT?**")
    a,b,c = st.columns(3)
    a.metric("Total Flow",f"{total:,}")
    b.metric("Normal",f"{normal:,}")
    c.metric("Attack",f"{attack:,}",f"{attack_rate:.2f}% dari total")
    st.markdown("#### Distribusi jenis trafik")
    st.dataframe(type_df.rename(columns={"category":"Jenis","count":"Jumlah"}),use_container_width=True,hide_index=True)
    if not type_df.empty:
        st.plotly_chart(px.bar(type_df,x="category",y="count",color="category",
                               labels={"category":"Jenis","count":"Jumlah flow"}),use_container_width=True)
    st.markdown("#### Distribusi protokol")
    st.dataframe(proto_df.rename(columns={"protocol":"Protokol","count":"Jumlah"}),use_container_width=True,hide_index=True)
    st.markdown("#### Status koneksi")
    st.dataframe(state_df.rename(columns={"state":"Connection state","count":"Jumlah"}),use_container_width=True,hide_index=True)

elif page == "Diagnostic Analytics":
    st.subheader("Diagnostic Analytics")
    st.markdown("**Pertanyaan: karakteristik apa yang berkaitan dengan trafik serangan?** Pola statistik tidak membuktikan sebab-akibat.")
    with st.spinner("Mengambil sampel acak dari MongoDB..."):
        sample = diagnostic_sample(collection,8000)
    features = [c for c in ["duration","src_bytes","dst_bytes","src_pkts","dst_pkts",
        "src_ip_bytes","dst_ip_bytes","total_bytes","total_packets","src_port","dst_port","missed_bytes"]
        if c in sample.columns]
    if sample.empty or "label" not in sample.columns:
        st.warning("Sampel diagnostik belum tersedia.")
    elif features:
        sample = sample.dropna(subset=["label"]).copy()
        sample["label"] = sample["label"].astype(int)
        med = sample.groupby("label")[features].median().T.reset_index()
        med = med.rename(columns={"index":"Fitur",0:"Normal",1:"Attack"})
        st.caption(f"Ukuran sampel diagnostik: {len(sample):,} dokumen; KPI Overview memakai seluruh collection.")
        st.dataframe(med,use_container_width=True,hide_index=True)
        chosen = st.selectbox("Pilih fitur",features,index=features.index("total_bytes") if "total_bytes" in features else 0)
        plot = sample[["label",chosen]].copy()
        plot["Traffic"] = plot["label"].map({0:"Normal",1:"Attack"})
        st.plotly_chart(px.box(plot,x="Traffic",y=chosen,color="Traffic",points=False,
                               title=f"Distribusi {chosen}: Normal vs Attack"),use_container_width=True)
        corr_features = [c for c in features if c not in {"src_port","dst_port"}][:9]
        if corr_features:
            corr = sample[corr_features+["label"]].corr(numeric_only=True)
            st.plotly_chart(px.imshow(corr,text_auto=".2f",aspect="auto",
                                      color_continuous_scale="RdBu_r",zmin=-1,zmax=1,
                                      title="Korelasi fitur numerik dan label — sampel"),use_container_width=True)

elif page == "Predictive Results":
    st.subheader("Predictive Analytics — Hasil Model")
    st.markdown("Model Random Forest dilatih dan dievaluasi pada notebook Colab. Website menampilkan hasil eksperimen, bukan melatih ulang untuk setiap pengunjung.")
    a,b,c = st.columns(3)
    a.metric("Algoritma","Random Forest")
    b.metric("Accuracy","99,82%")
    c.metric("Data model","80.000")
    metrics = pd.DataFrame([
        ["Training set","64.000"],["Testing set","16.000"],["Fitur digunakan","32"],
        ["Accuracy","0.9982 (99,82%)"],["Normal support (test)","3.531"],["Attack support (test)","12.469"]
    ],columns=["Metrik","Hasil"])
    st.dataframe(metrics,use_container_width=True,hide_index=True)
    st.info("Hasil berasal dari eksperimen notebook Colab. Akurasi dataset uji bukan jaminan performa pada jaringan produksi.")

elif page == "Data Explorer":
    st.subheader("Data Explorer")
    st.caption("Filter dan tampilkan sebagian record langsung dari MongoDB Atlas.")
    f1,f2,f3 = st.columns(3)
    with f1:
        chosen_types = st.multiselect("Jenis trafik",[x["category"] for x in data["types"]],
                                      default=[x["category"] for x in data["types"]])
    with f2:
        chosen_protocols = st.multiselect("Protokol",[x["protocol"] for x in data["protocols"]],
                                          default=[x["protocol"] for x in data["protocols"]])
    with f3:
        chosen_states = st.multiselect("Connection state",[x["state"] for x in data["states"]],
                                       default=[x["state"] for x in data["states"]])
    query = {}
    if chosen_types: query["type"] = {"$in":chosen_types}
    if chosen_protocols: query["proto"] = {"$in":chosen_protocols}
    if chosen_states: query["conn_state"] = {"$in":chosen_states}
    available = collection.count_documents(query)
    st.write(f"**Record cocok dengan filter: {available:,}**")
    limit = st.select_slider("Jumlah baris ditampilkan",options=[100,250,500,1000],value=500)
    projection = {"_id":0,"label":1,"type":1,"proto":1,"src_port":1,"dst_port":1,
        "duration":1,"src_bytes":1,"dst_bytes":1,"src_pkts":1,"dst_pkts":1,
        "conn_state":1,"total_bytes":1,"total_packets":1}
    view = pd.DataFrame(list(collection.find(query,projection).limit(int(limit))))
    st.dataframe(view,use_container_width=True,hide_index=True)
    if not view.empty:
        st.download_button("Unduh hasil filter CSV",view.to_csv(index=False).encode("utf-8"),
                           "iot_network_filtered_flows.csv","text/csv")

else:
    st.subheader("Tentang Dataset dan Metodologi")
    st.markdown("""
    **ToN_IoT Network Dataset** merupakan dataset penelitian dari testbed IoT/IIoT UNSW Canberra.
    Proyek menggunakan subset network traffic untuk membedakan komunikasi normal dan aktivitas serangan.

    **Arsitektur:**
    - Data Source: CSV publik ToN_IoT Network.
    - Data Staging: EDA dan ETL dengan Python/Pandas.
    - Data Storage: MongoDB Atlas, database iot_network_monitoring, collection network_flows_full.
    - Analytical: descriptive, diagnostic, predictive.
    - Visualization: website Streamlit membaca langsung MongoDB Atlas.
    """)
    st.markdown(f"- Dataset resmi: {OFFICIAL_URL}")
    st.markdown(f"- Mirror dataset: {MIRROR_URL}")
    st.markdown(f"- Dokumen pada collection: **{total:,}**")
    st.markdown("- Label: 0 = Normal, 1 = Attack")
    st.warning("Dataset adalah data penelitian/testbed, bukan live traffic kampus. Dashboard ini demonstrasi akademik, bukan sistem keamanan produksi.")

st.divider()
st.caption("IoT Network Monitoring • Big Data Pipeline • MongoDB Atlas • ToN_IoT • Dashboard akademik")
