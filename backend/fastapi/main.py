
from typing import Optional
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import pandas as pd

from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from contextlib import asynccontextmanager
from mqtt_client import create_mqtt_client

import models
import schemas
from database import SessionLocal

# Lokasi model Random Forest
BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = (
    BASE_DIR
    / "random_forest"
    / "model"
    / "random_forest_energy.pkl"
)

# Memuat model Random Forest
prediction_model = joblib.load(MODEL_PATH)

print("Model Random Forest berhasil dimuat!")

# Batas validasi arus dan daya berdasarkan perangkat dan kondisi operasi.
SENSOR_LIMITS = {
    ("KIPAS-01", "SPEED_1"): {"current": 0.24, "power": 54},
    ("KIPAS-01", "SPEED_2"): {"current": 0.25, "power": 57},
    ("KIPAS-01", "SPEED_3"): {"current": 0.28, "power": 63},

    ("LAMPU-01", "ON"): {"current": 0.10, "power": 16},

    ("MAGIC-COM-02", "COOK"): {"current": 2.20, "power": 500},
    ("MAGIC-COM-02", "WARM"): {"current": 0.26, "power": 60},

    ("MESIN-CUCI-01", "WASH"): {"current": 1.30, "power": 290},
    ("MESIN-CUCI-01", "SPIN"): {"current": 1.70, "power": 390},
    ("MESIN-CUCI-01", "JEDA_BILAS_MANUAL"): {"current": 0.05, "power": 2}
}

# Batas umum validasi parameter listrik.
GENERAL_SENSOR_LIMITS = {
    "voltage": {"min": 200, "max": 250},
    "frequency": {"min": 45, "max": 55},
    "power_factor": {"min": 0, "max": 1}
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Membuat koneksi MQTT
    mqtt_client = create_mqtt_client()

    mqtt_client.connect(
        "127.0.0.1",
        1883,
        60
    )

    mqtt_client.loop_start()

    app.state.mqtt_client = mqtt_client

    print("MQTT Client berhasil dijalankan!")

    yield

    # Memutuskan koneksi MQTT ketika FastAPI berhenti
    mqtt_client.loop_stop()
    mqtt_client.disconnect()

    print("MQTT Client dihentikan!")

app = FastAPI(
    title="Smart Energy Monitoring API",
    description="Backend untuk sistem monitoring dan prediksi konsumsi listrik berbasis IoT",
    version="1.0.0",
    lifespan=lifespan
)


# Membuat koneksi database untuk setiap request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Endpoint utama
@app.get("/")
def read_root():
    return {
        "message": "Smart Energy Monitoring API berhasil dijalankan",
        "status": "success"
    }


# Endpoint pemeriksaan API
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Smart Energy Monitoring API"
    }


# POST: Menyimpan data sensor ke PostgreSQL
@app.post(
    "/api/sensor-data",
    response_model=schemas.EnergyReadingResponse,
    status_code=201
)
def create_sensor_data(
    sensor_data: schemas.EnergyReadingCreate,
    db: Session = Depends(get_db)
):
    new_reading = models.EnergyReading(
        device_id=sensor_data.device_id,
        voltage=sensor_data.voltage,
        current=sensor_data.current,
        power=sensor_data.power,
        energy=sensor_data.energy,
        frequency=sensor_data.frequency,
        power_factor=sensor_data.power_factor
    )

    db.add(new_reading)
    db.commit()
    db.refresh(new_reading)

    return new_reading



# GET: Menampilkan data sensor dari PostgreSQL
@app.get(
    "/api/sensor-data",
    response_model=list[schemas.EnergyReadingResponse]
)
def get_sensor_data(
    device_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db)
):
    query = db.query(models.EnergyReading)

    if device_id:
        query = query.filter(
            models.EnergyReading.device_id == device_id
        )

    if start_date:
        query = query.filter(
            models.EnergyReading.recorded_at >= start_date
        )

    if end_date:
        query = query.filter(
            models.EnergyReading.recorded_at < end_date
        )

    readings = (
        query
        .order_by(models.EnergyReading.recorded_at.desc())
        .limit(limit)
        .all()
    )

    return readings


# ==========================================
# PREDIKSI KONSUMSI ENERGI RANDOM FOREST
# ==========================================

