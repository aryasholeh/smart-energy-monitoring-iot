# Smart Energy Monitoring and Prediction berbasis IoT

Repositori ini berisi kode dan artefak penelitian Tugas Akhir **Rancang Bangun Sistem Smart Energy Monitoring dan Prediksi Konsumsi Listrik Berbasis Internet of Things Menggunakan Metode Random Forest**.

Sistem mengukur parameter listrik empat perangkat rumah tangga secara bergantian, mengirimkan data melalui MQTT, menyimpannya pada PostgreSQL, menampilkan hasil monitoring melalui dashboard Laravel, dan menyediakan estimasi energi untuk horizon 10 detik berikutnya melalui layanan FastAPI.

> **Status repositori:** repositori ini berisi source code, firmware ESP32, backend FastAPI, dashboard Laravel, frontend dashboard, dataset, serta artefak dan skrip pengembangan model Random Forest. Beberapa konfigurasi lingkungan tetap perlu disesuaikan sebelum sistem dijalankan.

## Fitur dan ruang lingkup

- Pemantauan parameter listrik: tegangan, arus, daya aktif, energi aktif kumulatif, frekuensi, dan faktor daya.
- Akuisisi menggunakan PZEM-004T v4.0 varian 100 A dengan Open CT dan ESP32.
- Pengiriman data menggunakan Wi-Fi dan MQTT melalui broker Mosquitto.
- Backend FastAPI, penyimpanan PostgreSQL, dan dashboard Laravel.
- Prediksi energi untuk horizon 10 detik berikutnya.
- Strategi final V8: Random Forest digunakan untuk `MESIN-CUCI-01` pada kondisi `WASH` apabila persyaratan riwayat terpenuhi; Baseline Power digunakan untuk delapan kondisi operasi lainnya dan sebagai metode cadangan.

Penelitian ini berfokus pada pemantauan dan prediksi, bukan pengendalian perangkat listrik otomatis. Pengukuran empat perangkat dilakukan secara bergantian menggunakan satu rangkaian sensor.

## Arsitektur sistem

```text
PZEM-004T -> ESP32 -> Wi-Fi / MQTT -> Mosquitto
                                      |
                                      v
                            MQTT client (FastAPI)
                                      |
                                      v
                                  PostgreSQL
                                      |
                         +------------+------------+
                         |                         |
                    FastAPI API              Laravel dashboard
                         |
                Pipeline / Baseline
                  prediksi energi
```

### Perangkat dan perangkat lunak

| Komponen | Peran |
|---|---|
| PZEM-004T v4.0 100 A + Open CT | Mengukur parameter listrik AC satu fasa |
| ESP32 | Membaca sensor dan menerbitkan payload JSON |
| Wi-Fi | Menghubungkan ESP32 ke jaringan lokal |
| MQTT / Mosquitto | Mengirim dan meneruskan pesan sensor |
| FastAPI + Paho MQTT | Menerima data MQTT dan menyediakan API |
| PostgreSQL | Menyimpan pembacaan serta data sesi yang digunakan backend |
| Random Forest + Baseline Power | Mengestimasi energi horizon 10 detik sesuai strategi V8 |
| Laravel, Bootstrap, Chart.js | Menyajikan dashboard monitoring dan hasil prediksi |

Firmware menggunakan topic `smart-energy/sensor-data` dan QoS publish 0 melalui PubSubClient. Payload firmware berisi identitas perangkat dan enam parameter sensor. Timestamp pada tabel database ditetapkan di sisi penyimpanan; firmware tidak mengirim timestamp pengukuran dalam payload.

## Perangkat yang diukur

Pengumpulan data dilakukan selama tiga hari dan perangkat diukur secara bergantian menggunakan satu rangkaian sensor.

| ID perangkat | Perangkat | Kondisi operasi yang dicatat |
|---|---|---|
| `MESIN-CUCI-01` | Mesin cuci | `WASH`, `JEDA_BILAS_MANUAL`, `SPIN` |
| `MAGIC-COM-02` | Magic com | `COOK`, `WARM` |
| `KIPAS-01` | Kipas angin | `SPEED_1`, `SPEED_2`, `SPEED_3` |
| `LAMPU-01` | Lampu | `ON` |

