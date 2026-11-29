/*
 * ESP32 sensor node -> sends JSON readings to the FastAPI server (HTTP) or an MQTT broker.
 *
 * Libraries (Arduino Library Manager): DHT sensor library (Adafruit), Adafruit Unified Sensor,
 *                                      PubSubClient, ArduinoJson
 * Wiring: DHT22 data -> GPIO 4 ; vibration sensor analog out -> GPIO 34
 * NOTE: use a test key here; for real deployments use HTTPS + per-device keys.
 */
#include <WiFi.h>
#include <HTTPClient.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ---- CONFIG ----
const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASSWORD";
const char* DEVICE_ID = "sensor-01";
const char* API_URL   = "http://192.168.1.10:8000/readings";  // PC running uvicorn
const char* API_KEY   = "dev-key-change-me";
const char* MQTT_HOST = "192.168.1.10";
const int   MQTT_PORT = 1883;
const bool  USE_MQTT  = false;                                 // false = HTTP
const unsigned long SEND_EVERY_MS = 5000;
// -----------------

#define DHTPIN 4
#define DHTTYPE DHT22
#define VIB_PIN 34

DHT dht(DHTPIN, DHTTYPE);
WiFiClient wifi;
PubSubClient mqtt(wifi);
unsigned long lastSend = 0;

float readVibrationG() {
  // crude peak-to-peak of ADC over ~100 ms; calibrate for your sensor
  int mn = 4095, mx = 0;
  unsigned long t0 = millis();
  while (millis() - t0 < 100) {
    int v = analogRead(VIB_PIN);
    if (v < mn) mn = v;
    if (v > mx) mx = v;
  }
  return (mx - mn) / 4095.0f * 4.0f;   // approx 0-4 g
}

void connectWiFi() {
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nWiFi connected: " + WiFi.localIP().toString());
}

void connectMqtt() {
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  while (!mqtt.connected()) {
    if (!mqtt.connect(DEVICE_ID)) delay(2000);
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();
  if (USE_MQTT) connectMqtt();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWiFi();
  if (USE_MQTT) { if (!mqtt.connected()) connectMqtt(); mqtt.loop(); }

  if (millis() - lastSend < SEND_EVERY_MS) return;
  lastSend = millis();

  float t = dht.readTemperature();
  float h = dht.readHumidity();
  float v = readVibrationG();
  if (isnan(t) || isnan(h)) { Serial.println("DHT read failed, skipping"); return; }

  StaticJsonDocument<200> doc;
  doc["device_id"] = DEVICE_ID;
  doc["temperature"] = t;
  doc["humidity"] = h;
  doc["vibration"] = v;
  char body[200];
  serializeJson(doc, body);

  if (USE_MQTT) {
    String topic = String("iot/") + DEVICE_ID + "/readings";
    mqtt.publish(topic.c_str(), body);
  } else {
    HTTPClient http;
    http.begin(API_URL);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-API-Key", API_KEY);
    int code = http.POST(body);
    Serial.printf("POST %d -> %s\n", code, body);
    http.end();
  }
}
