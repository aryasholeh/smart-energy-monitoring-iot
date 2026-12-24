
import json
import paho.mqtt.client as mqtt

from database import SessionLocal
from models import EnergyReading

# Konfigurasi MQTT Broker
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "smart-energy/sensor-data"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("MQTT BERHASIL TERHUBUNG!")

        client.subscribe(MQTT_TOPIC)

        print(f"Berlangganan topic: {MQTT_TOPIC}")
    else:
        print(f"Koneksi MQTT gagal. Kode: {reason_code}")


def on_message(client, userdata, message):
    db = SessionLocal()

    try:
        # Membaca pesan MQTT sebagai JSON
        payload = message.payload.decode("utf-8")
        data = json.loads(payload)

        print("DATA MQTT DITERIMA!")
        print("Topic:", message.topic)
        print("Payload:", payload)

        # Memasukkan data sensor ke model database
        reading = EnergyReading(
            device_id=data["device_id"],
            voltage=data.get("voltage"),
            current=data.get("current"),
            power=data.get("power"),
            energy=data.get("energy"),
            frequency=data.get("frequency"),
            power_factor=data.get("power_factor")
        )

        # Menyimpan data ke PostgreSQL
        db.add(reading)
        db.commit()
        db.refresh(reading)

        print("DATA BERHASIL DISIMPAN KE POSTGRESQL!")
        print("ID Data:", reading.id)
        print("Device ID:", reading.device_id)

    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        db.rollback()
        print("DATA MQTT TIDAK VALID:", error)

    except Exception as error:
        db.rollback()
        print("GAGAL MENYIMPAN DATA KE POSTGRESQL:", error)

    finally:
        db.close()


def create_mqtt_client():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="smart-energy-fastapi"
    )

    client.on_connect = on_connect
    client.on_message = on_message

    return client