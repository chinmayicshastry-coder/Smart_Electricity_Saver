/*
  Smart Electricity Saver: ESP32 measurement sender starter.
  Replace placeholders with a calibrated sensor driver and device credentials.
  Do not connect mains voltage directly to the ESP32. Use a properly isolated
  sensor/relay module and qualified electrical installation.
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* API_URL = "http://YOUR_SERVER:5000/api/readings";
const int APPLIANCE_ID = 1; // Must match an appliance row in the database.
const unsigned long SEND_INTERVAL_MS = 15000;
unsigned long lastSend = 0;

float readPowerWatts() {
  // TODO: replace with readings from your calibrated current/power sensor.
  return 0.0f;
}

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print('.'); }
  Serial.println("\nWiFi connected");
}

void loop() {
  if (millis() - lastSend < SEND_INTERVAL_MS) return;
  lastSend = millis();
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(API_URL); // Use HTTPS and device authentication outside local prototyping.
  http.addHeader("Content-Type", "application/json");
  StaticJsonDocument<128> payload;
  payload["appliance_id"] = APPLIANCE_ID;
  payload["power_w"] = readPowerWatts();
  payload["voltage_v"] = 0; // Replace with measured voltage, or omit if unavailable.
  String body; serializeJson(payload, body);
  int status = http.POST(body);
  Serial.printf("Reading upload HTTP %d\n", status);
  http.end();
}
