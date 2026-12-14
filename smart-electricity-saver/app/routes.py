from datetime import datetime, timezone
from flask import Blueprint, jsonify, render_template, request
from . import db
from .models import Appliance, Reading

bp = Blueprint("main", __name__)

@bp.get("/")
def dashboard():
    return render_template("dashboard.html")

@bp.get("/api/dashboard")
def dashboard_data():
    appliances = Appliance.query.order_by(Appliance.id).all()
    if not appliances:
        return jsonify({"total_power_w": 860, "today_kwh": 4.2, "monthly_kwh": 126.5, "appliances": [
            {"id": 1, "name": "Air conditioner", "is_on": True, "power_w": 720},
            {"id": 2, "name": "Refrigerator", "is_on": True, "power_w": 140},
            {"id": 3, "name": "Water heater", "is_on": False, "power_w": 0},
        ]})
    rows = []
    for appliance in appliances:
        latest = Reading.query.filter_by(appliance_id=appliance.id).order_by(Reading.measured_at.desc()).first()
        rows.append({"id": appliance.id, "name": appliance.name, "is_on": appliance.is_on, "power_w": latest.power_w if latest else 0})
    return jsonify({"total_power_w": round(sum(row["power_w"] for row in rows), 1), "today_kwh": 0, "monthly_kwh": 0, "appliances": rows})

@bp.post("/api/readings")
def create_reading():
    data = request.get_json(silent=True) or {}
    try:
        appliance_id = int(data["appliance_id"])
        power_w = float(data["power_w"])
        voltage_v = float(data["voltage_v"]) if data.get("voltage_v") is not None else None
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "appliance_id and numeric power_w are required"}), 400
    if power_w < 0 or (voltage_v is not None and voltage_v < 0):
        return jsonify({"error": "Measurements must be non-negative"}), 400
    appliance = db.session.get(Appliance, appliance_id)
    if appliance is None:
        return jsonify({"error": "Unknown appliance_id"}), 404
    reading = Reading(appliance_id=appliance_id, power_w=power_w, voltage_v=voltage_v, measured_at=datetime.now(timezone.utc))
    db.session.add(reading)
    db.session.commit()
    return jsonify({"status": "stored", "reading_id": reading.id}), 201

@bp.post("/api/appliances/<int:appliance_id>/toggle")
def toggle_appliance(appliance_id):
    appliance = db.session.get(Appliance, appliance_id)
    if appliance is None:
        return jsonify({"error": "Unknown appliance_id"}), 404
    appliance.is_on = not appliance.is_on
    db.session.commit()
    # TODO: publish this desired state to the paired ESP32.
    return jsonify({"id": appliance.id, "is_on": appliance.is_on})
