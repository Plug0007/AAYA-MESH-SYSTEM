#include "PacketManager.h"
#include "LoRaManager.h"
#include "RoleController.h"
#include "SensorModule.h"
#include "GatewayQueue.h"

static uint16_t currentPacketID = 0;
static uint16_t lastAckProcessed = 0;
static bool hasProcessedAck = false;

static bool waitingForAck = false;
static uint16_t waitingPacketID = 0;
static unsigned long ackTimeout = 0;
static uint8_t retryCount = 0;

#define ACK_TIMEOUT_MS 3000
#define MAX_RETRIES 3
#define ACTUATOR_PIN 48

struct PacketHistory {
    uint32_t senderID;
    uint16_t packetID;
};

static PacketHistory recentPackets[PACKET_HISTORY_SIZE] = {};
static uint8_t historyIndex = 0;

static uint16_t calculateChecksum(const uint8_t* data, size_t length) {
    uint16_t sum = 0;
    for (size_t i = 0; i < length; i++) sum += data[i];
    return sum;
}

static bool isDuplicate(uint32_t senderID, uint16_t packetID) {
    for (int i = 0; i < PACKET_HISTORY_SIZE; i++) {
        if (recentPackets[i].senderID == senderID &&
            recentPackets[i].packetID == packetID) return true;
    }
    return false;
}

static void storePacket(uint32_t senderID, uint16_t packetID) {
    recentPackets[historyIndex].senderID = senderID;
    recentPackets[historyIndex].packetID = packetID;
    historyIndex = (historyIndex + 1) % PACKET_HISTORY_SIZE;
}

void PacketManager::begin() {
    Serial.println("Starting LoRa...");
    if (!LoRaManager::begin()) Serial.println("LoRa FAILED");
    else Serial.println("LoRa READY");

    Serial.println("Packet Manager Ready");
    if (RoleController::getRole() == ROLE_COLLECTOR) {
        pinMode(ACTUATOR_PIN, OUTPUT);
        digitalWrite(ACTUATOR_PIN, LOW);
    }
}

