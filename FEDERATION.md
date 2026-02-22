# Matrix Federation Guide

## What is Federation?

Federation allows multiple Matrix homeservers to communicate with each other. Users on one server can send messages to users on another server, creating a decentralized messaging network.

**Example:**
- Alice on `alice.local` sends a message to Bob on `bob.local`
- Their homeservers communicate via the S2S (Server-to-Server) protocol
- The message is encrypted and signed for security
- Both servers keep a copy of the event

## How Federation Works

```
Alice (@alice:alice.local)          Bob (@bob:bob.local)
            ↓                              ↓
    Homeserver A (alice.local)    Homeserver B (bob.local)
            │                            │
            │  ← S2S Protocol →         │
            │   (Port 8448)             │
            │   TLS Encrypted           │
            │   Cryptographic Verification
```

## Federation Flow

1. **Discovery** - Server A looks up Server B's address via DNS
2. **Connection** - Server A connects to Server B on port 8448
3. **Verification** - Server B checks Server A's TLS certificate
4. **Authentication** - Server A signs requests with its signing key
5. **Event Exchange** - Messages and room state are synchronized
6. **Storage** - Both servers store a copy of events in their databases

## Requirements for Federation

### Per Homeserver:
- ✅ **Public Domain** - Not localhost (e.g., `matrix.example.com`)
- ✅ **DNS SRV Records** - Directory for discovering servers
- ✅ **TLS Certificate** - For encrypted S2S communication
- ✅ **Port 8448 Open** - Publicly accessible federation port
- ✅ **Signing Keys** - For cryptographic event verification
- ✅ **Well-Known Endpoint** - Server discovery information

### Current Status:
- ✅ Homeserver code has federation endpoints (`/_matrix/federation/v1/*`)
- ⚠️ Signing keys not fully implemented
- ⚠️ S2S receiver not complete
- ⚠️ S2S sender not complete
- ⚠️ Well-known endpoint not configured

## Setting Up Local Federation (Testing)

For testing with two instances on the same machine:

### Step 1: Create Second Instance

```bash
# Clone the project or create a second docker-compose setup
mkdir -p ../bend-the-spoon-2
cd ../bend-the-spoon-2
cp -r ../bend-the-spoon/* .

# Modify docker-compose.yml to use different ports and server name
# Change SYNAPSE_SERVER_NAME to "matrix2.local"
# Change ports: 8009, 8449, 81, 444 (avoid conflicts)
```

### Step 2: Update DNS/Hosts

Add to `/etc/hosts`:
```
127.0.0.1  matrix.local matrix2.local
```

### Step 3: Create Signing Keys

In each homeserver, generate signing keys:
```bash
# In homeserver.py, before app.run():
import nacl.signing
key = nacl.signing.SigningKey.generate()
signing_key = f"base64:{base64.b64encode(bytes(key)).decode()}"
```

### Step 4: Configure Well-Known Endpoint

Add to homeserver.py:

```python
@app.route('/.well-known/matrix/server', methods=['GET'])
def well_known_server():
    return jsonify({
        "m.server": f"{SERVER_NAME}:8448"
    }), 200

@app.route('/.well-known/matrix/client', methods=['GET'])
def well_known_client():
    return jsonify({
        "m.homeserver": {
            "base_url": f"http://{SERVER_NAME}:8008"
        }
    }), 200
```

### Step 5: Implement Federation Endpoints

Key endpoints needed:

```python
@app.route('/_matrix/federation/v1/send/<txn_id>', methods=['PUT'])
def federation_send(txn_id):
    """Receive federation transactions from other servers"""
    # Verify signature
    # Process events
    # Store in database
    pass

@app.route('/_matrix/federation/v1/query/profile/<user_id>', methods=['GET'])
def federation_query_profile(user_id):
    """Get user profile for federation"""
    pass

@app.route('/_matrix/federation/v1/invite/<room_id>/<event_id>', methods=['PUT'])
def federation_invite(room_id, event_id):
    """Handle room invites from other servers"""
    pass
```

### Step 6: Implement Server Signing

Every federation request must be signed:

```python
def sign_event(event, server_name, signing_key):
    """Sign an event with server's private key"""
    # Remove signatures
    event_copy = event.copy()
    event_copy.pop('signatures', None)
    
    # Create canonical JSON
    canonical = json.dumps(event_copy, sort_keys=True, separators=(',', ':'))
    
    # Sign with nacl
    signature = signing_key.sign(canonical.encode()).signature
    
    return signature
```

## Setting Up Production Federation

### 1. Get a Domain

Register a domain (e.g., `matrix.example.com`)

### 2. DNS Configuration

```bash
# Add SRV record
_matrix._tcp.example.com SRV 10 0 8448 matrix.example.com

# Add A record
matrix.example.com A YOUR_IP_ADDRESS
```

### 3. SSL Certificates

```bash
# Using Let's Encrypt
sudo certbot certonly --standalone -d matrix.example.com

# Update docker-compose.yml to mount certificates:
volumes:
  - /etc/letsencrypt/live/matrix.example.com/fullchain.pem:/etc/nginx/certs/server.crt
  - /etc/letsencrypt/live/matrix.example.com/privkey.pem:/etc/nginx/certs/server.key
```

### 4. Update Nginx Config

```nginx
server {
    listen 8448 ssl http2;
    server_name matrix.example.com;
    
    ssl_certificate /etc/nginx/certs/server.crt;
    ssl_certificate_key /etc/nginx/certs/server.key;
    
    location /_matrix/federation {
        proxy_pass http://synapse:8008;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
    }
}
```

### 5. Configure Server Name

Update `docker-compose.yml`:
```yaml
environment:
  SYNAPSE_SERVER_NAME: matrix.example.com
```

### 6. Open Firewall

```bash
# Allow port 8448
sudo ufw allow 8448/tcp

# Or with iptables
sudo iptables -A INPUT -p tcp --dport 8448 -j ACCEPT
```

## Testing Federation

Once set up, test with:

```bash
# Check if server is discoverable
curl https://matrix.example.com/.well-known/matrix/server

# Query federation endpoints
curl https://matrix.example.com/_matrix/federation/v1/version

# Send a test event (requires proper signing)
curl -X PUT https://matrix.example.com/_matrix/federation/v1/send/123 \
  -H 'Content-Type: application/json' \
  -d '{...signed event...}'
```

## Matrix Federation Specification

Official specs: https://spec.matrix.org/v1.11/server-server-api/

Key concepts:
- **Events** - Atomic messages/state changes
- **Transactions** - Batches of events
- **Signatures** - Cryptographic verification
- **Backfill** - Historical message sync
- **State Resolution** - Conflict handling

## Common Federation Issues

| Issue | Solution |
|-------|----------|
| Server not discoverable | Check DNS SRV records with `dig _matrix._tcp.example.com SRV` |
| TLS certificate errors | Verify certificate is valid and matches domain |
| Signature verification fails | Check server signing keys are correct |
| Events not propagating | Verify S2S sender/receiver endpoints |
| Connection refused | Check firewall allows port 8448 |

## Next Steps

1. Implement signing key generation
2. Add federation event sender
3. Add federation event receiver
4. Implement event signing verification
5. Add well-known endpoints
6. Deploy with real domain and certificates

## Resources

- [Matrix Spec - Server-Server API](https://spec.matrix.org/latest/server-server-api/)
- [Synapse Federation Documentation](https://matrix-org.github.io/synapse/latest/)
- [Matrix Architecture Overview](https://matrix.org/docs/guides/faq#what-is-matrix)
