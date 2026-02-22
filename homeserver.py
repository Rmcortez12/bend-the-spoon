"""
Matrix Homeserver Application
Implements core Matrix protocol features for federation and messaging
"""

import sys

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
import redis
import json
import uuid
import hashlib
import hmac
import base64
from datetime import datetime, timedelta
from functools import wraps
import logging

import traceback


# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout,
    force=True
)
logger = logging.getLogger(__name__)

# Disable Flask's default logger and use ours
import logging as log
log.getLogger('werkzeug').setLevel(logging.WARNING)

app = Flask(__name__)
CORS(app)

# Configuration
SERVER_NAME = "matrix.local"
SIGNING_KEY = "base64:unsigned"  # Will be replaced with actual key
DB_CONFIG = {
    "host": "postgres",
    "user": "matrix",
    "password": "matrix_secure_pass",
    "database": "matrix_db"
}
REDIS_CONFIG = {
    "host": "redis",
    "port": 6379,
    "password": "redis_secure_pass",
    "decode_responses": True
}

# Initialize connections
redis_client = redis.Redis(**REDIS_CONFIG)

def get_db():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)

def hash_password(password):
    """Hash password using bcrypt (simplified for demo)"""
    import hashlib
    salt = uuid.uuid4().hex
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${pwd_hash.hex()}"

def verify_password(password, pwd_hash):
    """Verify password against hash"""
    import hashlib
    try:
        salt, hash_hex = pwd_hash.split('$')
        pwd_verify = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return pwd_verify.hex() == hash_hex
    except:
        return False

