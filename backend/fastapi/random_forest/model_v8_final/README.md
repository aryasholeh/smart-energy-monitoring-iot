# Random Forest V8 Final Model

Folder ini menyimpan artefak model Random Forest V8
yang digunakan dalam sistem Smart Energy Monitoring.

## Files

- rf_full_lag_v8.pkl: model Random Forest final.
- metadata_v8.json: metadata dan konfigurasi model.
- replay_sensor_v8.csv: data untuk pemeriksaan replay.
- smoke_tests_v8.csv: hasil pemeriksaan smoke test.

## Model Information

- Training samples: 2531
- Training sessions: 27
- Training days: 1–3
- Prediction horizon: 10 seconds
- Target: target_energi_10s_kwh

Metrik evaluasi pada metadata merupakan hasil validasi
internal V7 outer out-of-fold, bukan hasil pengujian
independen model final V8.
