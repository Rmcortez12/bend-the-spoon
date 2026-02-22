# Matrix Federation Architecture

## Network Topology: Friend Collaboration Across Servers

```
┌──────────────────────────────────────────────────────────────────────────┐
│                          Internet / Matrix Network                        │
└──────────────────────────────────────────────────────────────────────────┘

    ┌─────────────────────────┐              ┌─────────────────────────┐
    │   SERVER A (alice.com)  │              │   SERVER B (bob.com)    │
    │                         │              │                         │
    │  ┌──────────────────┐   │              │  ┌──────────────────┐   │
    │  │ Client (Alice)   │   │              │  │ Client (Bob)     │   │
    │  │ @alice:alice.com │   │              │  │ @bob:bob.com     │   │
    │  └────────┬─────────┘   │              │  └────────┬─────────┘   │
    │           │             │              │           │             │
    │  ┌────────▼──────────┐  │              │  ┌────────▼──────────┐  │
    │  │  Nginx (Proxy)    │  │              │  │  Nginx (Proxy)    │  │
    │  │  Port 8008 (C2S)  │  │              │  │  Port 8008 (C2S)  │  │
    │  │  Port 8448 (Fed)  │  │              │  │  Port 8448 (Fed)  │  │
    │  └────────┬──────────┘  │              │  └────────┬──────────┘  │
    │           │             │              │           │             │
    │  ┌────────▼──────────────────┐         │  ┌────────▼──────────────────┐
    │  │  Synapse Homeserver       │         │  │  Synapse Homeserver       │
    │  │  - User Auth              │         │  │  - User Auth              │
    │  │  - Room Management        │         │  │  - Room Management        │
    │  │  - Event Distribution     │         │  │  - Event Distribution     │
    │  └────────┬──────┬───────────┘         │  └────────┬──────┬───────────┘
    │           │      │                     │           │      │             │
    │  ┌────────▼──┐  ┌▼──────────────┐      │  ┌────────▼──┐  ┌▼──────────────┐
    │  │PostgreSQL │  │   Redis       │      │  │PostgreSQL │  │   Redis       │
    │  │ Events    │  │   Sessions    │      │  │ Events    │  │   Sessions    │
    │  │ Users     │  │   State Cache │      │  │ Users     │  │   State Cache │
    │  └───────────┘  └───────────────┘      │  └───────────┘  └───────────────┘
    │                                        │                                 │
    └────────────────────────────────────────┼─────────────────────────────────┘
                        S2S Federation       │
                        (Port 8448)          │
                        ◄────────────────────┘

    ┌─────────────────────────┐
    │  SERVER C (charlie.com) │
    │                         │
    │  ┌──────────────────┐   │
    │  │ Client (Charlie) │   │
    │  │ @charlie:...     │   │
    │  └────────┬─────────┘   │
    │           │             │
    │  ┌────────▼──────────┐  │
    │  │  Nginx (Proxy)    │  │
    │  │  Port 8008 (C2S)  │  │
    │  │  Port 8448 (Fed)  │  │
    │  └────────┬──────────┘  │
    │           │             │
    │  ┌────────▼──────────────────┐
    │  │  Synapse Homeserver       │
    │  │  - User Auth              │
    │  │  - Room Management        │
    │  │  - Event Distribution     │
    │  └────────┬──────┬───────────┘
    │           │      │             │
    │  ┌────────▼──┐  ┌▼──────────────┐
    │  │PostgreSQL │  │   Redis       │
    │  │ Events    │  │   Sessions    │
    │  │ Users     │  │   State Cache │
    │  └───────────┘  └───────────────┘
    │                                 │
    └─────────┬──────────────────────────┘
              │ S2S Federation
              │ (Port 8448)
              ◄──────────────────┐
                                  │
                    All servers intercommunicate
                    via Matrix S2S protocol
```

## User Collaboration Flow

