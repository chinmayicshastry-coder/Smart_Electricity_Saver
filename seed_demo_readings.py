"""Add labelled five-minute DEMO readings for the current IST month."""
from datetime import datetime, time, timedelta, timezone

from app import create_app, db
from app.models import Appliance, Reading

IST = timezone(timedelta(hours=5, minutes=30), name="IST")
DEMO_POWER_W = {
    "Air conditioner": 1200.0,
    "Refrigerator": 150.0,
    "Water heater": 0.0,
}
INTERVAL = timedelta(minutes=5)


def main():
    app = create_app()
    with app.app_context():
        appliances = {item.name: item for item in Appliance.query.all()}
        missing = set(DEMO_POWER_W) - set(appliances)
        if missing:
            raise SystemExit("Missing appliance rows: " + ", ".join(sorted(missing)))

        now_ist = datetime.now(timezone.utc).astimezone(IST)
        month_start = datetime.combine(now_ist.date().replace(day=1), time.min, tzinfo=IST)
        first_sample = month_start.astimezone(timezone.utc).replace(tzinfo=None)
        end_utc = now_ist.astimezone(timezone.utc).replace(tzinfo=None)

        existing = {
            (row.appliance_id, row.measured_at)
            for row in Reading.query.filter_by(source="DEMO").all()
        }
        added = 0
        sample_time = first_sample
        while sample_time <= end_utc:
            for name, power_w in DEMO_POWER_W.items():
                appliance = appliances[name]
                key = (appliance.id, sample_time)
                if key not in existing:
                    db.session.add(Reading(
                        appliance_id=appliance.id,
                        power_w=power_w,
                        measured_at=sample_time,
                        source="DEMO",
                    ))
                    existing.add(key)
                    added += 1
            sample_time += INTERVAL
        db.session.commit()
        print(f"Added {added} DEMO readings. Existing DEMO readings were kept.")
        print("Each appliance has a sample every five minutes from the start of this IST month.")


if __name__ == "__main__":
    main()
