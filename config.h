#pragma once

// Salin file ini menjadi config.h, kemudian isi konfigurasi jaringan lokal.
// Jangan isi kredensial Wi-Fi asli pada file contoh yang akan di-commit.

#define WIFI_SSID_VALUE "GANTI_DENGAN_SSID_WIFI"
#define WIFI_PASSWORD_VALUE "GANTI_DENGAN_PASSWORD_WIFI"

// Alamat broker harus dapat dijangkau oleh ESP32 melalui jaringan Wi-Fi.
// Nilai di bawah merupakan alamat broker pada lingkungan pengembangan yang
// tercatat di proyek; sesuaikan dengan alamat broker pada jaringan Anda.
#define MQTT_BROKER_HOST "192.168.0.108"
#define MQTT_BROKER_PORT 1883