void PacketManager::update() {
    static unsigned long lastSend = 0;

    if (RoleController::getRole() == ROLE_COLLECTOR) {
        if (!waitingForAck && millis() - lastSend > 5000) {
            MeshPacket packet = {};
            packet.networkID = NETWORK_ID;
            packet.packetType = PACKET_SENSOR_DATA;
            packet.senderID = (uint32_t)(ESP.getEfuseMac() >> 32);
            packet.packetID = currentPacketID++;
            packet.hopCount = 0;
            packet.maxHops = 5;
            SensorModule::buildPayload(packet.payload, packet.payloadLength);

            if (packet.payloadLength > MAX_PAYLOAD_SIZE) {
                Serial.println("Sensor payload rejected: oversized");
                return;
            }
            packet.checksum = calculateChecksum(
                (const uint8_t*)&packet,
                sizeof(MeshPacket) - sizeof(packet.checksum)
            );

            if (LoRaManager::send((uint8_t*)&packet, sizeof(MeshPacket))) {
                Serial.println("Packet Sent - Waiting ACK");
                waitingForAck = true;
                waitingPacketID = packet.packetID;
                ackTimeout = millis();
                retryCount = 0;
            }
            lastSend = millis();
        }

        if (waitingForAck && millis() - ackTimeout > ACK_TIMEOUT_MS) {
            if (retryCount < MAX_RETRIES) {
                Serial.println("ACK Timeout - Retrying");
                waitingForAck = false;
                retryCount++;
            } else {
                Serial.println("ACK Failed - Dropping Packet");
                waitingForAck = false;
            }
        }
    }

    uint8_t buffer[sizeof(MeshPacket)];
    size_t length = sizeof(buffer);
    if (!LoRaManager::receive(buffer, length)) return;
    if (length != sizeof(MeshPacket)) return;

    MeshPacket* received = (MeshPacket*)buffer;
    if (received->networkID != NETWORK_ID) return;

    uint16_t calculated = calculateChecksum(
        buffer, sizeof(MeshPacket) - sizeof(received->checksum)
    );
    if (calculated != received->checksum) return;

    if (received->payloadLength > MAX_PAYLOAD_SIZE) return;
    if (received->packetType < PACKET_SENSOR_DATA ||
        received->packetType > PACKET_ACK) return;

    if (RoleController::getRole() == ROLE_COLLECTOR) {
        if (waitingForAck &&
            received->packetType == PACKET_ACK &&
            received->packetID == waitingPacketID &&
            (!hasProcessedAck || received->packetID != lastAckProcessed)) {
            Serial.println("ACK Received");
            lastAckProcessed = received->packetID;
            hasProcessedAck = true;
            waitingForAck = false;
        }

        if (received->packetType == PACKET_ACTUATOR_COMMAND) {
            if (received->payloadLength == 0 ||
                received->payloadLength > MAX_PAYLOAD_SIZE) return;

            char cmd[MAX_PAYLOAD_SIZE + 1] = {};
            memcpy(cmd, received->payload, received->payloadLength);

            if (strcmp(cmd, "LED_ON") == 0) {
                digitalWrite(ACTUATOR_PIN, HIGH);
                Serial.println("LED ON");
            } else if (strcmp(cmd, "LED_OFF") == 0) {
                digitalWrite(ACTUATOR_PIN, LOW);
                Serial.println("LED OFF");
            }
        }
        return;
    }

    if (received->packetType == PACKET_ACK) return;

    if (received->packetType == PACKET_SENSOR_DATA) {
        // A retransmission of an already accepted packet must be ACKed again;
        // otherwise a lost ACK causes the sender to retry until it gives up.
        if (isDuplicate(received->senderID, received->packetID)) {
            MeshPacket ack = {};
            ack.networkID = NETWORK_ID;
            ack.packetType = PACKET_ACK;
            ack.senderID = (uint32_t)(ESP.getEfuseMac() >> 32);
            ack.packetID = received->packetID;
            ack.checksum = calculateChecksum(
                (const uint8_t*)&ack,
                sizeof(MeshPacket) - sizeof(ack.checksum)
            );
            LoRaManager::send((uint8_t*)&ack, sizeof(MeshPacket));
            return;
        }
        if (received->payloadLength != sizeof(float) * 2) return;

        float temp = 0.0f, humidity = 0.0f;
        memcpy(&temp, received->payload, sizeof(float));
        memcpy(&humidity, received->payload + sizeof(float), sizeof(float));

        // Do not acknowledge data that the gateway queue did not accept.
        if (!GatewayQueue::enqueue(temp, humidity)) {
            Serial.println("Queue rejected packet; ACK withheld");
            return;
        }
        storePacket(received->senderID, received->packetID);

        MeshPacket ack = {};
        ack.networkID = NETWORK_ID;
        ack.packetType = PACKET_ACK;
        ack.senderID = (uint32_t)(ESP.getEfuseMac() >> 32);
        ack.packetID = received->packetID;
        ack.checksum = calculateChecksum(
            (const uint8_t*)&ack,
            sizeof(MeshPacket) - sizeof(ack.checksum)
        );

        if (LoRaManager::send((uint8_t*)&ack, sizeof(MeshPacket))) {
            Serial.println("ACK Sent");
        } else {
            Serial.println("ACK transmission failed");
        }
    }
}

void PacketManager::sendActuatorCommand(String command) {
    if (RoleController::getRole() != ROLE_SINK) return;
    if (command.length() == 0 || command.length() > MAX_PAYLOAD_SIZE) {
        Serial.println("Actuator command rejected: invalid length");
        return;
    }

    MeshPacket packet = {};
    packet.networkID = NETWORK_ID;
    packet.packetType = PACKET_ACTUATOR_COMMAND;
    packet.senderID = (uint32_t)(ESP.getEfuseMac() >> 32);
    packet.packetID = currentPacketID++;
    packet.hopCount = 0;
    packet.maxHops = 5;
    packet.payloadLength = (uint8_t)command.length();
    memcpy(packet.payload, command.c_str(), packet.payloadLength);
    packet.checksum = calculateChecksum(
        (const uint8_t*)&packet,
        sizeof(MeshPacket) - sizeof(packet.checksum)
    );

    LoRaManager::send((uint8_t*)&packet, sizeof(MeshPacket));
}
