#include "WiFiGateway.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include "RoleController.h"

#if __has_include("aaya_secrets.h")
#include "aaya_secrets.h"
#endif

#ifndef AAYA_WIFI_SSID
#define AAYA_WIFI_SSID ""
#endif
#ifndef AAYA_WIFI_PASSWORD
#define AAYA_WIFI_PASSWORD ""
#endif
#ifndef AAYA_HTTP_ENDPOINT
#define AAYA_HTTP_ENDPOINT ""
#endif

static const char* ssid = AAYA_WIFI_SSID;
static const char* password = AAYA_WIFI_PASSWORD;
static const char* serverUrl = AAYA_HTTP_ENDPOINT;

static unsigned long lastReconnectAttempt = 0;
static bool isConnecting = false;

#define WIFI_RETRY_INTERVAL 5000
#define WIFI_CONNECT_TIMEOUT 15000

void WiFiGateway::begin() {
    if (RoleController::getRole() != ROLE_SINK) return;
    if (ssid[0] == '\0') {
        Serial.println("WiFi credentials missing: configure aaya_secrets.h");
        return;
    }

    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(false);
    WiFi.disconnect(true);
    delay(100);

    Serial.println("WiFi Connecting...");
    WiFi.begin(ssid, password);
    isConnecting = true;
    lastReconnectAttempt = millis();
}

void WiFiGateway::maintainConnection() {
    if (RoleController::getRole() != ROLE_SINK) return;
    if (ssid[0] == '\0') return;

    wl_status_t status = WiFi.status();
    if (status == WL_CONNECTED) {
        if (isConnecting) {
            Serial.println("WiFi Connected");
            Serial.print("IP: ");
            Serial.println(WiFi.localIP());
            isConnecting = false;
        }
        return;
    }

    if (isConnecting) {
        if (millis() - lastReconnectAttempt > WIFI_CONNECT_TIMEOUT) {
            Serial.println("WiFi Connect Timeout");
            isConnecting = false;
        }
        return;
    }

    if (millis() - lastReconnectAttempt > WIFI_RETRY_INTERVAL) {
        Serial.println("Reconnecting WiFi...");
        WiFi.disconnect(true);
        delay(100);
        WiFi.begin(ssid, password);
        isConnecting = true;
        lastReconnectAttempt = millis();
    }
}

bool WiFiGateway::sendSensorData(float temp, float humidity) {
    if (RoleController::getRole() != ROLE_SINK) return false;
    if (WiFi.status() != WL_CONNECTED || serverUrl[0] == '\0') return false;

    HTTPClient http;
    if (!http.begin(serverUrl)) return false;
    http.addHeader("Content-Type", "application/json");

    String payload = "{";
    payload += "\"temperature\":" + String(temp) + ",";
    payload += "\"humidity\":" + String(humidity);
    payload += "}";

    int httpResponseCode = http.POST(payload);
    Serial.print("HTTP Response: ");
    Serial.println(httpResponseCode);
    http.end();
    return httpResponseCode >= 200 && httpResponseCode < 300;
}

bool WiFiGateway::isConnected() {
    return WiFi.status() == WL_CONNECTED;
}