def require_auth(f):
    """Decorator for endpoints requiring authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return {'error': 'Unauthorized'}, 401
        
        token = auth_header[7:]
        
        try:
            db = get_db()
            cur = db.cursor(cursor_factory=RealDictCursor)
            cur.execute(
                "SELECT user_id FROM auth_tokens WHERE token = %s AND (expires_at IS NULL OR expires_at > NOW())",
                (token,)
            )
            result = cur.fetchone()
            cur.close()
            db.close()
            
            if not result:
                return {'error': 'Invalid token'}, 401
            
            request.user_id = result['user_id']
            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"Auth error: {e}")
            return {'error': 'Auth error'}, 500
    
    return decorated_function

# ==================== Version Endpoints ====================

@app.route('/_matrix/client/versions', methods=['GET'])
def client_versions():
    """Get supported client API versions"""
    return jsonify({
        "versions": ["r0.0.1", "r0.1.0"],
        "unstable_features": {}
    }), 200

@app.route('/_matrix/federation/v1/version', methods=['GET'])
def federation_version():
    """Get federation API version"""
    return jsonify({
        "server": {
            "name": "Bend The Spoon",
            "version": "0.1.0"
        }
    }), 200

# ==================== User Registration & Auth ====================

@app.route('/_matrix/client/r0/register', methods=['POST'])
def register():
    """User registration endpoint"""
    try:
        data = request.get_json()
        username = data.get('auth', {}).get('user', '') or data.get('user', '')
        password = data.get('password', '')
        
        if not username or not password:
            return {'error': 'Missing username or password'}, 400
        
        if len(password) < 8:
            return {'error': 'Password must be at least 8 characters'}, 400
        
        # Format user ID
        user_id = f"@{username}:{SERVER_NAME}"
        
        db = get_db()
        cur = db.cursor()
        
        # Check if user exists
        cur.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
        if cur.fetchone():
            cur.close()
            db.close()
            return {'error': 'User already exists'}, 409
        
        # Create user
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (user_id, password_hash) VALUES (%s, %s)",
            (user_id, pwd_hash)
        )
        db.commit()
        
        # Generate token
        token = base64.b64encode(uuid.uuid4().bytes).decode()
        cur.execute(
            "INSERT INTO auth_tokens (user_id, token) VALUES (%s, %s)",
            (user_id, token)
        )
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"User registered: {user_id}")
        
        return jsonify({
            "user_id": user_id,
            "access_token": token,
            "home_server": SERVER_NAME,
            "device_id": str(uuid.uuid4())
        }), 200
        
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return {'error': str(e)}, 500

@app.route('/_matrix/client/r0/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        username = data.get('user', '')
        password = data.get('password', '')
        
        if not username or not password:
            return {'error': 'Missing username or password'}, 400
        
        # Format user ID
        user_id = f"@{username}:{SERVER_NAME}"
        
        db = get_db()
        cur = db.cursor(cursor_factory=RealDictCursor)
        
        # Get user
        cur.execute("SELECT user_id, password_hash FROM users WHERE user_id = %s", (user_id,))
        result = cur.fetchone()
        
        if not result or not verify_password(password, result['password_hash']):
            cur.close()
            db.close()
            return {'error': 'Invalid credentials'}, 401
        
        # Generate token
        token = base64.b64encode(uuid.uuid4().bytes).decode()
        device_id = str(uuid.uuid4())
        
        cur.execute(
            "INSERT INTO auth_tokens (user_id, token, device_id) VALUES (%s, %s, %s)",
            (user_id, token, device_id)
        )
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"User logged in: {user_id}")
        
        return jsonify({
            "user_id": user_id,
            "access_token": token,
            "home_server": SERVER_NAME,
            "device_id": device_id
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return {'error': str(e)}, 500

@app.route('/_matrix/client/r0/logout', methods=['POST'])
@require_auth
def logout():
    """User logout endpoint"""
    try:
        token = request.headers.get('Authorization', '')[7:]
        
        db = get_db()
        cur = db.cursor()
        cur.execute("DELETE FROM auth_tokens WHERE token = %s", (token,))
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"User logged out: {request.user_id}")
        
        return jsonify({}), 200
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return {'error': str(e)}, 500

# ==================== Room Management ====================

@app.route('/_matrix/client/r0/createRoom', methods=['POST'])
@require_auth
def create_room():
    """Create a new room"""
    try:
        data = request.get_json()
        room_name = data.get('name', 'Untitled Room')
        room_topic = data.get('topic', '')
        
        room_id = f"!{uuid.uuid4().hex}:{SERVER_NAME}"
        
        db = get_db()
        cur = db.cursor()
        
        # Create room
        cur.execute(
            "INSERT INTO rooms (room_id, name, topic, created_by) VALUES (%s, %s, %s, %s)",
            (room_id, room_name, room_topic, request.user_id)
        )
        
        # Add creator as member
        cur.execute(
            "INSERT INTO room_members (room_id, user_id, membership_state) VALUES (%s, %s, 'join')",
            (room_id, request.user_id)
        )
        
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"Room created: {room_id} by {request.user_id}")
        
        return jsonify({
            "room_id": room_id
        }), 200
        
    except Exception as e:
        logger.error(f"Create room error: {e}")
        return {'error': str(e)}, 500

@app.route('/_matrix/client/r0/join/<room_id>', methods=['POST'])
@require_auth
def join_room(room_id):
    """Join a room"""
    try:
        db = get_db()
        cur = db.cursor(cursor_factory=RealDictCursor)
        
        # Check if room exists
        cur.execute("SELECT room_id FROM rooms WHERE room_id = %s", (room_id,))
        if not cur.fetchone():
            cur.close()
            db.close()
            return {'error': 'Room not found'}, 404
        
        # Add member
        cur.execute(
            "INSERT INTO room_members (room_id, user_id, membership_state) VALUES (%s, %s, 'join') ON CONFLICT (room_id, user_id) DO UPDATE SET membership_state = 'join'",
            (room_id, request.user_id)
        )
        
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"User {request.user_id} joined room {room_id}")
        
        return jsonify({
            "room_id": room_id
        }), 200
        
    except Exception as e:
        logger.error(f"Join room error: {e}")
        return {'error': str(e)}, 500

@app.route('/_matrix/client/r0/rooms/<room_id>/members', methods=['GET'])
@require_auth
def get_room_members(room_id):
    """Get room members"""
    try:
        db = get_db()
        cur = db.cursor(cursor_factory=RealDictCursor)
        
        cur.execute(
            """SELECT user_id, membership_state FROM room_members 
               WHERE room_id = %s AND membership_state = 'join'""",
            (room_id,)
        )
        
        members = [row['user_id'] for row in cur.fetchall()]
        cur.close()
        db.close()
        
        return jsonify({
            "joined": members
        }), 200
        
    except Exception as e:
        logger.error(f"Get members error: {e}")
        return {'error': str(e)}, 500

# ==================== Messaging ====================

@app.route('/_matrix/client/r0/rooms/<room_id>/send/m.room.message', methods=['POST'])
@require_auth
def send_message(room_id):
    """Send a message to a room"""
    try:
        data = request.get_json()
        msg_body = data.get('body', '')
        msg_type = data.get('msgtype', 'm.text')
        
        if not msg_body:
            return {'error': 'Message body required'}, 400
        
        event_id = f"$event_{uuid.uuid4().hex}"
        timestamp = int(datetime.now().timestamp() * 1000)
        
        db = get_db()
        cur = db.cursor(cursor_factory=RealDictCursor)
        
        # Verify user is in room
        cur.execute(
            "SELECT 1 FROM room_members WHERE room_id = %s AND user_id = %s AND membership_state = 'join'",
            (room_id, request.user_id)
        )
        
        if not cur.fetchone():
            cur.close()
            db.close()
            return {'error': 'Not in room'}, 403
        
        # Store event
        content = {
            "body": msg_body,
            "msgtype": msg_type
        }
        
        cur.execute(
            """INSERT INTO events 
               (event_id, room_id, sender, event_type, content, timestamp) 
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (event_id, room_id, request.user_id, 'm.room.message', 
             json.dumps(content), timestamp)
        )
        
        db.commit()
        cur.close()
        db.close()
        
        logger.info(f"Message sent to {room_id} by {request.user_id}")
        
        return jsonify({
            "event_id": event_id
        }), 200
        
    except Exception as e:
        logger.error(f"Send message error: {e}")
        return {'error': str(e)}, 500

