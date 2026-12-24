# Hasil Nested Leave-One-Day-Out V7

Folder ini berisi hasil evaluasi model prediksi energi
menggunakan validasi Nested Leave-One-Day-Out.

## Isi Folder

- hasil_prediksi_oof_v7.csv: hasil prediksi outer out-of-fold.
- pemilihan_model_per_fold.csv: hasil pemilihan metode per fold.
- evaluasi_per_hari.csv: evaluasi berdasarkan hari penelitian.
- evaluasi_per_perangkat.csv: evaluasi berdasarkan perangkat.
- evaluasi_per_kondisi.csv: evaluasi berdasarkan kondisi operasi.
- evaluasi_per_sesi.csv: evaluasi berdasarkan sesi.
- skor_inner_per_kondisi.csv: hasil evaluasi inner validation.
- perbandingan_oof_v7.csv: perbandingan metode prediksi.
- data_ditolak.csv: data yang tidak memenuhi kriteria.
- data_warmup.csv: data warm-up fitur historis.
- metodologi.json: konfigurasi dan informasi evaluasi.

## Catatan

Hasil ini merupakan evaluasi internal V7.
Metrik yang dihasilkan bukan skor pengujian independen
model final V8.
