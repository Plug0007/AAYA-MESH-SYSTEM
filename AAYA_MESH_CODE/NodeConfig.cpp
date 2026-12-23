#include "NodeConfig.h"

// NodeRole enum values: collector=0, sink=1, relay=2.
// Relay is intentionally excluded from the supported build profiles until
// forwarding and route-loop protection are implemented.
#ifndef AAYA_NODE_ROLE
#define AAYA_NODE_ROLE 1
#endif

#if AAYA_NODE_ROLE < 0 || AAYA_NODE_ROLE > 1
#error "AAYA_NODE_ROLE must be 0 (collector) or 1 (sink); relay is not implemented"
#endif

NodeConfig ConfigManager::load() {
    NodeConfig config;
    config.role = static_cast<NodeRole>(AAYA_NODE_ROLE);
    config.sendInterval = 5000;
    return config;
}
