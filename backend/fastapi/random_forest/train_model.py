
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ==========================================
# 1. PERSIAPAN DIREKTORI
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "energy_prediction_dataset.csv"

RESULT_DIR = BASE_DIR / "hasil_evaluasi"
MODEL_DIR = BASE_DIR / "model"

RESULT_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)


# ==========================================
# 2. MEMBACA DATASET
# ==========================================

df = pd.read_csv(DATA_PATH)

print("=" * 55)
print("RANDOM FOREST REGRESSION")
print("=" * 55)

print("Jumlah seluruh sampel:", len(df))


# ==========================================
# 3. MENENTUKAN FITUR DAN TARGET
# ==========================================

numeric_features = [
    "voltage",
    "current",
    "power",
    "frequency",
    "power_factor"
]

categorical_features = [
    "device_id",
    "operating_condition"
]

target = "target_energi_kwh"

# Pemeriksaan kolom dan nilai kosong
required_columns = numeric_features + categorical_features + [
    target, "research_day"
]

if df[required_columns].isnull().any().any():
    raise ValueError("Dataset memiliki nilai kosong!")

X = df[numeric_features + categorical_features]
y = df[target]


# ==========================================
# 4. PEMBAGIAN TRAINING DAN TESTING
# ==========================================

train_mask = df["research_day"].isin([1, 2])
test_mask = df["research_day"] == 3

X_train = X.loc[train_mask]
X_test = X.loc[test_mask]

y_train = y.loc[train_mask]
y_test = y.loc[test_mask]

print("\nPEMBAGIAN DATA")
print("Data training:", len(X_train))
print("Data testing :", len(X_test))

if len(X_train) != 1785 or len(X_test) != 910:
    raise ValueError("Jumlah data training/testing tidak sesuai!")

# Pastikan semua kategori testing dikenal saat training
for column in categorical_features:
    unknown = set(X_test[column]) - set(X_train[column])

    if unknown:
        raise ValueError(
            f"Kategori baru pada {column}: {unknown}"
        )


# ==========================================
# 5. PREPROCESSING
# ==========================================

preprocessor = ColumnTransformer(
    transformers=[
        ("numerik", "passthrough", numeric_features),
        (
            "kategori",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features
        )
    ]
)


# ==========================================
# 6. MEMBANGUN RANDOM FOREST
# ==========================================

rf_pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "model",
            RandomForestRegressor(
                n_estimators=300,
                max_features=1.0,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
        )
    ]
)


# ==========================================
# 7. MELATIH MODEL
# ==========================================

print("\nMelatih Random Forest...")

rf_pipeline.fit(X_train, y_train)

print("Pelatihan Random Forest selesai!")


# ==========================================
# 8. PREDIKSI RANDOM FOREST
# ==========================================

y_pred = rf_pipeline.predict(X_test)


# ==========================================
# 9. BASELINE
# ==========================================

baseline = DummyRegressor(strategy="mean")

baseline.fit(X_train, y_train)

y_baseline = baseline.predict(X_test)


# ==========================================
# 10. EVALUASI MODEL
# ==========================================

def calculate_metrics(actual, predicted):
    return {
        "MAE_kWh": mean_absolute_error(actual, predicted),
        "RMSE_kWh": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted)
    }


rf_metrics = calculate_metrics(y_test, y_pred)
baseline_metrics = calculate_metrics(y_test, y_baseline)

comparison = pd.DataFrame([
    {
        "model": "Random Forest",
        **rf_metrics
    },
    {
        "model": "Baseline Mean",
        **baseline_metrics
    }
])

comparison["MAE_Wh"] = comparison["MAE_kWh"] * 1000
comparison["RMSE_Wh"] = comparison["RMSE_kWh"] * 1000

comparison.to_csv(
    RESULT_DIR / "perbandingan_model.csv",
    index=False
)


# ==========================================
# 11. EVALUASI BERDASARKAN PERANGKAT
# ==========================================

device_results = []

test_devices = df.loc[test_mask, "device_id"]

for device in sorted(test_devices.unique()):

    device_mask = test_devices == device

    actual = y_test.loc[device_mask]
    predicted = pd.Series(
        y_pred,
        index=y_test.index
    ).loc[device_mask]

    metrics = calculate_metrics(actual, predicted)

    device_results.append({
        "device_id": device,
        "jumlah_sampel": len(actual),
        **metrics
    })

device_df = pd.DataFrame(device_results)

device_df["MAE_Wh"] = device_df["MAE_kWh"] * 1000
device_df["RMSE_Wh"] = device_df["RMSE_kWh"] * 1000

device_df.to_csv(
    RESULT_DIR / "evaluasi_per_perangkat.csv",
    index=False
)


# ==========================================
# 12. MENYIMPAN HASIL PREDIKSI
# ==========================================

prediction_results = df.loc[
    test_mask,
    [
        "research_day",
        "device_id",
        "operating_condition",
        "session_id",
        "id_pembacaan",
        "waktu_pembacaan",
        target
    ]
].copy()

prediction_results["prediksi_random_forest_kwh"] = y_pred
prediction_results["prediksi_baseline_kwh"] = y_baseline

prediction_results.to_csv(
    RESULT_DIR / "hasil_prediksi_testing.csv",
    index=False
)


# ==========================================
# 13. FEATURE IMPORTANCE
# ==========================================

feature_names = (
    rf_pipeline
    .named_steps["preprocessor"]
    .get_feature_names_out()
)

importances = (
    rf_pipeline
    .named_steps["model"]
    .feature_importances_
)

importance_df = pd.DataFrame({
    "fitur": feature_names,
    "importance": importances
}).sort_values(
    "importance",
    ascending=False
)

importance_df.to_csv(
    RESULT_DIR / "feature_importance.csv",
    index=False
)


# ==========================================
# 14. MENYIMPAN MODEL
# ==========================================

joblib.dump(
    rf_pipeline,
    MODEL_DIR / "random_forest_energy.pkl"
)


# ==========================================
# 15. MENAMPILKAN HASIL
# ==========================================

print("\n" + "=" * 55)
print("HASIL PERBANDINGAN MODEL")
print("=" * 55)

print(comparison.to_string(index=False))

print("\nEVALUASI BERDASARKAN PERANGKAT")
print(device_df.to_string(index=False))

print("\n10 FITUR PALING PENTING")
print(importance_df.head(10).to_string(index=False))

print("\n" + "=" * 55)
print("SELURUH PROSES SELESAI")
print("=" * 55)

print("Hasil evaluasi:", RESULT_DIR)
print("Model tersimpan:", MODEL_DIR)
