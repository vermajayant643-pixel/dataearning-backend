import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_FILE = "users.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "message": "DataEarning Backend is running!"})

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", "")).strip()
    if not phone or not password:
        return jsonify({"success": False, "message": "Phone aur password zaroori hai"}), 400

    db = load_db()
    if phone not in db:
        db[phone] = {"password": password, "balance": 0, "withdrawals": []}
        save_db(db)
        return jsonify({"success": True, "message": "Account ban gaya", "balance": 0})

    if db[phone]["password"] != password:
        return jsonify({"success": False, "message": "Galat password"}), 401

    return jsonify({"success": True, "message": "Login successful", "balance": db[phone]["balance"]})

@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()
    upi = str(data.get("upi", "")).strip()
    amount = float(data.get("amount", 0))

    db = load_db()
    if phone not in db:
        return jsonify({"success": False, "message": "User nahi mila"}), 404
    if amount <= 0 or amount > db[phone]["balance"]:
        return jsonify({"success": False, "message": "Balance kam hai"}), 400

    db[phone]["balance"] -= amount
    db[phone]["withdrawals"].append({"upi": upi, "amount": amount, "status": "pending"})
    save_db(db)
    return jsonify({"success": True, "message": "Withdrawal request bhej di gayi", "balance": db[phone]["balance"]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
