from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import math
import os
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


@app.route("/api/coverage/cells")
def coverage_cells():
    """
    Return community-reported real cell records from OpenCelliD for a small map area.
    The API key stays on the server. These records are cell estimates, not confirmed
    physical tower sites or a radio-signal coverage guarantee.
    """
    api_key = os.environ.get("OPENCELLID_API_KEY", "").strip()
    if not api_key:
        return jsonify({
            "source": "OpenCelliD",
            "data_type": "real community-reported cell records",
            "error": "OpenCelliD API key is not configured on the server.",
            "setup": "Add OPENCELLID_API_KEY in your hosting provider's environment variables.",
        }), 503

    try:
        lat_min = float(request.args["lat_min"])
        lon_min = float(request.args["lon_min"])
        lat_max = float(request.args["lat_max"])
        lon_max = float(request.args["lon_max"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Provide valid lat_min, lon_min, lat_max and lon_max values."}), 400

    if not (-90 <= lat_min < lat_max <= 90 and -180 <= lon_min < lon_max <= 180):
        return jsonify({"error": "Invalid bounding box coordinates."}), 400

    # OpenCelliD limits area searches to 4 km². Keep a safety margin.
    mid_lat = (lat_min + lat_max) / 2
    height_km = (lat_max - lat_min) * 111.32
    width_km = (lon_max - lon_min) * 111.32 * max(0.01, math.cos(math.radians(mid_lat)))
    if height_km * width_km > 3.8:
        return jsonify({
            "error": "Map area is too large for one OpenCelliD request. Zoom in closer and try again.",
            "max_area_km2": 3.8,
        }), 400

    params = urlencode({
        "key": api_key,
        "BBOX": f"{lat_min},{lon_min},{lat_max},{lon_max}",
        "format": "json",
        "limit": 50,
        "offset": 0,
    })
    url = "https://opencellid.org/cell/getInArea?" + params
    try:
        req = Request(url, headers={"User-Agent": "CyberSentinelNetworkMap/1.0"})
        with urlopen(req, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        return jsonify({"error": f"OpenCelliD returned HTTP {exc.code}. Check the API key and account access."}), 502
    except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        return jsonify({"error": "Could not retrieve valid data from OpenCelliD. Try again later."}), 502

    # Some API errors are returned in a JSON body despite an HTTP 200 response.
    if not isinstance(payload, dict) or payload.get("stat") == "fail" or payload.get("error"):
        return jsonify({"error": "OpenCelliD did not return cell data for this request."}), 502

    cells = payload.get("cells", [])
    if not isinstance(cells, list):
        cells = []

    clean_cells = []
    for cell in cells:
        try:
            lat = float(cell["lat"])
            lon = float(cell["lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            clean_cells.append({
                "lat": lat,
                "lon": lon,
                "mcc": cell.get("mcc"),
                "mnc": cell.get("mnc"),
                "radio": cell.get("radio", "Unknown"),
                "range": cell.get("range"),
                "samples": cell.get("samples"),
                "averageSignalStrength": cell.get("averageSignalStrength"),
                "cellid": cell.get("cellid"),
            })
        except (KeyError, TypeError, ValueError):
            continue

    return jsonify({
        "source": "OpenCelliD",
        "license": "CC BY-SA 4.0",
        "data_type": "real community-reported cell records; not guaranteed physical tower locations",
        "count": len(clean_cells),
        "cells": clean_cells,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "telecom-network-intelligence"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
