# IoT Network Monitoring — Public Web Dashboard

Website Streamlit proyek Big Data IoT Network Monitoring. **Data utama dibaca langsung dari MongoDB Atlas**, tidak mengunduh dan memproses ulang CSV untuk setiap pengunjung.

## Fitur
- Overview: total network flows, trafik normal/serangan, attack rate.
- Descriptive Analytics: distribusi jenis trafik, protokol, connection state.
- Diagnostic Analytics: median, box plot, korelasi dari sampel acak MongoDB.
- Predictive Results: ringkasan evaluasi Random Forest dari eksperimen Google Colab.
- Data Explorer: filter dokumen langsung dari MongoDB Atlas dan ekspor CSV.

## Dataset
- UNSW ToN_IoT: https://research.unsw.edu.au/projects/toniot-datasets
- Mirror: https://huggingface.co/datasets/codymlewis/TON_IoT_network

Data bersih yang sudah di-load notebook Colab:
- Database: iot_network_monitoring
- Collection: network_flows_full
- Jumlah dokumen: 190.474

## Konfigurasi MongoDB Atlas
1. Buat Database User khusus dashboard dengan role **read** hanya pada database iot_network_monitoring. Jangan gunakan user admin.
2. Atur Atlas Network Access agar Streamlit Community Cloud dapat terhubung. Egress IP cloud dapat berubah; bila perlu allowlist 0.0.0.0/0, batasi hak user hanya read pada database proyek dan gunakan password kuat.
3. Buka Streamlit Community Cloud → aplikasi → Manage app → Settings → Secrets.
4. Masukkan konfigurasi TOML di bawah dengan URI dari user read-only:

~~~toml
[mongo]
uri = "mongodb+srv://READ_ONLY_USER:URL_ENCODED_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority"
~~~

Jangan meletakkan URI, password, token, atau secrets di GitHub, README, notebook publik, atau screenshot.

Setelah menyimpan secrets, aplikasi restart. Pastikan halaman Overview menampilkan koneksi sukses dan 190.474 dokumen.

## Deployment
Repository: https://github.com/andhika24trk-maker/iot-network-monitoring-dashboard
Main file: app.py
Platform: https://share.streamlit.io/

## Menjalankan lokal
~~~bash
pip install -r requirements.txt
streamlit run app.py
~~~

## Hasil model
Halaman Predictive Results menampilkan ringkasan eksperimen Random Forest dari notebook: 80.000 sampel, 32 fitur, 64.000 data training, 16.000 testing, accuracy 0.9982 (99,82%). Website tidak melakukan training ulang pada setiap kunjungan.

## Batasan
- Dataset ToN_IoT adalah data penelitian/testbed, bukan live traffic kampus.
- Diagnostic analytics menggunakan sampel acak MongoDB; KPI Overview dihitung dari seluruh collection.
- Hasil predictive merupakan ringkasan eksperimen notebook yang sudah dijalankan, bukan prediksi produksi.
- Website ini demonstrasi akademik, bukan sistem keamanan produksi.
