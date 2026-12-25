# Random Forest – Energy Prediction

Folder ini berisi dataset, script pelatihan, proses validasi, serta artefak model Random Forest untuk sistem Smart Energy Monitoring berbasis IoT.

## Struktur Folder

```text
random_forest/
├── energy_prediction_dataset.csv
├── experiment_v7_nested_day_validation.py
├── predict_energy_v8.py
├── train_model.py
├── train_model_v8_final.py
├── hasil_v7_nested_day_validation/
├── model/
│   └── random_forest_energy.pkl
└── model_v8_final/
    ├── metadata_v8.json
    ├── replay_sensor_v8.csv
    ├── rf_full_lag_v8.pkl
    └── smoke_tests_v8.csv
```

## Deskripsi Komponen

### 1. Dataset

`energy_prediction_dataset.csv` merupakan dataset yang digunakan dalam pengembangan dan pelatihan model prediksi energi listrik.

### 2. Script

- `train_model.py`: script pelatihan model Random Forest versi sebelumnya.
- `experiment_v7_nested_day_validation.py`: eksperimen evaluasi menggunakan nested day validation.
- `train_model_v8_final.py`: script pelatihan model Random Forest V8.
- `predict_energy_v8.py`: implementasi logika inferensi dan pemilihan metode prediksi V8.

### 3. Hasil Validasi V7

Folder `hasil_v7_nested_day_validation/` berisi hasil evaluasi, prediksi out-of-fold, pemilihan model per fold, serta informasi metodologi validasi.

### 4. Model Lama

Folder `model/` menyimpan artefak model Random Forest versi sebelumnya.

### 5. Model V8 Final

Folder `model_v8_final/` berisi:

- `rf_full_lag_v8.pkl`: artefak model Random Forest V8.
- `metadata_v8.json`: metadata pelatihan, konfigurasi, fitur, dan informasi evaluasi.
- `replay_sensor_v8.csv`: data replay untuk pengujian alur prediksi.
- `smoke_tests_v8.csv`: hasil pengujian dasar model dan alur prediksi.

## Karakteristik Model V8

- Target prediksi: energi listrik untuk horizon 10 detik berikutnya.
- Satuan target: kWh.
- Menggunakan fitur pembacaan sensor dan fitur historis.
- Memanfaatkan dua pembacaan sebelumnya dalam sesi yang sama.
- Random Forest digunakan untuk kondisi MESIN-CUCI-01 dengan kondisi WASH.
- Kondisi perangkat lainnya menggunakan pendekatan baseline sesuai konfigurasi routing V8.

## Catatan Evaluasi

Metrik evaluasi pada metadata V8 berasal dari hasil outer out-of-fold (OOF) pada eksperimen V7. Nilai tersebut merupakan hasil evaluasi retrospektif, bukan hasil pengujian independen terhadap model final yang dilatih ulang menggunakan seluruh data.

Pengujian replay dan smoke test digunakan untuk memeriksa alur inferensi dan mekanisme fallback, bukan sebagai pengganti evaluasi akurasi pada data independen.

## Catatan

Model `.pkl` merupakan artefak hasil pelatihan yang perlu digunakan bersama script inferensi dan dependensi yang sesuai. Jangan menggunakan model dari sumber yang tidak tepercaya.
