# How to Use the Matrix Homeserver

## Quick Start (Interactive)

```bash
chmod +x quickstart.sh
./quickstart.sh
```

This script will guide you through:
1. ✅ Creating a user
2. ✅ Creating a room  
3. ✅ Sending a message
4. ✅ Managing sessions

---

## Manual Usage

### 1. Start the Server

```bash
# Start all containers
./start.sh

# Or manually:
docker-compose up -d

# Check status
docker-compose ps
```

### 2. Register a User

```bash
curl -X POST http://localhost/_matrix/client/r0/register \
  -H 'Content-Type: application/json' \
  -d '{
    "user": "alice",
    "password": "SecurePassword123"
  }'
```

**Response:**
```json
{
  "access_token": "TOKEN_HERE",
  "device_id": "DEVICE_ID",
  "home_server": "matrix.local",
  "user_id": "@alice:matrix.local"
}
```

Save the `access_token` - you'll need it for all requests.

### 3. Create a Room

```bash
TOKEN="TOKEN_FROM_REGISTER"

curl -X POST http://localhost/_matrix/client/r0/createRoom \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "My Room",
    "topic": "A room for chatting"
  }'
```

**Response:**
```json
{
  "room_id": "!abc123:matrix.local"
}
```

### 4. Send a Message

```bash
TOKEN="TOKEN_FROM_REGISTER"
ROOM_ID="!abc123:matrix.local"

curl -X POST http://localhost/_matrix/client/r0/rooms/$ROOM_ID/send/m.room.message \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "body": "Hello Matrix!",
    "msgtype": "m.text"
  }'
```

**Response:**
```json
{
  "event_id": "$event_123"
}
```

### 5. Invite Someone to the Room

First, register a second user:

```bash
curl -X POST http://localhost/_matrix/client/r0/register \
  -H 'Content-Type: application/json' \
  -d '{
    "user": "bob",
    "password": "BobPassword123"
  }'
```

Then Bob joins the room:

```bash
BOB_TOKEN="BOB_TOKEN"
ROOM_ID="!abc123:matrix.local"

curl -X POST http://localhost/_matrix/client/r0/join/$ROOM_ID \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $BOB_TOKEN"
```

### 6. See Who's in the Room

```bash
ROOM_ID="!abc123:matrix.local"
TOKEN="YOUR_TOKEN"

curl http://localhost/_matrix/client/r0/rooms/$ROOM_ID/members \
  -H "Authorization: Bearer $TOKEN"
```

**Response:**
```json
{
  "joined": [
    "@alice:matrix.local",
    "@bob:matrix.local"
  ]
}
```

### 7. Bob Sends a Message

```bash
BOB_TOKEN="BOB_TOKEN"
ROOM_ID="!abc123:matrix.local"

curl -X POST http://localhost/_matrix/client/r0/rooms/$ROOM_ID/send/m.room.message \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $BOB_TOKEN" \
  -d '{
    "body": "Hi Alice!",
    "msgtype": "m.text"
  }'
```

### 8. Login with Existing Credentials

```bash
curl -X POST http://localhost/_matrix/client/r0/login \
  -H 'Content-Type: application/json' \
  -d '{
    "user": "alice",
    "password": "SecurePassword123"
  }'
```

---

## Using with a Matrix Client

### Element Web (Desktop/Web)

1. Go to: https://app.element.io
2. Click "Sign in"
3. Click "Edit" next to the homeserver URL
4. Change to: `http://localhost` (or `http://YOUR_IP:80`)
5. Enter your username and password
6. Click "Sign in"

### Riot.im (Alternative)

Similar steps as Element Web.

### Mobile Clients

- **Element iOS**: Available on App Store
- **Element Android**: Available on Google Play

For mobile clients, use your machine's IP address instead of `localhost`:
```
http://192.168.1.100  (replace with your actual IP)
```

---

## Environment Variables

If you need to change settings, edit the `docker-compose.yml`:

```yaml
environment:
  SYNAPSE_SERVER_NAME: matrix.local        # Your server name
  POSTGRES_PASSWORD: matrix_secure_pass     # DB password
  REDIS_PASSWORD: redis_secure_pass        # Cache password
```

---

## Troubleshooting

### Check if server is running

```bash
curl http://localhost/_matrix/client/versions
```

Should return:
```json
{
  "versions": ["r0.0.1", "r0.1.0"],
  "unstable_features": {}
}
```

### View server logs

```bash
docker-compose logs synapse -f   # Follow logs
docker-compose logs postgres     # Database logs
docker-compose logs redis        # Cache logs
```

### Stop the server

```bash
docker-compose down
```

### Reset database (clear all data)

```bash
docker-compose down -v   # -v removes volumes
docker-compose up -d     # Restart with fresh database
```

---

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/_matrix/client/versions` | GET | Get supported API versions |
| `/_matrix/client/r0/register` | POST | Register a new user |
| `/_matrix/client/r0/login` | POST | Login with username/password |
| `/_matrix/client/r0/logout` | POST | Logout (requires token) |
| `/_matrix/client/r0/createRoom` | POST | Create a new room |
| `/_matrix/client/r0/join/{roomId}` | POST | Join a room |
| `/_matrix/client/r0/rooms/{roomId}/members` | GET | Get room members |
| `/_matrix/client/r0/rooms/{roomId}/send/m.room.message` | POST | Send a message |

---

## Example: Complete Flow

```bash
# 1. Register Alice
ALICE=$(curl -s -X POST http://localhost/_matrix/client/r0/register \
  -H 'Content-Type: application/json' \
  -d '{"user":"alice","password":"pass123"}')

ALICE_TOKEN=$(echo $ALICE | jq -r '.access_token')
USER_ID=$(echo $ALICE | jq -r '.user_id')

# 2. Create a room
ROOM=$(curl -s -X POST http://localhost/_matrix/client/r0/createRoom \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -d '{"name":"Test Room"}')

ROOM_ID=$(echo $ROOM | jq -r '.room_id')

# 3. Send a message
curl -s -X POST http://localhost/_matrix/client/r0/rooms/$ROOM_ID/send/m.room.message \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -d '{"body":"Hello!","msgtype":"m.text"}' | jq .

echo "✅ Done! Alice sent a message in room $ROOM_ID"
```

---

## Next: Multi-Server Federation

Once you're comfortable with single-server use, check [FEDERATION.md](FEDERATION.md) to learn how to set up multiple homeserver instances that communicate with each other!
