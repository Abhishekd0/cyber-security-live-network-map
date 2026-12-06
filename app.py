from datetime import datetime, timezone
from flask import Flask, jsonify, render_template
import random
import time

try:
    import psutil
except ImportError:
    psutil = None

app = Flask(__name__)
_started = time.time()
_previous_io = psutil.net_io_counters() if psutil else None
_previous_time = time.time()


def local_host_telemetry():
    """Real byte counters from this computer; not telecom-operator telemetry."""
    global _previous_io, _previous_time
    if not psutil:
        return {"available": False, "note": "Install requirements to enable local interface counters."}
    current = psutil.net_io_counters()
    now = time.time()
    elapsed = max(now - _previous_time, 0.001)
    rx = max(current.bytes_recv - (_previous_io.bytes_recv if _previous_io else current.bytes_recv), 0)
    tx = max(current.bytes_sent - (_previous_io.bytes_sent if _previous_io else current.bytes_sent), 0)
    _previous_io, _previous_time = current, now
    return {
        "available": True,
        "interface_count": len(psutil.net_if_stats()),
        "rx_mbps": round((rx * 8 / elapsed) / 1_000_000, 3),
        "tx_mbps": round((tx * 8 / elapsed) / 1_000_000, 3),
        "bytes_received": current.bytes_recv,
        "bytes_sent": current.bytes_sent,
    }


def telecom_demo_data():
    """Synthetic telecom site/KPI data for safe development and demonstrations."""
    providers = ["Airtel", "Jio", "Vi", "BSNL"]
    technologies = ["2G", "3G", "4G", "5G", "6G (research)"]
    sites = []
    locations = [
        ("Bengaluru", 12.9716, 77.5946), ("Mumbai", 19.0760, 72.8777),
        ("Delhi", 28.6139, 77.2090), ("Chennai", 13.0827, 80.2707),
        ("Hyderabad", 17.3850, 78.4867), ("Kolkata", 22.5726, 88.3639),
        ("Pune", 18.5204, 73.8567), ("Jaipur", 26.9124, 75.7873),
        ("Kochi", 9.9312, 76.2673), ("Lucknow", 26.8467, 80.9462),
    ]
    for i, (city, lat, lon) in enumerate(locations):
        sites.append({
            "id": f"TNI-{1001+i}", "city": city,
            "operator": providers[i % len(providers)],
            "technology": technologies[(i + 1) % len(technologies)],
            "lat": lat, "lon": lon,
            "availability": round(random.uniform(97.8, 99.99), 2),
            "rsrp_dbm": random.randint(-112, -75),
            "sinr_db": random.randint(3, 28),
            "traffic_gbps": round(random.uniform(0.2, 8.5), 2),
            "status": random.choices(["Healthy", "Degraded", "Critical"], [0.78, 0.17, 0.05])[0],
        })
    return sites


@app.route("/")
def home():
    return render_template("telecom_intelligence.html")


@app.route("/network-map")
def network_map():
    return render_template("network_map.html")


@app.route("/api/status")
def api_status():
    return jsonify({
        "status": "Online", "network": "Connected",
        "security": "Hybrid demo + local host telemetry",
        "devices": 10, "threats": 2,
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(),
    })


@app.route("/api/telecom/overview")
def telecom_overview():
    sites = telecom_demo_data()
    return jsonify({
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(),
        "data_mode": "HYBRID: simulated telecom KPIs + real local computer interface counters",
        "sites": len(sites),
        "healthy": sum(s["status"] == "Healthy" for s in sites),
        "degraded": sum(s["status"] == "Degraded" for s in sites),
        "critical": sum(s["status"] == "Critical" for s in sites),
        "availability": round(sum(s["availability"] for s in sites) / len(sites), 2),
        "avg_sinr": round(sum(s["sinr_db"] for s in sites) / len(sites), 1),
        "traffic_gbps": round(sum(s["traffic_gbps"] for s in sites), 2),
        "local_host": local_host_telemetry(),
        "uptime_seconds": int(time.time() - _started),
    })


@app.route("/api/telecom/sites")
def telecom_sites():
    return jsonify({"source": "SIMULATED_DEMO_DATA", "sites": telecom_demo_data()})


@app.route("/api/telecom/alerts")
def telecom_alerts():
    now = datetime.now(timezone.utc).astimezone().isoformat()
    return jsonify({
        "source": "SIMULATED_DEMO_DATA",
        "alerts": [
            {"severity": "WARNING", "site": "TNI-1002", "city": "Mumbai", "message": "SINR below preferred threshold", "time": now},
            {"severity": "INFO", "site": "TNI-1005", "city": "Hyderabad", "message": "Traffic load elevated", "time": now},
            {"severity": "CRITICAL", "site": "TNI-1008", "city": "Jaipur", "message": "Demo cell availability degradation", "time": now},
        ],
    })


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "telecom-network-intelligence"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
