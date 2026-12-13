import csv, os
import pymysql
from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_PATH = os.environ.get("PROPERTY_DATA_PATH", "rets_property_sample.csv")


def get_connection():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ.get("DB_NAME", "training_data"),
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )


def load_properties():
    # Production: read from RDS. DB_HOST is set by the ECS task definition.
    if os.environ.get("DB_HOST"):
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT L_ListingID, L_City, L_Keyword2, LM_Dec_3, "
                    "LM_Int2_3, L_SystemPrice, L_Status FROM rets_property"
                )
                return cur.fetchall()
        finally:
            conn.close()
    # Local development only: fall back to the CSV
    with open(DATA_PATH, newline="") as f:
        return list(csv.DictReader(f))


@app.route("/health")
def health():
    return jsonify(status="ok", version="1.1")


@app.route("/properties")
def list_properties():
    city = request.args.get("city")
    rows = load_properties()
    if city:
        rows = [r for r in rows if r.get("L_City", "").lower() == city.lower()]
    return jsonify(rows[:50])


@app.route("/properties/<listing_id>")
def get_property(listing_id):
    rows = load_properties()
    match = next((r for r in rows if r.get("L_ListingID") == listing_id), None)
    if not match:
        return jsonify(error="not found"), 404
    return jsonify(match)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