@app.get("/api/predict-energy")
def predict_energy(
    device_id: str,
    operating_condition: str,
    db: Session = Depends(get_db)
):
    # Daftar kondisi operasi yang diperbolehkan.
    valid_conditions = {
        "MESIN-CUCI-01": [
            "WASH",
            "JEDA_BILAS_MANUAL",
            "SPIN"
        ],
        "MAGIC-COM-02": [
            "COOK",
            "WARM"
        ],
        "KIPAS-01": [
            "SPEED_1",
            "SPEED_2",
            "SPEED_3"
        ],
        "LAMPU-01": [
            "ON"
        ]
    }

    # Memeriksa perangkat.
    if device_id not in valid_conditions:
        raise HTTPException(
            status_code=400,
            detail="Perangkat tidak dikenal."
        )

    # Memeriksa kondisi operasi.
    if operating_condition not in valid_conditions[device_id]:
        raise HTTPException(
            status_code=400,
            detail="Kondisi operasi tidak sesuai dengan perangkat."
        )

    # Mengambil pembacaan sensor terbaru.
    latest_reading = (
        db.query(models.EnergyReading)
        .filter(
            models.EnergyReading.device_id == device_id,
            models.EnergyReading.voltage.isnot(None),
            models.EnergyReading.current.isnot(None),
            models.EnergyReading.power.isnot(None),
            models.EnergyReading.frequency.isnot(None),
            models.EnergyReading.power_factor.isnot(None)
        )
        .order_by(
            models.EnergyReading.recorded_at.desc()
        )
        .first()
    )

    if latest_reading is None:
        raise HTTPException(
            status_code=404,
            detail="Data sensor lengkap tidak ditemukan."
        )

    age_seconds = (
        datetime.now(latest_reading.recorded_at.tzinfo)
        - latest_reading.recorded_at
    ).total_seconds()

    if age_seconds > 60:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Data sensor sudah kedaluwarsa. Tidak dapat melakukan prediksi real-time.",
                "recorded_at": latest_reading.recorded_at.isoformat(),
                "age_seconds": round(age_seconds, 2),
                "max_age_seconds": 60
            }
        )

    
    # Mengambil batas sensor berdasarkan perangkat dan kondisi operasi.
    limits = SENSOR_LIMITS[(device_id, operating_condition)]

    sensor_current = float(latest_reading.current)
    sensor_power = float(latest_reading.power)

    # Memeriksa batas arus.
    if not 0 <= sensor_current <= limits["current"]:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Pembacaan arus sensor berada di luar batas yang diizinkan.",
                "device_id": device_id,
                "operating_condition": operating_condition,
                "current": sensor_current,
                "maximum_allowed": limits["current"]
            }
        )

    # Memeriksa batas daya.
    if not 0 <= sensor_power <= limits["power"]:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Pembacaan daya sensor berada di luar batas yang diizinkan.",
                "device_id": device_id,
                "operating_condition": operating_condition,
                "power": sensor_power,
                "maximum_allowed": limits["power"]
            }
        )

    # Mengambil nilai parameter listrik lainnya.
    sensor_voltage = float(latest_reading.voltage)
    sensor_frequency = float(latest_reading.frequency)
    sensor_power_factor = float(latest_reading.power_factor)

    # Memeriksa tegangan.
    if not (
        GENERAL_SENSOR_LIMITS["voltage"]["min"]
        <= sensor_voltage
        <= GENERAL_SENSOR_LIMITS["voltage"]["max"]
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Tegangan sensor berada di luar batas yang diizinkan.",
                "voltage": sensor_voltage,
                "minimum_allowed": 200,
                "maximum_allowed": 250
            }
        )

    # Memeriksa frekuensi.
    if not (
        GENERAL_SENSOR_LIMITS["frequency"]["min"]
        <= sensor_frequency
        <= GENERAL_SENSOR_LIMITS["frequency"]["max"]
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Frekuensi sensor berada di luar batas yang diizinkan.",
                "frequency": sensor_frequency,
                "minimum_allowed": 45,
                "maximum_allowed": 55
            }
        )

    # Memeriksa power factor.
    if not (
        GENERAL_SENSOR_LIMITS["power_factor"]["min"]
        <= sensor_power_factor
        <= GENERAL_SENSOR_LIMITS["power_factor"]["max"]
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Power factor sensor berada di luar batas yang diizinkan.",
                "power_factor": sensor_power_factor,
                "minimum_allowed": 0,
                "maximum_allowed": 1
            }
        )

    # Menyiapkan fitur sesuai model pelatihan.
    input_data = pd.DataFrame([{
        "voltage": float(latest_reading.voltage),
        "current": float(latest_reading.current),
        "power": float(latest_reading.power),
        "frequency": float(latest_reading.frequency),
        "power_factor": float(latest_reading.power_factor),
        "device_id": device_id,
        "operating_condition": operating_condition
    }])

    # Melakukan prediksi.
    prediction_kwh = float(
        prediction_model.predict(input_data)[0]
    )

    return {
        "status": "success",
        "device_id": device_id,
        "operating_condition": operating_condition,
        "sensor_data": {
            "voltage": float(latest_reading.voltage),
            "current": float(latest_reading.current),
            "power": float(latest_reading.power),
            "frequency": float(latest_reading.frequency),
            "power_factor": float(latest_reading.power_factor),
            "recorded_at": latest_reading.recorded_at
        },
        "prediction": {
            "target": "energi_interval_berikutnya",
            "value_kwh": prediction_kwh,
            "value_wh": prediction_kwh * 1000
        }
    }

from prediction_v8_api import create_v8_router

app.include_router(create_v8_router(get_db, SENSOR_LIMITS, GENERAL_SENSOR_LIMITS))

from dashboard_v8 import router as dashboard_v8_router

app.include_router(dashboard_v8_router)
