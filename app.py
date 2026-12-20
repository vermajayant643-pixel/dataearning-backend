import os
import json
import secrets
import string
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_FILE = "users.json"
KEYS_FILE = "keys.json"
ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "jayant123")

def load_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def make_unique_key():
    chars = string.ascii_uppercase + string.digits
    p1 = "".join(secrets.choice(chars) for _ in range(4))
    p2 = "".join(secrets.choice(chars) for _ in range(4))
    return f"DE-{p1}-{p2}"

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "message": "DataEarning Backend is running!"})

@app.route("/admin/generate-key", methods=["POST"])
def generate_key():
    data = request.get_json() or {}
    if data.get("admin_secret") != ADMIN_SECRET:
        return jsonify({"success": False, "message": "Wrong admin secret"}), 403

    count = min(int(data.get("count", 1)), 50)
    keys = load_json(KEYS_FILE)
    new_keys = []
    for _ in range(count):
        k = make_unique_key()
        while k in keys:
            k = make_unique_key()
        keys[k] = {"used": False, "used_by": None}
        new_keys.append(k)

    save_json(KEYS_FILE, keys)
    return jsonify({"success": True, "keys": new_keys})

@app.route("/admin/keys", methods=["GET"])
def list_keys():
    if request.args.get("admin_secret") != ADMIN_SECRET:
        return jsonify({"success": False, "message": "Wrong admin secret"}), 403
    return jsonify({"success": True, "keys": load_json(KEYS_FILE)})

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", "")).strip()
    key = str(data.get("key", "")).strip().upper()

    if not phone or not password:
        return jsonify({"success": False, "message": "Phone aur password zaroori hai"}), 400

    db = load_json(DB_FILE)
    if phone in db:
        if db[phone]["password"] != password:
            return jsonify({"success": False, "message": "Galat password"}), 401
        return jsonify({
            "success": True,
            "message": "Login successful",
            "balance": db[phone]["balance"],
            "key": db[phone].get("key")
        })

    if not key:
        return jsonify({"success": False, "message": "Naye account ke liye unique key zaroori hai"}), 400

    keys = load_json(KEYS_FILE)
    if key not in keys:
        return jsonify({"success": False, "message": "Invalid key"}), 400
    if keys[key]["used"]:
        return jsonify({"success": False, "message": "Ye key pehle hi use ho chuki hai"}), 400

    keys[key]["used"] = True
    keys[key]["used_by"] = phone
    save_json(KEYS_FILE, keys)

    db[phone] = {"password": password, "balance": 0, "key": key, "withdrawals": []}
    save_json(DB_FILE, db)
    return jsonify({"success": True, "message": "Account ban gaya", "balance": 0, "key": key})

@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()
    upi = str(data.get("upi", "")).strip()
    amount = float(data.get("amount", 0))

    db = load_json(DB_FILE)
    if phone not in db:
        return jsonify({"success": False, "message": "User nahi mila"}), 404
    if amount <= 0 or amount > db[phone]["balance"]:
        return jsonify({"success": False, "message": "Balance kam hai"}), 400

    db[phone]["balance"] -= amount
    db[phone]["withdrawals"].append({"upi": upi, "amount": amount, "status": "pending"})
    save_json(DB_FILE, db)
    return jsonify({"success": True, "message": "Withdrawal request bhej di gayi", "balance": db[phone]["balance"]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
