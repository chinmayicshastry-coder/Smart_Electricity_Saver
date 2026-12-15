from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector

app = Flask(_name_)
CORS(app)

# Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="chinnu1234",
    database="smart_electricity_saver"
)

print("MySQL connected successfully!")


# API to get appliance readings
@app.route("/api/readings", methods=["GET"])
def get_readings():

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT
            appliances.name,
            appliances.is_on,
            readings.power_w,
            readings.voltage_v,
            readings.measured_at
        FROM appliances
        JOIN readings
        ON appliances.id = readings.appliance_id
        ORDER BY readings.measured_at DESC
    """

    cursor.execute(query)
    data = cursor.fetchall()
    cursor.close()

    # Convert database values into JSON-friendly values
    for row in data:
        row["power_w"] = float(row["power_w"])
        row["voltage_v"] = (
            float(row["voltage_v"])
            if row["voltage_v"] is not None else None
        )
        row["measured_at"] = row["measured_at"].isoformat()

    return jsonify(data)


@app.route("/")
def home():
    return "Smart Electricity Saver Backend Running!"


if _name_ == "_main_":
    app.run(debug=True)