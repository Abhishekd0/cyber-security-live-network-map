from datetime import datetime, timezone
from ipaddress import ip_address
from flask import Flask, jsonify, render_template
import psutil

app = Flask(__name__)


def _local_addresses():
    addresses = []
    for interface, entries in psutil.net_if_addrs().items():
        for entry in entries:
            if entry.family.name == "AF_INET":
                addresses.append({
                    "interface": interface,
                    "address": entry.address,
                    "netmask": entry.netmask,
                })
    return addresses


def _connection_snapshot(limit=100):
    """Read socket metadata from this host only; never scan other machines."""
    rows = []
    try:
        connections = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError):
        return [], "Permission limited: run with appropriate OS permissions to see all processes."

    for conn in connections:
        if not conn.raddr:
            continue
        remote_ip = conn.raddr.ip
        try:
            parsed = ip_address(remote_ip)
            scope = "private" if parsed.is_private else "public"
        except ValueError:
            scope = "unknown"
        rows.append({
            "protocol": "TCP" if conn.type == 1 else "UDP",
            "local_address": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "",
            "remote_address": f"{remote_ip}:{conn.raddr.port}",
            "remote_ip": remote_ip,
            "scope": scope,
            "state": conn.status or "N/A",
            "pid": conn.pid,
        })
    rows.sort(key=lambda item: (item["state"] != "ESTABLISHED", item["remote_ip"]))
    return rows[:limit], None


def live_snapshot():
    connections, warning = _connection_snapshot()
    established = sum(row["state"] == "ESTABLISHED" for row in connections)
    public = sum(row["scope"] == "public" for row in connections)
    private = sum(row["scope"] == "private" for row in connections)
    return {
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "hostname": psutil.users()[0].name if psutil.users() else "Local host",
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "memory_percent": psutil.virtual_memory().percent,
        "network_io": psutil.net_io_counters()._asdict(),
        "interfaces": _local_addresses(),
        "connections": connections,
        "connection_count": len(connections),
        "established_count": established,
        "public_connection_count": public,
        "private_connection_count": private,
        "warning": warning,
        "data_scope": "This computer only. Socket metadata only; no packet payload capture or remote network scanning.",
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/network-map")
def network_map():
    return render_template("network_map.html")


@app.route("/live-monitor")
def live_monitor():
    return render_template("monitoring.html")


@app.route("/api/status")
def api_status():
    snapshot = live_snapshot()
    return jsonify({
        "status": "Online",
        "network": "Local host monitored",
        "security": "Live local telemetry",
        "devices": len(snapshot["interfaces"]),
        "threats": 0,
        "timestamp": snapshot["timestamp"],
        "monitoring": "local",
    })


@app.route("/api/monitoring")
def api_monitoring():
    return jsonify(live_snapshot())


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "cyber-network-dashboard"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