Interval pengiriman firmware adalah nominal 10 detik. Interval aktual antarrekaman dapat berbeda; proses pembentukan target memperhitungkan waktu aktual dan batas celah data yang ditetapkan pada prosedur pemodelan.

## Struktur Repositori

```text
smart-energy-monitoring-iot/
├── README.md
├── .gitignore
├── firmware/
│   └── Smart_Energy_MQTT/
│       ├── Smart_Energy_MQTT.ino
│       └── README.md
├── backend/
│   └── fastapi/
│       ├── main.py
│       ├── database.py
│       ├── models.py
│       ├── schemas.py
│       ├── mqtt_client.py
│       ├── prediction_v8_api.py
│       ├── dashboard_v8.py
│       ├── migration_v8.sql
│       ├── requirements.txt
│       ├── README.md
│       └── random_forest/
│           ├── README.md
│           ├── energy_prediction_dataset.csv
│           ├── experiment_v7_nested_day_validation.py
│           ├── predict_energy_v8.py
│           ├── train_model.py
│           ├── train_model_v8_final.py
│           ├── hasil_v7_nested_day_validation/
│           ├── model/
│           └── model_v8_final/
├── dashboard/
│   └── Aplikasi Laravel
└── frontend/
    ├── README.md
    └── index.html
```

Struktur di atas menggambarkan komponen utama yang telah disiapkan dalam repositori. Isi subdirektori dapat dilihat langsung pada masing-masing folder.

Simpan file pada direktori yang sesuai. Jangan mengunggah folder lingkungan virtual, dependensi hasil instalasi, cache, kredensial, atau data yang tidak diperlukan.

## Persyaratan lingkungan

Versi yang pernah tercatat pada lingkungan pengembangan penelitian:

- Python 3.13.3 untuk lingkungan pemodelan / backend yang dicatat pada metadata model V8.
- FastAPI untuk API backend.
- PostgreSQL sebagai basis data.
- Mosquitto sebagai broker MQTT.
- PHP dan Composer untuk aplikasi Laravel; implementasi dashboard tercatat menggunakan Laravel Framework 9.52.21 dan PHP 8.3.12.
- Arduino IDE atau toolchain Arduino yang sesuai untuk mengunggah firmware ESP32.

Versi persis seluruh dependensi Python dan library Arduino harus dicantumkan dari file dependency atau environment yang benar-benar digunakan. Jangan menebak versi. Sertakan `requirements.txt` atau file lock setelah diverifikasi.

## Menjalankan sistem

Langkah berikut merupakan alur umum. Nama file konfigurasi dan dependency harus disesuaikan dengan source code yang dimasukkan ke repositori.

### 1. Siapkan PostgreSQL dan Mosquitto

1. Jalankan layanan PostgreSQL.
2. Buat database bernama `smart_energy`.
3. Siapkan tabel sesuai model dan mekanisme inisialisasi aplikasi backend.
4. Jalankan broker Mosquitto pada port yang dikonfigurasi.
5. Pastikan ESP32 dan broker dapat berkomunikasi melalui jaringan lokal yang sama.

Jangan mengunggah password database atau kredensial Wi-Fi. Gunakan file `.env` lokal yang tidak dilacak Git, serta sediakan `.env.example` tanpa nilai rahasia.

### 2. Jalankan backend FastAPI

Buka terminal pada direktori aplikasi FastAPI, lalu siapkan virtual environment dan dependency yang telah diverifikasi:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Atur konfigurasi koneksi PostgreSQL dan MQTT pada environment lokal. Setelah itu, jalankan aplikasi (sesuaikan nama modul jika entry point berbeda):

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

Dokumentasi API biasanya dapat diakses pada `http://127.0.0.1:8000/docs` apabila dokumentasi OpenAPI diaktifkan.

### 3. Jalankan dashboard Laravel

Buka terminal pada direktori proyek Laravel:

```powershell
composer install
Copy-Item .env.example .env
php artisan key:generate
```

