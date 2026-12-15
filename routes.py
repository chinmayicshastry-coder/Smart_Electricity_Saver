from datetime import datetime, time, timedelta, timezone
from types import SimpleNamespace
from flask import Blueprint, current_app, jsonify, render_template, request
from . import db
from .models import Appliance
from sqlalchemy import inspect, text

bp = Blueprint("main", __name__)
IST = timezone(timedelta(hours=5, minutes=30), name="IST")
MAX_READING_GAP = timedelta(minutes=10)


def _utc_naive(value):
    """The database stores UTC timestamps without timezone metadata."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _period_kwh(readings, start, end):
    """Integrate only short, same-source intervals, clipping to the period."""
    totals = {}
    ordered = sorted(readings, key=lambda item: item.measured_at)
    for left, right in zip(ordered, ordered[1:]):
        left_time = _utc_naive(left.measured_at)
        right_time = _utc_naive(right.measured_at)
        elapsed = right_time - left_time
        if elapsed <= timedelta(0) or elapsed > MAX_READING_GAP or left.source != right.source:
            continue
        segment_start = max(left_time, start)
        segment_end = min(right_time, end)
        if segment_end <= segment_start:
            continue
        # Linearly interpolate at a date boundary, then use average power for
        # this short interval: average W × elapsed hours / 1000 = kWh.
        fraction_start = (segment_start - left_time).total_seconds() / elapsed.total_seconds()
        fraction_end = (segment_end - left_time).total_seconds() / elapsed.total_seconds()
        p_start = left.power_w + (right.power_w - left.power_w) * fraction_start
        p_end = left.power_w + (right.power_w - left.power_w) * fraction_end
        hours = (segment_end - segment_start).total_seconds() / 3600
        totals[left.source] = totals.get(left.source, 0.0) + ((p_start + p_end) / 2) * hours / 1000
    return {source: round(value, 3) for source, value in totals.items()}


def _has_source_column():
    return "source" in {column["name"] for column in inspect(db.engine).get_columns("readings")}


def _query_readings(appliance_id, source_column, start=None, end=None, newest_first=False):
    source_select = "source" if source_column else "'UNKNOWN' AS source"
    clauses = ["appliance_id = :appliance_id"]
    params = {"appliance_id": appliance_id}
    if start is not None:
        clauses.append("measured_at >= :start")
        params["start"] = start
    if end is not None:
        clauses.append("measured_at <= :end")
        params["end"] = end
    direction = "DESC" if newest_first else "ASC"
    limit = " LIMIT 1" if newest_first else ""
    statement = text(
        f"SELECT power_w, measured_at, {source_select} FROM readings "
        f"WHERE {' AND '.join(clauses)} ORDER BY measured_at {direction}{limit}"
    )
    return [
        SimpleNamespace(power_w=float(row.power_w), measured_at=row.measured_at,
                        source=row.source or "UNKNOWN")
        for row in db.session.execute(statement, params)
    ]


def _reading_energy(appliances, now_utc, source_column):
    now_ist = now_utc.replace(tzinfo=timezone.utc).astimezone(IST)
    today_start = datetime.combine(now_ist.date(), time.min, tzinfo=IST).astimezone(timezone.utc).replace(tzinfo=None)
    month_start = datetime.combine(now_ist.date().replace(day=1), time.min, tzinfo=IST).astimezone(timezone.utc).replace(tzinfo=None)
    now_utc = _utc_naive(now_utc)
    result = {"today": {}, "month": {}}
    for appliance in appliances:
        rows = _query_readings(appliance.id, source_column,
                               start=month_start - MAX_READING_GAP, end=now_utc)
        for period, start in (("today", today_start), ("month", month_start)):
            breakdown = _period_kwh(rows, start, now_utc)
            for source, value in breakdown.items():
                result[period][source] = result[period].get(source, 0.0) + value
    for period in result:
        result[period] = {source: round(value, 3) for source, value in result[period].items()}
    return result

@bp.get("/")
def dashboard():
    return render_template("dashboard.html")

@bp.get("/api/dashboard")
def dashboard_data():
    appliances = Appliance.query.order_by(Appliance.id).all()
    if not appliances:
        return jsonify({"total_power_w": 0, "today_kwh": 0, "monthly_kwh": 0,
                        "total_kwh": 0, "today_cost_inr": 0, "monthly_cost_inr": 0,
                        "total_cost_inr": 0, "rate_inr_per_kwh": current_app.config["ELECTRICITY_RATE_PER_KWH"],
                        "energy_sources": {"today": {}, "month": {}}, "appliances": []})
    source_column = _has_source_column()
    rows = []
    for appliance in appliances:
        latest_rows = _query_readings(appliance.id, source_column, newest_first=True)
        latest = latest_rows[0] if latest_rows else None
        age_seconds = (datetime.now(timezone.utc).replace(tzinfo=None) - _utc_naive(latest.measured_at)).total_seconds() if latest else None
        reading_is_fresh = age_seconds is not None and 0 <= age_seconds <= MAX_READING_GAP.total_seconds()
        current_power = latest.power_w if latest and appliance.is_on and reading_is_fresh else 0
        rows.append({"id": appliance.id, "name": appliance.name, "is_on": appliance.is_on,
                     "power_w": current_power,
                     "reading_is_fresh": reading_is_fresh,
                     "reading_source": latest.source if latest else None})
    now_utc = datetime.now(timezone.utc)
    energy = _reading_energy(appliances, now_utc, source_column)
    today_kwh = round(sum(energy["today"].values()), 3)
    monthly_kwh = round(sum(energy["month"].values()), 3)
    rate = current_app.config["ELECTRICITY_RATE_PER_KWH"]
    today_cost = round(today_kwh * rate, 2)
    monthly_cost = round(monthly_kwh * rate, 2)
    return jsonify({"total_power_w": round(sum(row["power_w"] for row in rows), 1),
                    "today_kwh": today_kwh, "monthly_kwh": monthly_kwh,
                    "total_kwh": monthly_kwh, "today_cost_inr": today_cost,
                    "monthly_cost_inr": monthly_cost, "total_cost_inr": monthly_cost,
                    "rate_inr_per_kwh": rate, "energy_sources": energy, "appliances": rows})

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
    measured_at = datetime.now(timezone.utc).replace(tzinfo=None)
    if _has_source_column():
        result = db.session.execute(text(
            "INSERT INTO readings (appliance_id, power_w, voltage_v, measured_at, source) "
            "VALUES (:appliance_id, :power_w, :voltage_v, :measured_at, 'ESP32')"
        ), {"appliance_id": appliance_id, "power_w": power_w,
            "voltage_v": voltage_v, "measured_at": measured_at})
    else:
        result = db.session.execute(text(
            "INSERT INTO readings (appliance_id, power_w, voltage_v, measured_at) "
            "VALUES (:appliance_id, :power_w, :voltage_v, :measured_at)"
        ), {"appliance_id": appliance_id, "power_w": power_w,
            "voltage_v": voltage_v, "measured_at": measured_at})
    db.session.commit()
    return jsonify({"status": "stored", "reading_id": result.lastrowid}), 201

@bp.post("/api/appliances/<int:appliance_id>/toggle")
def toggle_appliance(appliance_id):
    appliance = db.session.get(Appliance, appliance_id)
    if appliance is None:
        return jsonify({"error": "Unknown appliance_id"}), 404
    appliance.is_on = not appliance.is_on
    db.session.commit()
    # TODO: publish this desired state to the paired ESP32.
    return jsonify({"id": appliance.id, "is_on": appliance.is_on})
