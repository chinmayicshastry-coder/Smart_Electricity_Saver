# Smart Electricity Saver

Starter scaffold based on the architecture in the reference image. The image specifies **Python + Flask** for backend logic, **MySQL** for storage, and **ESP32 + sensors/relay** for IoT hardware. It does not name a frontend framework; this starter uses **server-rendered HTML, CSS, and vanilla JavaScript** through Flask templates to keep the first version lightweight.

## Architecture

- **Frontend:** Flask/Jinja page, dashboard, appliance status, usage summary, and energy-saving suggestions.
- **Backend:** Flask JSON endpoints for dashboard readings and appliance control; consumption and alert logic belongs here.
- **Database:** MySQL tables for appliances and readings (schema in `database/schema.sql`).
- **Hardware:** ESP32 sends measured current/power to the API and can receive appliance-control commands. The firmware is a wiring/API placeholder; configure actual sensor and relay pins for your hardware before use.

## Run locally

1. Install Python 3.10 or newer and MySQL.
2. Create a virtual environment and install dependencies:
   ```sh
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env`, set `SECRET_KEY` and `DATABASE_URL`, and create the database using `database/schema.sql`.
4. Start the app:
   ```sh
   flask --app run.py --debug run
   ```
5. Visit http://127.0.0.1:5000.

The dashboard renders with demo values if no database URL is configured. `POST /api/readings` accepts a device ID, power in watts, and voltage; add an API token and TLS before connecting real hardware.

## API starter

- `GET /api/dashboard` — summary plus latest readings.
- `POST /api/readings` — accept an ESP32 measurement.
- `POST /api/appliances/<id>/toggle` — starter control endpoint (returns a demo response).

Authentication, user accounts, device authorization, alert delivery, calibrated energy/cost calculations, and production deployment are intentionally left for the next implementation step.
