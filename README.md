# Cyber Security Live Network Map

A Flask-based cybersecurity and telecom network-map prototype.

## Features
- Cybersecurity dashboard with clearly labelled sample metrics
- Interactive OpenStreetMap with current-location marker
- Separate 3D tower illustration
- Jio, Airtel, Vi and BSNL illustrative demo tower markers
- Toggleable illustrative demo coverage circles
- Real community-reported cell records from OpenCelliD in a small map area
- 2D map filters and distance to the nearest visible demo marker

## Real data setup

The real cell-record layer uses the OpenCelliD `/cell/getInArea` API. The API key is read only by Flask from the server environment; it is never sent to browser JavaScript.

Set this environment variable in your hosting provider (for example, Render → your Web Service → Environment):

```text
OPENCELLID_API_KEY=your_private_opencellid_api_key
```

Do not commit the API key to GitHub. Restart/redeploy the service after adding the variable.

On the Network Map page:
1. Allow browser location permission or search for a location.
2. Zoom in to level 15 or closer.
3. Keep “Show REAL OpenCelliD cell records” enabled, then use “Load real data”.
4. Use the separate checkbox to show or hide illustrative demo coverage circles.

OpenCelliD area searches are limited to small geographic areas and up to 50 records per request. The application limits each request to approximately 3.8 km² and asks for data only after zooming in. Its free daily request allowance and account access rules apply.

## Data accuracy and attribution

- **REAL OpenCelliD layer:** community-reported cell records with estimated coordinates and radio/MCC/MNC metadata. A cell record is not necessarily a distinct physical tower. Missing records do not mean there is no service.
- **DEMO coverage layer:** illustrative circles around sample locations. They are not measured RF footprints and must not be interpreted as actual Jio, Airtel, Vi or BSNL coverage.
- Operator names are not inferred from MNC values. The real layer displays MCC/MNC as supplied until a verified operator-code mapping is configured.
- The project does not measure your handset's live cellular signal strength. Browser geolocation gives device position only.

OpenCelliD data attribution: [OpenCelliD Project](https://opencellid.org/), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Run locally

```bash
python -m venv venv
# Windows PowerShell
.\\venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

Without `OPENCELLID_API_KEY`, the dashboard and demo layer still work; the real-data endpoint returns a setup message.