Isi konfigurasi lokal, termasuk alamat FastAPI yang sesuai. Pada lingkungan pengembangan yang pernah digunakan, alamat FastAPI adalah `http://127.0.0.1:8000`.

Jalankan dashboard:

```powershell
php artisan serve --host=127.0.0.1 --port=8001
```

### 4. Jalankan firmware ESP32

1. Buka sketch firmware dari direktori `firmware/` menggunakan Arduino IDE atau toolchain yang sesuai.
2. Isi SSID, password Wi-Fi, alamat broker MQTT, dan `DEVICE_ID` melalui konfigurasi lokal yang tidak dikomit.
3. Periksa pin UART, alamat PZEM, topic MQTT, serta interval pengiriman sebelum mengunggah firmware.
4. Unggah firmware ke ESP32 dan periksa serial monitor.
5. Pastikan pesan diterima broker dan pembacaan tersimpan di PostgreSQL sebelum menguji dashboard.

Firmware menggunakan topic `smart-energy/sensor-data`; konfigurasi alamat broker pada ESP32 harus menunjuk ke alamat host Mosquitto yang dapat dijangkau dari jaringan ESP32. Backend yang berjalan pada mesin broker dapat menggunakan alamat loopback `127.0.0.1`.

## Dataset dan reproduksi hasil

### Dataset

Dataset awal yang pernah digunakan memiliki 2.695 baris dan 13 kolom, termasuk `target_energi_kwh`. Letakkan salinan dataset tersebut di `dataset/initial/` tanpa mengubah isi aslinya.

Pada prosedur pemodelan V8 yang didokumentasikan, 2.584 sampel memenuhi kriteria pembentukan target energi horizon 10 detik. Sebanyak 53 sampel belum memenuhi persyaratan riwayat fitur (*warm-up*), sehingga tersisa 2.531 sampel siap model. Letakkan dataset turunan yang benar-benar dihasilkan skrip penelitian di `dataset/processed/`.

**Penting:** skrip asli pembentukan CSV awal belum ditemukan dalam penelusuran proyek. Karena itu, jangan menyatakan skrip rekonstruksi sebagai skrip asli pembentukan dataset. Simpan catatan sumber, langkah pemrosesan, dan batasan tersebut dalam dokumentasi penelitian.

### Target energi dan fitur

Target model V8 adalah `target_energi_10s_kwh`, yaitu estimasi integral daya selama 10 detik berikutnya. Pembentukan target menggunakan pengukuran aktual dan interpolasi linear pada batas horizon 10 detik, dengan pembatasan pada sesi yang sama dan celah antar pembacaan yang tidak melebihi 15 detik.

Fitur yang dijelaskan dalam dokumentasi penelitian:

- Numerik: `voltage`, `current`, `power`, `frequency`, `power_factor`, `power_lag_1`, `power_lag_2`, `current_lag_1`, `delta_power`, `power_rolling_mean_3`, `power_rolling_std_3`.
- Kategorikal: `device_id`, `operating_condition`.

Daya atau target masa mendatang tidak boleh dimasukkan sebagai fitur masukan.

### Evaluasi Nested Leave-One-Day-Out (V7)

Evaluasi internal V7 menggunakan **Nested Leave-One-Day-Out**. Pada setiap fold luar, satu hari menjadi data evaluasi dan dua hari lainnya menjadi data pengembangan. Pemilihan metode pada kombinasi perangkat dan kondisi operasi dilakukan pada validasi bagian dalam tanpa menggunakan target hari fold luar.

Simpan skrip evaluasi yang benar-benar digunakan di `analysis/`. Sertakan versi dependency, seed, konfigurasi model, dan cara menjalankan setiap skrip. Hasil evaluasi V7 merupakan validasi internal retrospektif. Model final V8 dilatih ulang menggunakan seluruh 2.531 sampel sehingga belum memiliki hasil pengujian independen pada data baru.

### Baseline Power

Baseline Power mengasumsikan daya aktif pada pembacaan terakhir bertahan selama horizon 10 detik:

\[
E_{baseline}(kWh) = \frac{P(W) \times 10(s)}{3.600.000}
\]

