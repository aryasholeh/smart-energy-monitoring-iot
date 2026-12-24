# FastAPI Backend

Folder ini berisi source code backend Smart Energy Monitoring.

Komponen utama:
- main.py: aplikasi dan endpoint FastAPI.
- mqtt_client.py: penerimaan data MQTT.
- database.py: konfigurasi koneksi PostgreSQL.
- models.py: pemetaan tabel database.
- schemas.py: validasi struktur data API.
- test_db.py: pengujian koneksi database.
- test_prediction.py: pengujian layanan prediksi.

## Catatan

Konfigurasi database dan kredensial disimpan melalui
environment variable, bukan ditulis langsung dalam source code.
