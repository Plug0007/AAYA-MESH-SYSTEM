#include "GatewayQueue.h"
#include "MQTTGateway.h"
#include <SPIFFS.h>

static SensorData queueBuffer[QUEUE_SIZE];
static uint8_t head = 0;
static uint8_t tail = 0;
static uint8_t count = 0;

#define QUEUE_FILE "/queue.dat"
#define QUEUE_MAGIC 0x41415941UL
#define QUEUE_VERSION 1

#pragma pack(push, 1)
struct QueueHeader {
    uint32_t magic;
    uint8_t version;
    uint8_t head;
    uint8_t tail;
    uint8_t count;
    uint16_t payloadBytes;
};
#pragma pack(pop)

static bool saveToFlash() {
    const String tempPath = String(QUEUE_FILE) + ".tmp";
    File file = SPIFFS.open(tempPath, FILE_WRITE);
    if (!file) return false;

    QueueHeader header = {
        QUEUE_MAGIC, QUEUE_VERSION, head, tail, count,
        (uint16_t)sizeof(queueBuffer)
    };

    bool ok = file.write((const uint8_t*)&header, sizeof(header)) == sizeof(header);
    if (ok) {
        ok = file.write((const uint8_t*)queueBuffer, sizeof(queueBuffer)) == sizeof(queueBuffer);
    }
    file.flush();
    file.close();

    if (!ok) {
        SPIFFS.remove(tempPath);
        return false;
    }

    SPIFFS.remove(QUEUE_FILE);
    return SPIFFS.rename(tempPath, QUEUE_FILE);
}

static void loadFromFlash() {
    if (!SPIFFS.exists(QUEUE_FILE)) return;

    File file = SPIFFS.open(QUEUE_FILE, FILE_READ);
    if (!file) return;

    QueueHeader header = {};
    bool valid = file.read((uint8_t*)&header, sizeof(header)) == sizeof(header);
    valid = valid && header.magic == QUEUE_MAGIC;
    valid = valid && header.version == QUEUE_VERSION;
    valid = valid && header.head < QUEUE_SIZE;
    valid = valid && header.tail < QUEUE_SIZE;
    valid = valid && header.count <= QUEUE_SIZE;
    valid = valid && header.payloadBytes == sizeof(queueBuffer);
    valid = valid && file.size() == sizeof(header) + sizeof(queueBuffer);

    SensorData restored[QUEUE_SIZE] = {};
    if (valid) {
        valid = file.read((uint8_t*)restored, sizeof(restored)) == sizeof(restored);
    }
    file.close();

    if (!valid) {
        Serial.println("Queue file invalid; starting with an empty queue");
        head = tail = count = 0;
        memset(queueBuffer, 0, sizeof(queueBuffer));
        SPIFFS.remove(QUEUE_FILE);
        return;
    }

    head = header.head;
    tail = header.tail;
    count = header.count;
    memcpy(queueBuffer, restored, sizeof(queueBuffer));
    Serial.print("Queue restored | Size: ");
    Serial.println(count);
}

void GatewayQueue::begin() {
    head = tail = count = 0;
    memset(queueBuffer, 0, sizeof(queueBuffer));
    loadFromFlash();
}

bool GatewayQueue::enqueue(float temp, float humidity) {
    if (count >= QUEUE_SIZE) {
        Serial.println("Queue Full - Dropping Data");
        return false;
    }

    const uint8_t previousTail = tail;
    const uint8_t previousCount = count;
    queueBuffer[tail].temp = temp;
    queueBuffer[tail].humidity = humidity;
    tail = (tail + 1) % QUEUE_SIZE;
    count++;

    if (!saveToFlash()) {
        tail = previousTail;
        count = previousCount;
        Serial.println("Queue persistence failed; refusing packet");
        return false;
    }

    Serial.print("Enqueued | Queue size: ");
    Serial.println(count);
    return true;
}

void GatewayQueue::process() {
    if (count == 0 || !MQTTGateway::isConnected()) return;

    SensorData &data = queueBuffer[head];
    if (!MQTTGateway::publishSensor(data.temp, data.humidity)) return;

    const uint8_t previousHead = head;
    const uint8_t previousCount = count;
    head = (head + 1) % QUEUE_SIZE;
    count--;

    if (!saveToFlash()) {
        // Restore the in-memory entry if the durable dequeue record failed.
        head = previousHead;
        count = previousCount;
        Serial.println("Queue dequeue persistence failed; retaining item");
        return;
    }

    Serial.println("Packet flushed from queue");
    if (count == 0) Serial.println("Queue Empty");
}

uint8_t GatewayQueue::getSize() {
    return count;
}
