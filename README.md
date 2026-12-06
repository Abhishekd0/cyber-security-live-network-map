# Cyber Security Live Network Map

A Flask-based cybersecurity network monitoring dashboard prototype.

## Features
- Dark cybersecurity dashboard
- Network status and device summary
- Threat-event feed (sample/demo events)
- JSON status endpoint
- Auto-refreshing dashboard

> This starter project uses simulated monitoring data. It does not scan networks, detect real attacks, or collect device traffic.

## Run locally

```bash
python -m venv venv
# Windows PowerShell
.\\venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000