```
Alice (@alice:alice.com)          Bob (@bob:bob.com)
            │                             │
            │                             │
            ├─── Client Library ──────────┤
            │   (matrix-js-sdk)           │
            │                             │
            ▼                             ▼
    Homeserver A (alice.com)    Homeserver B (bob.com)
            │                             │
            │  ◄─── S2S Federation ───►  │
            │     (verify signatures)    │
            │     (sync events)          │
            │                             │
            ├─ Create Room ──────────────┤
            │  (both servers maintain    │
            │   copy of room state)      │
            │                             │
            ├─ Send Message ─────────────┤
            │  (event signed by           │
            │   alice.com server)         │
            │                             │
            ▼                             ▼
        Database A              Database B
        (persists event)        (persists event)
            │                             │
            ├─ Synchronize ──────────────┤
            │  (backfill/forward sync)    │
            │                             │
            ▼                             ▼
        Alice sees              Bob sees
        complete                complete
        message history         message history
```

## Docker Compose Service Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Docker Network: matrix_net                   │
│                                                                  │
│  ┌──────────────────┐    ┌──────────────────┐                  │
│  │   alice.postgres │    │   bob.postgres   │                  │
│  │   Port: 5432     │    │   Port: 5432     │                  │
│  │   Volume: /data  │    │   Volume: /data  │                  │
│  └──────────────────┘    └──────────────────┘                  │
│         ▲                        ▲                              │
│         │                        │                              │
│  ┌──────┴───────────┐    ┌──────┴───────────┐                  │
│  │ alice.redis      │    │ bob.redis        │                  │
│  │ Port: 6379       │    │ Port: 6379       │                  │
│  └──────┬───────────┘    └──────┬───────────┘                  │
│         │                        │                              │
│  ┌──────┴───────────┐    ┌──────┴───────────┐                  │
│  │ alice.synapse    │    │ bob.synapse      │                  │
│  │ C2S: 8008        │    │ C2S: 8008        │                  │
│  │ S2S: 8448        │    │ S2S: 8448        │                  │
│  └──────┬───────────┘    └──────┬───────────┘                  │
│         │                        │                              │
│         │   ◄─ S2S ──────────►   │                              │
│         │   Port 8448            │                              │
│         │                         │                              │
│  ┌──────┴───────────┐    ┌──────┴───────────┐                  │
│  │ alice.nginx      │    │ bob.nginx        │                  │
│  │ Port: 8008/8448  │    │ Port: 8008/8448  │                  │
│  └──────────────────┘    └──────────────────┘                  │
│         ▲                        ▲                              │
└─────────┼────────────────────────┼──────────────────────────────┘
          │                        │
      localhost              localhost
      Port 8008              Port 8008
      Port 8448              Port 8448
```

## Event Flow: Message from Alice to Bob

```
1. Alice Types Message
   ├─ Client: POST /_matrix/client/v3/rooms/{room_id}/send/m.room.message
   └─ Body: {"body": "Hello Bob!", "msgtype": "m.text"}

2. Alice's Homeserver (alice.com)
   ├─ Validate user @alice:alice.com
   ├─ Check room membership
   ├─ Sign event with server key
   ├─ Persist to local database
   └─ State: Event stored with event_id, timestamp, hash

3. Federation: alice.com → bob.com
   ├─ Identify federated servers in room
   ├─ POST /_matrix/federation/v1/send/{txn_id}
   ├─ Include signed event
   ├─ Include state updates
   └─ Verify TLS certificates

4. Bob's Homeserver (bob.com)
   ├─ Validate signature from alice.com
   ├─ Check room state auth rules
   ├─ Persist event to local database
   ├─ Update room state cache
   └─ Queue for sync to clients

5. Bob's Client
   ├─ GET /_matrix/client/v3/sync
   ├─ Receive new events
   ├─ Display message: "Alice: Hello Bob!"
   └─ Mark as read

6. Read Receipt
   ├─ Bob's client sends read receipt
   ├─ Bob's server forwards to alice.com
   └─ Alice sees "read" indicator
```

## Communication Protocols

| Protocol | Port | Direction | Purpose |
|----------|------|-----------|---------|
| C2S HTTP | 8008 | Client → Server | Client connections, message send/receive |
| C2S WS | 8008 | Client → Server | WebSocket for real-time sync |
| S2S HTTPS | 8448 | Server → Server | Federation, event propagation, state sync |
| DB | 5432 | Local | PostgreSQL connections (internal) |
| Cache | 6379 | Local | Redis connections (internal) |

