"""Exercise dashboard energy and toggle APIs using temporary in-memory SQLite."""
import os
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

# Set this before create_app(): Flask-SQLAlchemy builds its engine at init time.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app, db
from app.models import Appliance, Reading


def main():
    app = create_app()
    app.config["TESTING"] = True
    with app.app_context():
        db.create_all()
        appliances = [
            Appliance(name="Air conditioner", device_key="verify-ac", is_on=True),
            Appliance(name="Refrigerator", device_key="verify-fridge", is_on=True),
            Appliance(name="Water heater", device_key="verify-heater", is_on=False),
        ]
        db.session.add_all(appliances)
        db.session.flush()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for appliance, watts in zip(appliances, (1200.0, 150.0, 0.0)):
            # A two-hour gap must not count; the two five-minute intervals do.
            for minutes_ago in (120, 10, 5, 0):
                db.session.add(Reading(
                    appliance_id=appliance.id,
                    power_w=watts,
                    measured_at=now - timedelta(minutes=minutes_ago),
                    source="DEMO",
                ))
        db.session.commit()

        client = app.test_client()
        response = client.get("/api/dashboard")
        assert response.status_code == 200, response.get_data(as_text=True)
        data = response.get_json()
        ist = timezone(timedelta(hours=5, minutes=30))
        local_now = now.replace(tzinfo=timezone.utc).astimezone(ist)
        today_start = datetime.combine(local_now.date(), time.min, tzinfo=ist).astimezone(timezone.utc).replace(tzinfo=None)
        month_start = datetime.combine(local_now.date().replace(day=1), time.min, tzinfo=ist).astimezone(timezone.utc).replace(tzinfo=None)

        def expected_since(period_start):
            seconds = 0.0
            for left, right in ((now - timedelta(minutes=10), now - timedelta(minutes=5)),
                                (now - timedelta(minutes=5), now)):
                seconds += max(0.0, (right - max(left, period_start)).total_seconds())
            return round(1350.0 * seconds / 3600000, 3)

        # 1350 W × 10 minutes / 60 / 1000 = 0.225 kWh, clipped if a
        # test is run just after IST midnight or on the first day of a month.
        expected_today = expected_since(today_start)
        expected_month = expected_since(month_start)
        assert data["today_kwh"] == expected_today, data
        assert data["monthly_kwh"] == expected_month, data
        assert data["today_cost_inr"] == round(expected_today * data["rate_inr_per_kwh"], 2), data
        assert data["monthly_cost_inr"] == round(expected_month * data["rate_inr_per_kwh"], 2), data
        assert data["energy_sources"]["today"].get("DEMO", 0) == expected_today, data

        toggle = client.post(f"/api/appliances/{appliances[0].id}/toggle")
        assert toggle.status_code == 200, toggle.get_data(as_text=True)
        assert toggle.get_json()["is_on"] is False, toggle.get_json()
        after_toggle = client.get("/api/dashboard").get_json()
        ac = next(row for row in after_toggle["appliances"] if row["id"] == appliances[0].id)
        assert ac["is_on"] is False and ac["power_w"] == 0, after_toggle

        print("PASS: /api/dashboard returned the hand-calculated daily and month-to-date kWh.")
        print("PASS: daily and month-to-date estimated costs match the configured tariff.")
        print("PASS: the two-hour reading gap was ignored.")
        print("PASS: DEMO source is returned, and OFF status forces current demand to 0 W.")


if __name__ == "__main__":
    main()
