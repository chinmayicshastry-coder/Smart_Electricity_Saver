from datetime import datetime, timezone
from . import db

class Appliance(db.Model):
    __tablename__ = "appliances"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    device_key = db.Column(db.String(100), unique=True, nullable=False)
    is_on = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

class Reading(db.Model):
    __tablename__ = "readings"
    id = db.Column(db.Integer, primary_key=True)
    appliance_id = db.Column(db.Integer, db.ForeignKey("appliances.id"), nullable=False)
    power_w = db.Column(db.Float, nullable=False)
    voltage_v = db.Column(db.Float)
    measured_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), index=True)
    source = db.Column(db.String(20), nullable=False, default="UNKNOWN")
    appliance = db.relationship("Appliance", backref=db.backref("readings", lazy=True))
