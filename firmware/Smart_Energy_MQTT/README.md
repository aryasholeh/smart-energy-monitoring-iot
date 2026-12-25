# Smart Energy MQTT

Firmware utama ESP32 untuk membaca parameter listrik dari
PZEM-004T dan mengirimkannya melalui MQTT.
## Library Dependencies

The firmware uses the following Arduino libraries:

| Library | Version | Architecture |
|---|---|---|
| MycilaPZEM | 8.0.5 | ESP32 |
| PubSubClient | 2.8 | All architectures |

Other included components:
- Arduino.h
- WiFi.h
- math.h

## Hardware Configuration

- Microcontroller: ESP32
- Energy meter: PZEM-004T V4.0 100 A
- Current Transformer: Open-type CT

## MQTT Configuration

| Parameter | Configuration |
|---|---|
| MQTT broker port | 1883 |
| MQTT topic | `smart-energy/sensor-data` |
| Data transmission interval | 10 seconds |

## Wi-Fi and Broker Settings

Before compiling the firmware, configure the following variables:

- `WIFI_SSID`
- `WIFI_PASSWORD`
- `MQTT_BROKER`

The published source code uses placeholders. Replace them with the appropriate local network settings before uploading the firmware to ESP32.

Never publish actual Wi-Fi credentials or private broker information.
