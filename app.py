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

# Admin: Nayi unique keys generate karne ke liye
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
        keys[k] = {"used": False, "used_by": None, "balance": 0, "withdrawals": [], "big_payments": []}
        new_keys.append(k)
    save_json(KEYS_FILE, keys)
    return jsonify({"success": True, "keys": new_keys})

# Admin: Saari keys dekhne ke liye
@app.route("/admin/keys", methods=["GET"])
def list_keys():
    if request.args.get("admin_secret") != ADMIN_SECRET:
        return jsonify({"success": False, "message": "Wrong admin secret"}), 403
    return jsonify({"success": True, "keys": load_json(KEYS_FILE)})

# App route 1: /verify (Key verify & login)
@app.route("/verify", methods=["POST"])
def verify():
    data = request.get_json() or {}
    key = str(data.get("key") or data.get("license_key") or "").strip().upper()
    device_id = str(data.get("device_id") or data.get("phone") or "default").strip()

    if not key:
        return jsonify({"success": False, "ok": False, "message": "Key daalo"}), 400

    keys = load_json(KEYS_FILE)
    if key not in keys:
        return jsonify({"success": False, "ok": False, "message": "Invalid key"}), 400

    info = keys[key]
    if info.get("used") and info.get("used_by") not in (None, device_id):
        return jsonify({"success": False, "ok": False, "message": "Ye key kisi aur device par use ho chuki hai"}), 403

    info["used"] = True
    info["used_by"] = device_id
    save_json(KEYS_FILE, keys)
    return jsonify({
        "success": True,
        "ok": True,
        "message": "Key verified!",
        "key": key,
        "balance": info.get("balance", 0),
        "withdrawals": info.get("withdrawals", [])
    })

# App route 2: /status (User balance & history check)
@app.route("/status", methods=["POST", "GET"])
def status():
    data = request.get_json(silent=True) or {}
    key = str(data.get("key") or request.args.get("key") or "").strip().upper()
    keys = load_json(KEYS_FILE)
    if key and key in keys:
        info = keys[key]
        return jsonify({
            "success": True,
            "ok": True,
            "balance": info.get("balance", 0),
            "withdrawals": info.get("withdrawals", []),
            "big_payments": info.get("big_payments", [])
        })
    return jsonify({"success": True, "ok": True, "balance": 0, "withdrawals": []})

# App route 3: /withdraw
@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.get_json() or {}
    key = str(data.get("key") or data.get("license_key") or "").strip().upper()
    upi = str(data.get("upi") or "").strip()
    amount = float(data.get("amount") or 0)

    keys = load_json(KEYS_FILE)
    if key not in keys:
        return jsonify({"success": False, "ok": False, "message": "Invalid key"}), 404
    if amount <= 0 or amount > keys[key].get("balance", 0):
        return jsonify({"success": False, "ok": False, "message": "Balance kam hai"}), 400

    keys[key]["balance"] -= amount
    keys[key].setdefault("withdrawals", []).append({"upi": upi, "amount": amount, "status": "pending"})
    save_json(KEYS_FILE, keys)
    return jsonify({"success": True, "ok": True, "message": "Withdrawal request bhej di gayi", "balance": keys[key]["balance"]})

# App route 4: /submit-big-payment
@app.route("/submit-big-payment", methods=["POST"])
def submit_big_payment():
    data = request.get_json() or {}
    key = str(data.get("key") or data.get("license_key") or "").strip().upper()
    utr = str(data.get("utr") or data.get("txn_id") or "").strip()
    amount = float(data.get("amount") or 0)

    keys = load_json(KEYS_FILE)
    if key and key in keys:
        keys[key].setdefault("big_payments", []).append({"utr": utr, "amount": amount, "status": "pending"})
        save_json(KEYS_FILE, keys)
    return jsonify({"success": True, "ok": True, "message": "Payment details submit ho gayi, verify hone par balance update hoga."})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
