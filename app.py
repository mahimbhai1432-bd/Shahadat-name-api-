from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import binascii
import data_pb2
import uid_generator_pb2
import my_pb2
import output_pb2
import time
import urllib3
import warnings
import json
import os

# -----------------------------
# Disable Warnings
# -----------------------------
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

app = Flask(__name__)
CORS(app)  # ওয়েবসাইট থেকে কল করার জন্য CORS enable

# -----------------------------
# 🔐 এখানে তোমার UID এবং PASSWORD সেট করো (শুধু একবার)
# -----------------------------
YOUR_UID = "2998073805"        # <-- তোমার UID দিন
YOUR_PASSWORD = "817FD39EE0E9D06F20848DD40A2DF839AFB8EF783D63B9226E88BA037B8ABD0B"  # <-- তোমার পাসওয়ার্ড দিন
# -----------------------------

# AES Configuration
AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

def encrypt_message(data_bytes):
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return cipher.encrypt(pad(data_bytes, AES.block_size))

def encrypt_message_hex(data_bytes):
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    encrypted = cipher.encrypt(pad(data_bytes, AES.block_size))
    return binascii.hexlify(encrypted).decode('utf-8')

# Region Config
def get_base_url(server_name):
    server_name = server_name.upper()
    if server_name == "BD":
        return "https://clientbp.ggpolarbear.com/"
    elif server_name in {"BR", "US", "SAC", "NA"}:
        return "https://client.us.freefiremobile.com/"
    else:
        return "https://clientbp.ggpolarbear.com/"

def get_server_from_token(token):
    try:
        decoded = jwt.decode(token, options={"verify_signature": False})
        return decoded.get("lock_region", "BD").upper()
    except:
        return "BD"

# Token Generate (Auto - তোমার UID/PASSWORD থেকে)
TOKEN_CACHE = {"token": None, "expiry": 0}

def get_token():
    """Auto token generate - কোন পাসওয়ার্ড দিতে হবে না"""
    if TOKEN_CACHE["token"] and time.time() < TOKEN_CACHE["expiry"]:
        return TOKEN_CACHE["token"]
    
    try:
        oauth_url = "https://100067.connect.garena.com/oauth/guest/token/grant"
        payload = {
            'uid': YOUR_UID,
            'password': YOUR_PASSWORD,
            'response_type': "token",
            'client_type': "2",
            'client_secret': "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
            'client_id': "100067"
        }
        
        headers = {
            'User-Agent': "GarenaMSDK/4.0.19P9(SM-M526B ;Android 13;pt;BR;)",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip"
        }

        response = requests.post(oauth_url, data=payload, headers=headers, timeout=10, verify=False)
        response.raise_for_status()
        
        data = response.json()
        
        if 'access_token' not in data:
            return None
        
        access_token = data['access_token']
        open_id = data.get('open_id', '')
        
        platforms = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
        
        for platform_type in platforms:
            result = try_login(open_id, access_token, platform_type)
            if result and 'token' in result:
                TOKEN_CACHE["token"] = result['token']
                TOKEN_CACHE["expiry"] = time.time() + 3600  # 1 hour cache
                return result['token']
        
        return None

    except Exception as e:
        print(f"Error: {e}")
        return None

def try_login(open_id, access_token, platform_type):
    try:
        game_data = my_pb2.GameData()
        game_data.timestamp = "2024-12-05 18:15:32"
        game_data.game_name = "free fire"
        game_data.game_version = 1
        game_data.version_code = "1.123.2"
        game_data.os_info = "Android OS 13 / API-33"
        game_data.device_type = "Handheld"
        game_data.network_provider = "WiFi"
        game_data.connection_type = "WIFI"
        game_data.screen_width = 1080
        game_data.screen_height = 1920
        game_data.dpi = "420"
        game_data.cpu_info = "ARMv8 | 2800 | 8"
        game_data.total_ram = 8192
        game_data.gpu_name = "Adreno 650"
        game_data.gpu_version = "OpenGL ES 3.2"
        game_data.user_id = f"Google|{open_id}"
        game_data.ip_address = "192.168.1.1"
        game_data.language = "en"
        game_data.open_id = open_id
        game_data.access_token = access_token
        game_data.platform_type = platform_type
        game_data.field_99 = str(platform_type)
        game_data.field_100 = str(platform_type)

        serialized_data = game_data.SerializeToString()
        encrypted_data = encrypt_message(serialized_data)
        hex_encrypted_data = binascii.hexlify(encrypted_data).decode('utf-8')

        url = "https://loginbp.ggblueshark.com/MajorLogin"
        headers = {
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 13)",
            "Connection": "Keep-Alive",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/octet-stream",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB53"
        }
        
        edata = bytes.fromhex(hex_encrypted_data)
        response = requests.post(url, data=edata, headers=headers, timeout=10, verify=False)

        if response.status_code == 200:
            try:
                example_msg = output_pb2.Garena_420()
                example_msg.ParseFromString(response.content)
                data_dict = {field.name: getattr(example_msg, field.name)
                             for field in example_msg.DESCRIPTOR.fields
                             if field.name not in ["binary", "binary_data"]}
            except:
                try:
                    data_dict = response.json()
                except:
                    return None

            if data_dict and "token" in data_dict:
                return {"token": data_dict["token"]}
        
        return None

    except Exception:
        return None

# Get Player Name (শুধু নাম)
def get_player_name(target_uid, server_name="IND"):
    try:
        token = get_token()
        if not token:
            return None
        
        server_name = get_server_from_token(token)
        
        # Create protobuf
        message = uid_generator_pb2.uid_generator()
        message.saturn_ = int(target_uid)
        message.garena = 1
        protobuf_data = message.SerializeToString()
        
        encrypted_data = encrypt_message_hex(protobuf_data)
        endpoint = get_base_url(server_name) + "GetPlayerPersonalShow"

        headers = {
            'User-Agent': "Dalvik/2.1.0 (Linux; U; Android 13)",
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Authorization': f"Bearer {token}",
            'Content-Type': "application/x-www-form-urlencoded",
            'X-Unity-Version': "2018.4.11f1",
            'X-GA': "v1 1",
            'ReleaseVersion': "OB53"
        }

        response = requests.post(endpoint, data=bytes.fromhex(encrypted_data), headers=headers, verify=False)
        
        if response.status_code != 200:
            return None

        binary = bytes.fromhex(response.content.hex())
        info = data_pb2.AccountPersonalShowInfo()
        info.ParseFromString(binary)
        
        return info.basic_info.nickname
        
    except Exception as e:
        print(f"Error: {e}")
        return None

# -----------------------------
# 📡 API Endpoint - শুধু এটাই কল করবে ওয়েবসাইট থেকে
# -----------------------------
@app.route('/get_name', methods=['GET'])
def get_name():
    """ওয়েবসাইট থেকে কল করবে: /get_name?uid=123456789"""
    target_uid = request.args.get('uid')
    server = request.args.get('server', 'IND')
    
    if not target_uid:
        return jsonify({"error": "UID required"}), 400
    
    name = get_player_name(target_uid, server)
    
    if name:
        return jsonify({"name": name})
    else:
        return jsonify({"error": "Player not found"}), 404

# Health Check
@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "active", "service": "FreeFire Name API"})

# -----------------------------
# Run Server
# -----------------------------
if __name__ == '__main__':
    print("=" * 50)
    print("🔥 FreeFire Name API Server")
    print("=" * 50)
    print(f"📡 API URL: http://localhost:5000/get_name?uid=UID_HERE")
    print(f"👤 Your UID: {YOUR_UID}")
    print(f"🌐 Server: http://0.0.0.0:5000")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False)