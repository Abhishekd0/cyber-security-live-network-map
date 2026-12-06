from datetime import datetime, timezone
from flask import Flask, jsonify, render_template
import random

app = Flask(__name__)


def build_demo_status():
    """Return clearly labelled demo metrics; no real network scanning occurs."""
    return {
        "status": "Online",
        "network": "Connected",
        "security": "Demo monitoring",
        "devices": random.randint(10, 50),
        "threats": random.randint(0, 5),
        "timestamp": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/network-map")
def network_map():
    return render_template("network_map.html")


@app.route("/api/status")
def api_status():
    return jsonify(build_demo_status())


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "cyber-network-dashboard"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
