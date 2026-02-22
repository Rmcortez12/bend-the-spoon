#!/bin/bash

# Quick start guide - run this to test the homeserver interactively

set -e

BASE_URL="http://localhost"
API_PREFIX="_matrix/client/r0"

echo "🚀 Matrix Homeserver - Quick Start Guide"
echo "========================================"
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Step 1: Register a new user${NC}"
echo "==============================="
echo ""
echo "Run this command to register (replace alice and password123 with your choice):"
echo ""
echo -e "${GREEN}curl -X POST http://localhost/_matrix/client/r0/register \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d '{\"user\":\"alice\",\"password\":\"password123\"}'${NC}"
echo ""
echo "Response will include:"
echo "  - user_id: Your Matrix ID (@alice:matrix.local)"
echo "  - access_token: Use this for authentication"
echo ""

# Get user input
read -p "Enter username (default: alice): " USERNAME
USERNAME=${USERNAME:-alice}
read -sp "Enter password (default: password123): " PASSWORD
PASSWORD=${PASSWORD:-password123}
echo ""

# Register user
echo "Registering user '$USERNAME'..."
RESPONSE=$(curl -s -X POST "http://localhost/$API_PREFIX/register" \
  -H "Content-Type: application/json" \
  -d "{\"user\":\"$USERNAME\",\"password\":\"$PASSWORD\"}")

echo "$RESPONSE" | jq .

USER_ID=$(echo "$RESPONSE" | jq -r '.user_id')
ACCESS_TOKEN=$(echo "$RESPONSE" | jq -r '.access_token')

if [ "$USER_ID" = "null" ] || [ -z "$USER_ID" ]; then
  echo "❌ Registration failed"
  exit 1
fi

echo ""
echo "✅ User registered successfully!"
echo "   User ID: $USER_ID"
echo "   Access Token: $ACCESS_TOKEN"
echo ""

# Step 2: Create a room
echo -e "${BLUE}Step 2: Create a room${NC}"
echo "======================="
echo ""
echo "Creating a room..."
ROOM_RESPONSE=$(curl -s -X POST "http://localhost/$API_PREFIX/createRoom" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{"name":"My Test Room","topic":"A room for testing"}')

echo "$ROOM_RESPONSE" | jq .

ROOM_ID=$(echo "$ROOM_RESPONSE" | jq -r '.room_id')

if [ "$ROOM_ID" = "null" ] || [ -z "$ROOM_ID" ]; then
  echo "❌ Room creation failed"
  exit 1
fi

echo ""
echo "✅ Room created!"
echo "   Room ID: $ROOM_ID"
echo ""

# Step 3: Send a message
echo -e "${BLUE}Step 3: Send a message${NC}"
echo "======================="
echo ""
echo "Sending a message to the room..."
MSG_RESPONSE=$(curl -s -X POST "http://localhost/$API_PREFIX/rooms/$ROOM_ID/send/m.room.message" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{"body":"Hello from the Matrix!","msgtype":"m.text"}')

echo "$MSG_RESPONSE" | jq .

EVENT_ID=$(echo "$MSG_RESPONSE" | jq -r '.event_id')

if [ "$EVENT_ID" = "null" ] || [ -z "$EVENT_ID" ]; then
  echo "❌ Message sending failed"
  exit 1
fi

echo ""
echo "✅ Message sent!"
echo "   Event ID: $EVENT_ID"
echo ""

# Step 4: Helpful commands
echo -e "${BLUE}Step 4: Other useful commands${NC}"
echo "=============================="
echo ""
echo "📝 Get room members:"
echo -e "${GREEN}curl -H 'Authorization: Bearer $ACCESS_TOKEN' \\"
echo "  http://localhost/$API_PREFIX/rooms/$ROOM_ID/members | jq${NC}"
echo ""
echo "💬 Send another message:"
echo -e "${GREEN}curl -X POST http://localhost/$API_PREFIX/rooms/$ROOM_ID/send/m.room.message \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -H 'Authorization: Bearer $ACCESS_TOKEN' \\"
echo "  -d '{\"body\":\"Your message here\",\"msgtype\":\"m.text\"}' | jq${NC}"
echo ""
echo "🚪 Logout:"
echo -e "${GREEN}curl -X POST http://localhost/$API_PREFIX/logout \\"
echo "  -H 'Authorization: Bearer $ACCESS_TOKEN' | jq${NC}"
echo ""
echo ""
echo -e "${BLUE}💡 Tips:${NC}"
echo "  • Save your access token: $ACCESS_TOKEN"
echo "  • Save your room ID: $ROOM_ID"
echo "  • Use 'jq' to format JSON responses (install with: brew install jq)"
echo "  • Create a new user to test multi-user messaging"
echo "  • Run 'docker-compose logs synapse -f' to see server logs"
echo ""
echo "🎉 You're ready to use the Matrix homeserver!"
