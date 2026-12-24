from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import main
import models


def buat_data_sensor(**kwargs):
    data = {
        "device_id": "LAMPU-01",
        "voltage": 231.0,
        "current": 0.080,
        "power": 12.6,
        "frequency": 50.0,
        "power_factor": 0.68,
        "recorded_at": datetime.now(timezone.utc)
    }

    data.update(kwargs)

    sensor = MagicMock(spec=models.EnergyReading)

    for key, value in data.items():
        setattr(sensor, key, value)

    return sensor


def jalankan_prediksi(sensor):
    database_palsu = MagicMock()

    database_palsu.query.return_value.filter.return_value.order_by.return_value.first.return_value = sensor

    def override_get_db():
        yield database_palsu

    main.app.dependency_overrides[main.get_db] = override_get_db

    mqtt_palsu = MagicMock()

    try:
        with patch.object(main, "create_mqtt_client", return_value=mqtt_palsu):
            from fastapi.testclient import TestClient

            with TestClient(main.app) as client:
                with patch.object(
                    main.prediction_model,
                    "predict",
                    return_value=[0.0001]
                ):
                    response = client.get(
                        "/api/predict-energy",
                        params={
                            "device_id": "LAMPU-01",
                            "operating_condition": "ON"
                        }
                    )

        return response

    finally:
        main.app.dependency_overrides.pop(main.get_db, None)


def test_data_sensor_normal():
    response = jalankan_prediksi(buat_data_sensor())

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_arus_melebihi_batas():
    response = jalankan_prediksi(
        buat_data_sensor(current=0.15)
    )

    assert response.status_code == 422
    assert "arus" in response.json()["detail"]["message"]


def test_daya_melebihi_batas():
    response = jalankan_prediksi(
        buat_data_sensor(power=20)
    )

    assert response.status_code == 422
    assert "daya" in response.json()["detail"]["message"]


def test_tegangan_di_luar_batas():
    response = jalankan_prediksi(
        buat_data_sensor(voltage=260)
    )

    assert response.status_code == 422
    assert "Tegangan" in response.json()["detail"]["message"]


def test_frekuensi_di_luar_batas():
    response = jalankan_prediksi(
        buat_data_sensor(frequency=60)
    )

    assert response.status_code == 422
    assert "Frekuensi" in response.json()["detail"]["message"]


def test_power_factor_di_luar_batas():
    response = jalankan_prediksi(
        buat_data_sensor(power_factor=1.2)
    )

    assert response.status_code == 422
    assert "Power factor" in response.json()["detail"]["message"]


def test_data_sensor_kedaluwarsa():
    waktu_lama = datetime.now(timezone.utc) - timedelta(seconds=120)

    response = jalankan_prediksi(
        buat_data_sensor(recorded_at=waktu_lama)
    )

    assert response.status_code == 409
    assert "kedaluwarsa" in response.json()["detail"]["message"]