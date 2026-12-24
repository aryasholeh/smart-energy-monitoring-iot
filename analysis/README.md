# Analysis

Folder ini menyimpan skrip dan hasil analisis evaluasi
model prediksi energi pada penelitian Smart Energy Monitoring.

## Evaluasi Model

Evaluasi menggunakan metode Nested Leave-One-Day-Out
pada tiga hari pengumpulan data.

## Struktur

- hasil_v7_nested_day_validation/: hasil evaluasi internal V7.
- Skrip evaluasi utama tersedia di:
  backend/fastapi/random_forest/
  experiment_v7_nested_day_validation.py

## Catatan

Hasil evaluasi V7 merupakan validasi internal retrospektif
menggunakan outer out-of-fold, bukan pengujian independen
model final V8.
