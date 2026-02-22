#!/bin/bash

# Quick test script to verify the Matrix homeserver is working

set -e

BASE_URL="http://localhost:80"
REGISTER_URL="$BASE_URL/_matrix/client/r0/register"
LOGIN_URL="$BASE_URL/_matrix/client/r0/login"
CREATE_ROOM_URL="$BASE_URL/_matrix/client/r0/createRoom"
SEND_MSG_URL="$BASE_URL/_matrix/client/r0/rooms"

# Generate unique usernames for each test run
ALICE_USER="alice_$(date +%s)"
BOB_USER="bob_$(date +%s)"

echo "🚀 Testing Matrix Homeserver..."
echo ""

# Test 1: Check version endpoint
echo "1️⃣  Testing version endpoint..."
curl -s "$BASE_URL/_matrix/client/versions" | jq . || echo "Version check failed"
echo ""

# Test 2: Register user
echo "2️⃣  Registering user '$ALICE_USER'..."
ALICE_RESPONSE=$(curl -s -X POST "$REGISTER_URL" \
  -H "Content-Type: application/json" \
  -d "{\"user\":\"$ALICE_USER\",\"password\":\"password123\"}")
echo "$ALICE_RESPONSE" | jq .
ALICE_TOKEN=$(echo "$ALICE_RESPONSE" | jq -r '.access_token')
ALICE_ID=$(echo "$ALICE_RESPONSE" | jq -r '.user_id')
echo "Alice token: $ALICE_TOKEN"
echo "Alice ID: $ALICE_ID"
echo ""

# Test 3: Register second user
echo "3️⃣  Registering user '$BOB_USER'..."
BOB_RESPONSE=$(curl -s -X POST "$REGISTER_URL" \
  -H "Content-Type: application/json" \
  -d "{\"user\":\"$BOB_USER\",\"password\":\"password456\"}")
echo "$BOB_RESPONSE" | jq .
BOB_TOKEN=$(echo "$BOB_RESPONSE" | jq -r '.access_token')
BOB_ID=$(echo "$BOB_RESPONSE" | jq -r '.user_id')
echo ""

# Test 4: Create room by Alice
echo "4️⃣  Alice creating a room..."
ROOM_RESPONSE=$(curl -s -X POST "$CREATE_ROOM_URL" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -d '{"name":"Test Room","topic":"Testing Matrix"}')
echo "$ROOM_RESPONSE" | jq .
ROOM_ID=$(echo "$ROOM_RESPONSE" | jq -r '.room_id')
echo "Room ID: $ROOM_ID"
echo ""

# Test 5: Bob joins room
echo "5️⃣  Bob joining the room..."
curl -s -X POST "$BASE_URL/_matrix/client/r0/join/$ROOM_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $BOB_TOKEN" | jq .
echo ""

# Test 6: Get room members
echo "6️⃣  Getting room members..."
curl -s -X GET "$SEND_MSG_URL/$ROOM_ID/members" \
  -H "Authorization: Bearer $ALICE_TOKEN" | jq .
echo ""

# Test 7: Alice sends message
echo "7️⃣  Alice sending a message..."
MSG_RESPONSE=$(curl -s -X POST "$SEND_MSG_URL/$ROOM_ID/send/m.room.message" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -d '{"body":"Hello Bob!","msgtype":"m.text"}')
echo "$MSG_RESPONSE" | jq .
echo ""

# Test 8: Bob sends reply
echo "8️⃣  Bob sending a reply..."
curl -s -X POST "$SEND_MSG_URL/$ROOM_ID/send/m.room.message" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $BOB_TOKEN" \
  -d '{"body":"Hi Alice!","msgtype":"m.text"}' | jq .
echo ""

# Test 9: Get room messages
echo "9️⃣  Getting room messages..."
curl -s -X GET "$SEND_MSG_URL/$ROOM_ID/messages?dir=b&limit=10" \
  -H "Authorization: Bearer $ALICE_TOKEN" | jq .
echo ""

echo "✅ All tests complete!"
