from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import math
import os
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
    return jsonify({"ok": True, "service": "cyber-network-dashboard"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
