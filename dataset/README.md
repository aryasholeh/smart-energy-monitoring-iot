# Dataset Penelitian

Folder ini menyimpan dataset penelitian Smart Energy Monitoring
yang digunakan untuk proses pembentukan target, evaluasi,
dan pelatihan model prediksi energi.

## Dataset Utama

### energy_prediction_dataset.csv

Dataset awal penelitian yang berisi 2.695 baris dan 13 kolom.

Kolom meliputi:

- research_day
- device_id
- operating_condition
- voltage
- current
- power
- frequency
- power_factor
- target_energi_kwh
- interval_detik
- session_id
- id_pembacaan
- waktu_pembacaan

## Pengolahan untuk Model V8

Skrip evaluasi V7 melakukan pembentukan target energi
untuk horizon 10 detik dan pemeriksaan kelengkapan
fitur historis.

Berdasarkan hasil pemrosesan:
- Dataset awal: 2.695 sampel.
- Sampel dengan target energi yang memenuhi kriteria: 2.584.
- Sampel siap model setelah pemeriksaan fitur historis: 2.531.
- Sesi penelitian: 27 sesi dari tiga hari pengumpulan data.

## Catatan

Skrip asli pembentukan dataset awal dari PostgreSQL
belum ditemukan. Oleh karena itu, dataset ini tidak
diklaim sebagai hasil reproduksi dari skrip pembentukan
dataset asli yang belum tersedia.
