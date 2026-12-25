# FastAPI Backend – Smart Energy Monitoring

Folder ini berisi implementasi backend FastAPI untuk sistem Smart Energy Monitoring berbasis IoT.

Backend bertanggung jawab menerima data sensor melalui MQTT, menyimpan pembacaan energi listrik ke PostgreSQL, menyediakan API monitoring dan prediksi energi, serta mengintegrasikan model Random Forest.

## Teknologi

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- MQTT (Paho MQTT)
- Scikit-learn
- Uvicorn

## Struktur Utama

```text
fastapi/
├── main.py
├── database.py
├── models.py
├── schemas.py
├── mqtt_client.py
├── prediction_v8_api.py
├── dashboard_v8.py
├── migration_v8.sql
├── requirements.txt
└── random_forest/
```

## Komponen Backend

| File | Fungsi |
|---|---|
| `main.py` | Inisialisasi aplikasi FastAPI dan registrasi router |
| `database.py` | Konfigurasi koneksi PostgreSQL |
| `models.py` | Definisi model database |
| `schemas.py` | Skema validasi data API |
| `mqtt_client.py` | Penerimaan data sensor melalui MQTT |
| `prediction_v8_api.py` | Endpoint dan logika prediksi energi V8 |
| `dashboard_v8.py` | Penyedia dashboard web V8 |
| `migration_v8.sql` | Struktur tabel sesi operasi V8 |
| `requirements.txt` | Daftar dependensi Python |

## Integrasi Sistem

Alur utama sistem:

1. ESP32 membaca parameter listrik melalui sensor PZEM-004T.
2. ESP32 mengirimkan data sensor melalui MQTT.
3. FastAPI menerima data dari broker MQTT.
4. Data pembacaan disimpan ke PostgreSQL.
5. FastAPI menyediakan API untuk monitoring dan prediksi energi.
6. Dashboard menampilkan informasi hasil monitoring dan prediksi.

## Prediksi Energi V8

Implementasi prediksi V8 menggunakan pendekatan Random Forest dan baseline sesuai konfigurasi perangkat serta kondisi operasi.

Prediksi menggunakan horizon 10 detik berikutnya dengan satuan target kWh. Implementasi V8 memanfaatkan riwayat pembacaan dalam sesi operasi yang sama.

## Konfigurasi

Konfigurasi koneksi database dan broker MQTT harus disesuaikan dengan lingkungan masing-masing.

Jangan mengunggah file konfigurasi lokal yang berisi password, kredensial, atau informasi rahasia.

## Menjalankan Backend

Instal dependensi:

```bash
pip install -r requirements.txt
```

Jalankan aplikasi:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

Dokumentasi API FastAPI tersedia melalui:

```text
http://127.0.0.1:8000/docs
```

Catatan: Perintah dan konfigurasi di atas merupakan contoh untuk lingkungan lokal. Pastikan PostgreSQL dan broker MQTT telah dikonfigurasi serta berjalan sebelum menjalankan sistem secara lengkap.
