#include "MQTTGateway.h"
#include <WiFi.h>
#include <PubSubClient.h>
#include "RoleController.h"
#include "NodeIdentity.h"
#include "PacketManager.h"

#if __has_include("aaya_secrets.h")
#include "aaya_secrets.h"
#endif

#ifndef AAYA_MQTT_HOST
#define AAYA_MQTT_HOST ""
#endif
#ifndef AAYA_MQTT_PORT
#define AAYA_MQTT_PORT 1883
#endif
#ifndef AAYA_MQTT_USERNAME
#define AAYA_MQTT_USERNAME ""
#endif
#ifndef AAYA_MQTT_PASSWORD
#define AAYA_MQTT_PASSWORD ""
#endif

static const char* mqttServer = AAYA_MQTT_HOST;
static const int mqttPort = AAYA_MQTT_PORT;

WiFiClient espClient;
PubSubClient client(espClient);

static unsigned long lastReconnectAttempt = 0;
static unsigned long lastHeartbeat = 0;

#define MQTT_RETRY_INTERVAL 5000
#define HEARTBEAT_INTERVAL 10000

// Remote commands are deliberately disabled until broker authentication,
// TLS and command authorization are implemented and verified.
static void mqttCallback(char* topic, byte* payload, unsigned int length) {
    (void)topic;
    (void)payload;
    (void)length;
    Serial.println("MQTT command ignored: remote command path disabled by default");
}

void MQTTGateway::begin() {
    if (RoleController::getRole() != ROLE_SINK) return;
    if (mqttServer[0] == '\0') {
        Serial.println("MQTT broker missing: configure aaya_secrets.h");
        return;
    }

    client.setServer(mqttServer, mqttPort);
    client.setCallback(mqttCallback);
    Serial.println("MQTT Gateway Initialized");
}

bool MQTTGateway::isConnected() {
    if (RoleController::getRole() != ROLE_SINK) return false;
    if (WiFi.status() != WL_CONNECTED) return false;
    return client.connected();
}

void MQTTGateway::maintainConnection() {
    if (RoleController::getRole() != ROLE_SINK) return;
    if (WiFi.status() != WL_CONNECTED || mqttServer[0] == '\0') return;

    if (client.connected()) {
        client.loop();
        if (millis() - lastHeartbeat > HEARTBEAT_INTERVAL) {
            String nodeID = NodeIdentity::getNodeID();
            String topic = "mesh/node/" + nodeID + "/heartbeat";
            client.publish(topic.c_str(), "alive", false);
            lastHeartbeat = millis();
        }
        return;
    }

    if (millis() - lastReconnectAttempt > MQTT_RETRY_INTERVAL) {
        Serial.println("Connecting to MQTT...");
        String nodeID = NodeIdentity::getNodeID();
        String statusTopic = "mesh/node/" + nodeID + "/status";

        bool connected = false;
        if (AAYA_MQTT_USERNAME[0] != '\0') {
            connected = client.connect(
                ("AAYA_" + nodeID).c_str(),
                AAYA_MQTT_USERNAME,
                AAYA_MQTT_PASSWORD,
                statusTopic.c_str(),
                1,
                true,
                "offline"
            );
        } else {
            connected = client.connect(
                ("AAYA_" + nodeID).c_str(),
                statusTopic.c_str(),
                1,
                true,
                "offline"
            );
        }

        if (connected) {
            Serial.println("MQTT Connected");
            client.publish(statusTopic.c_str(), "online", true);
        } else {
            Serial.print("MQTT Failed, rc=");
            Serial.println(client.state());
        }
        lastReconnectAttempt = millis();
    }
}

bool MQTTGateway::publishSensor(float temp, float humidity) {
    if (RoleController::getRole() != ROLE_SINK) return false;
    if (WiFi.status() != WL_CONNECTED || !client.connected()) return false;

    String nodeID = NodeIdentity::getNodeID();
    String topic = "mesh/node/" + nodeID + "/sensor";

    String payload = "{";
    payload += "\"node\":\"" + nodeID + "\",";
    payload += "\"temperature\":" + String(temp) + ",";
    payload += "\"humidity\":" + String(humidity) + ",";
    payload += "\"timestamp\":" + String(millis());
    payload += "}";

    return client.publish(topic.c_str(), payload.c_str(), false);
}
