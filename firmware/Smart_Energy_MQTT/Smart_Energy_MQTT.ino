
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <MycilaPZEM.h>
#include <math.h>

// =====================================
// KONFIGURASI WIFI
// =====================================
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// =====================================
// KONFIGURASI MQTT
// =====================================
const char* MQTT_BROKER = "YOUR_MQTT_BROKER_IP";
const int MQTT_PORT = 1883;

const char* MQTT_TOPIC = "smart-energy/sensor-data";
const char* DEVICE_ID = "LAMPU-01";

// =====================================
// OBJEK WIFI DAN MQTT
// =====================================
WiFiClient espClient;
PubSubClient mqttClient(espClient);

// =====================================
// OBJEK PZEM
// =====================================
Mycila::PZEM pzem;

// Variabel untuk menyimpan hasil pembacaan
float voltage = NAN;
float current = NAN;
float power = NAN;
float energy = NAN;
float frequency = NAN;
float powerFactor = NAN;

bool readingReady = false;

// Interval pembacaan dan pengiriman
unsigned long previousMillis = 0;
const unsigned long interval = 10000;

// =====================================
// CALLBACK PZEM
// =====================================
void setupPZEMCallback() {

  pzem.setCallback([](Mycila::PZEM::EventType event,
                      const Mycila::PZEM::Data& data) {

    if (event == Mycila::PZEM::EventType::EVT_READ) {

      voltage = data.voltage;
      current = data.current;
      power = data.activePower;
      energy = data.activeEnergy / 1000.0;
      frequency = data.frequency;
      powerFactor = data.powerFactor;

      readingReady = true;

    } else if (event == Mycila::PZEM::EventType::EVT_READ_ERROR) {

      Serial.println("PZEM ERROR: Pembacaan tidak valid!");
      readingReady = false;

    } else if (event == Mycila::PZEM::EventType::EVT_READ_TIMEOUT) {

      Serial.println("PZEM TIMEOUT: Tidak menerima respons!");
      readingReady = false;
    }
  });
}

// =====================================
// KONEKSI WIFI
// =====================================
void connectWiFi() {

  Serial.println();
  Serial.println("Menghubungkan ke WiFi...");

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WIFI BERHASIL TERHUBUNG!");

  Serial.print("IP ESP32: ");
  Serial.println(WiFi.localIP());
}

// =====================================
// KONEKSI MQTT
// =====================================
void connectMQTT() {

  while (!mqttClient.connected()) {

    Serial.print("Menghubungkan ke MQTT...");

    if (mqttClient.connect(DEVICE_ID)) {

      Serial.println(" BERHASIL!");

    } else {

      Serial.print(" GAGAL, kode: ");
      Serial.println(mqttClient.state());

      delay(3000);
    }
  }
}

// =====================================
// SETUP
// =====================================
void setup() {

  Serial.begin(115200);
  delay(1500);

  Serial.println();
  Serial.println("================================");
  Serial.println(" SMART ENERGY MONITORING");
  Serial.println(" PZEM + WIFI + MQTT");
  Serial.println("================================");

  // Inisialisasi PZEM
  pzem.begin(Serial1, 5, 27, 0x01, false);

  // Daftarkan callback PZEM
  setupPZEMCallback();

  // Hubungkan WiFi
  connectWiFi();

  // Konfigurasi MQTT
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);

  // Hubungkan MQTT
  connectMQTT();

  Serial.println("SISTEM SIAP!");
}

// =====================================
// LOOP
// =====================================
void loop() {

  // Periksa koneksi WiFi
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  // Periksa koneksi MQTT
  if (!mqttClient.connected()) {
    connectMQTT();
  }

  mqttClient.loop();

  unsigned long currentMillis = millis();

  if (currentMillis - previousMillis >= interval) {

    previousMillis = currentMillis;

    // Reset status pembacaan
    readingReady = false;

    // Minta pembacaan PZEM
    bool success = pzem.read();

    if (!success || !readingReady) {

      Serial.println("PEMBACAAN PZEM GAGAL!");
      return;
    }

    // Periksa validitas data
    if (!isfinite(voltage) ||
        !isfinite(current) ||
        !isfinite(power) ||
        !isfinite(energy) ||
        !isfinite(frequency) ||
        !isfinite(powerFactor)) {

      Serial.println("DATA PZEM TIDAK VALID!");
      return;
    }

    // Susun data menjadi JSON
    char payload[300];

    snprintf(
      payload,
      sizeof(payload),
      "{\"device_id\":\"%s\","
      "\"voltage\":%.2f,"
      "\"current\":%.3f,"
      "\"power\":%.2f,"
      "\"energy\":%.3f,"
      "\"frequency\":%.2f,"
      "\"power_factor\":%.3f}",
      DEVICE_ID,
      voltage,
      current,
      power,
      energy,
      frequency,
      powerFactor
    );

    // Tampilkan hasil pembacaan
    Serial.println();
    Serial.println("========== DATA PZEM ==========");

    Serial.printf("Voltage      : %.2f V\n", voltage);
    Serial.printf("Current      : %.3f A\n", current);
    Serial.printf("Power        : %.2f W\n", power);
    Serial.printf("Energy       : %.3f kWh\n", energy);
    Serial.printf("Frequency    : %.2f Hz\n", frequency);
    Serial.printf("Power Factor : %.3f\n", powerFactor);

    Serial.println();
    Serial.println("========== MQTT ===============");
    Serial.println(payload);

    // Kirim data ke MQTT
    bool published = mqttClient.publish(
      MQTT_TOPIC,
      payload
    );

    if (published) {

      Serial.println("STATUS: DATA BERHASIL DIKIRIM KE MQTT!");

    } else {

      Serial.println("STATUS: PENGIRIMAN MQTT GAGAL!");
    }

    Serial.println("================================");
  }
}