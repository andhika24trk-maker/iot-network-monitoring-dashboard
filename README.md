# IoT Network Monitoring — Public Web Dashboard

Aplikasi Streamlit publik untuk proyek Big Data **Monitoring Trafik Jaringan IoT dan Deteksi Serangan Siber** menggunakan dataset ToN_IoT.

## Fitur
- Overview: total flows, normal traffic, attack traffic, attack rate.
- Descriptive Analytics: distribusi label, kategori serangan, protokol, statistik numerik.
- Diagnostic Analytics: perbandingan median, box plot, korelasi fitur.
- Predictive Results: ringkasan hasil Random Forest dari eksperimen Colab.
- Data Explorer: filter kategori/protokol/connection state dan unduh CSV.
- Tentang Dataset: sumber dan metodologi.

## Dataset
- Sumber resmi UNSW: https://research.unsw.edu.au/projects/toniot-datasets
- Mirror CSV: https://huggingface.co/datasets/codymlewis/TON_IoT_network
- CSV langsung: https://huggingface.co/datasets/codymlewis/TON_IoT_network/resolve/main/train_test_network.csv

Aplikasi mengambil dataset publik dan menjalankan ETL saat pertama dibuka (cache 24 jam). Pengunjung tidak memerlukan Google Colab atau akun MongoDB.

## Deploy ke Streamlit Community Cloud
1. Login ke https://share.streamlit.io/ menggunakan GitHub.
2. Pilih **Create app**.
3. Repository: `andhika24trk-maker/iot-network-monitoring-dashboard`
4. Branch: `main`
5. Main file path: `app.py`
6. Klik **Deploy**.
7. Setelah online, atur visibilitas melalui App settings → Sharing → **This app is public and searchable**.

Panduan resmi:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app

## Jalankan lokal
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Catatan
- Hasil Random Forest yang ditampilkan (accuracy 0.9982; 80.000 sampel; 32 fitur) adalah ringkasan hasil eksperimen di notebook Colab, bukan training ulang oleh website.
- Dataset adalah data penelitian/testbed, bukan live traffic kampus.
- Website ini tidak menggunakan MongoDB URI, kredensial, token, atau secret. Jangan mengunggah notebook Colab atau PDF yang memuat credential ke repository publik.