@app.route('/_matrix/client/r0/rooms/<room_id>/messages', methods=['GET'])
@require_auth
def get_messages(room_id):
    """Get messages from a room"""
    try:
        direction = request.args.get('dir', 'b')  # b=backward, f=forward
        limit = int(request.args.get('limit', 50))
        
        db = get_db()
        cur = db.cursor(cursor_factory=RealDictCursor)
        
        # Verify user is in room
        cur.execute(
            "SELECT 1 FROM room_members WHERE room_id = %s AND user_id = %s AND membership_state = 'join'",
            (room_id, request.user_id)
        )
        
        if not cur.fetchone():
            cur.close()
            db.close()
            return {'error': 'Not in room'}, 403
        
        # Get messages
        order = "DESC" if direction == "b" else "ASC"
        cur.execute(
            f"""SELECT event_id, sender, event_type, content, timestamp 
               FROM events WHERE room_id = %s 
               ORDER BY timestamp {order} LIMIT %s""",
            (room_id, limit)
        )
        
        events = []
        for row in cur.fetchall():
            try:
                content = row['content']
                logger.info(f"Content type: {type(content)}, value: {content}")
                # Handle both string and dict types from psycopg2
                if isinstance(content, dict):
                    # Already parsed as dict by psycopg2 JSONB
                    content_dict = content
                elif isinstance(content, str):
                    # Need to parse from JSON string
                    content_dict = json.loads(content)
                else:
                    content_dict = content
                    
                events.append({
                    "event_id": row['event_id'],
                    "sender": row['sender'],
                    "type": row['event_type'],
                    "content": content_dict,
                    "origin_server_ts": row['timestamp']
                })
            except Exception as e:
                logger.error(f"Error parsing event: {e}, content type: {type(row['content'])}, content: {row['content']}")
                raise
        
        cur.close()
        db.close()
        
        response_data = {
            "chunk": events,
            "start": "t0",
            "end": "t100"
        }

        logger.info(f"Retrieved {len(events)} messages from room {room_id} for user {request.user_id}")
        
        try:
            
            # Test JSON serialization
            json.dumps(response_data)
        except Exception as e:
            logger.error(f"JSON serialization error: {e}")
            for i, event in enumerate(events):
                logger.error(f"Event {i}: {event}")
            raise
        
        # Return as plain dict and let Flask serialize it
        return response_data, 200
        
    except Exception as e:
        logger.error(f"Get messages error: {e}")
        logger.error(traceback.format_exc())
        return {'error': str(e)}, 500

# ==================== Health & Status ====================

@app.route('/', methods=['GET'])
def health():
    """Health check endpoint"""
    return {
        "status": "ok",
        "server": SERVER_NAME,
        "version": "0.1.0"
    }, 200

@app.errorhandler(404)
def not_found(e):
    return {'error': 'Endpoint not found'}, 404

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return {'error': 'Internal server error'}, 500

if __name__ == '__main__':
    # print("=" * 60, flush=True)
    # print("🚀 Matrix Homeserver Starting", flush=True)
    # print("=" * 60, flush=True)
    # logger.info("Matrix Homeserver Starting on 0.0.0.0:8008")
    # app.run(host='0.0.0.0', port=8008, debug=False, use_reloader=False)
    app.run(host='0.0.0.0', port=8008, debug=False)