Pada strategi final V8, Random Forest digunakan pada kondisi `WASH` untuk `MESIN-CUCI-01` apabila persyaratan riwayat terpenuhi. Baseline Power digunakan pada delapan kondisi operasi lainnya dan sebagai metode cadangan.

### Langkah reproduksi yang disarankan

1. Tempatkan dataset awal di `dataset/initial/`.
2. Jalankan skrip pembentukan target dan fitur yang sebenarnya digunakan; simpan hasil turunan di `dataset/processed/`.
3. Jalankan skrip evaluasi Nested Leave-One-Day-Out V7 dari `analysis/`.
4. Bandingkan hasil Random Forest dengan Baseline Power pada fold evaluasi yang sama.
5. Jalankan skrip pelatihan ulang model V8 menggunakan seluruh sampel yang memenuhi syarat.
6. Simpan model V8 pada direktori model yang dirujuk backend.
7. Jalankan pengujian API dan dashboard dengan konfigurasi lokal.

Perintah spesifik untuk langkah 2–6 harus ditambahkan setelah nama file dan argumen skrip yang benar sudah dipastikan. Jangan membuat perintah contoh seolah-olah merupakan skrip yang sudah tersedia.

## Keamanan dan privasi sebelum publikasi

Sebelum repositori dibuat publik:

- Hapus password, token, API key, kredensial Wi-Fi, dan alamat layanan privat yang tidak perlu dari source code.
- Pastikan `database.py` tidak berisi kredensial database yang ditulis langsung (*hard-coded*). Gunakan environment variable.
- Jangan unggah `.env`, dump database, backup lokal, log, atau file konfigurasi rahasia.
- Periksa riwayat Git; menghapus rahasia dari file terbaru tidak menghapusnya dari commit lama.
- Pastikan dataset boleh dipublikasikan dan tidak mengandung informasi pribadi atau data yang tidak diizinkan untuk dibagikan.
- Cantumkan lisensi repositori setelah hak atas kode, data, dan dependensi dipastikan.

## Batasan penelitian

- Pengumpulan data dilakukan selama tiga hari pada empat perangkat yang diukur secara bergantian.
- Target model merupakan hasil rekonstruksi/integrasi daya dari pembacaan sensor, bukan pengukuran pembanding dari alat referensi terkalibrasi.
- Pengujian akurasi sensor secara bersamaan dengan alat ukur referensi belum memiliki bukti yang dapat digunakan dalam penelitian.
- Validasi Nested Leave-One-Day-Out V7 bersifat retrospektif dan tidak sama dengan pengujian prospektif.
- Model final V8 dilatih ulang menggunakan seluruh sampel siap model dan belum diuji pada dataset independen baru.
- Keberhasilan pengiriman MQTT tidak dengan sendirinya membuktikan pesan telah tersimpan ke database.

## Sitasi dan atribusi

Cantumkan sumber pustaka yang mendukung protokol, perangkat, library, framework, dan metode yang digunakan. Periksa lisensi masing-masing library serta ketentuan penggunaan dataset sebelum redistribusi.

## Status Pengembangan

Implementasi utama sistem telah tersedia dalam repositori, mencakup:

- Firmware ESP32 dengan sensor PZEM-004T dan komunikasi MQTT.
- Backend FastAPI untuk penerimaan data sensor, penyimpanan, monitoring, dan layanan prediksi.
- Dashboard Laravel dan frontend monitoring.
- Dataset penelitian dan script pengembangan Random Forest.
- Hasil evaluasi Nested Leave-One-Day-Out V7.
- Artefak model Random Forest versi sebelumnya dan model final V8.

Model V8 menggunakan Random Forest pada kondisi MESIN-CUCI-01 dengan kondisi WASH apabila persyaratan riwayat pembacaan terpenuhi. Kondisi operasi lainnya menggunakan Baseline Power sesuai konfigurasi model.

Evaluasi V7 merupakan validasi internal retrospektif, bukan pengujian independen terhadap model final V8. Pengembangan dan pengujian lanjutan masih dapat dilakukan untuk meningkatkan sistem.
