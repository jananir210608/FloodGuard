
import os
import secrets
import hmac
import logging

from flask import (
    Flask,
    render_template,
    jsonify,
    request,
    send_from_directory,
    session,
    redirect,
    url_for,
    flash
)

import requests
import pandas as pd

from pathlib import Path
from datetime import datetime

from database.db import get_connection
from agents.orchestrator import AIOrchestrator


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing.")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "true").lower() == "true"
)

logging.basicConfig(level=logging.INFO)

ai_orchestrator = AIOrchestrator()


LOCATIONS = {
    "Chennai": {
        "latitude": 13.0827,
        "longitude": 80.2707
    },
    "Tambaram": {
        "latitude": 12.9249,
        "longitude": 80.1000
    },
    "Avadi": {
        "latitude": 13.1147,
        "longitude": 80.1098
    },
    "Velachery": {
        "latitude": 12.9750,
        "longitude": 80.2210
    }
}


# ==========================================
# GENERAL PAGES
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/service-worker.js")
def service_worker():
    return send_from_directory(
        app.root_path,
        "service-worker.js",
        mimetype="application/javascript"
    )


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

@app.route("/api/health/database")
def database_health():

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            app.logger.error(
                "Database health check: connection failed."
            )

            return jsonify({
                "status": "failed",
                "message": "Database connection failed."
            }), 503

        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()

        return jsonify({
            "status": "connected",
            "message": "Database connection successful."
        })

    except Exception:
        app.logger.exception("Database health check error.")

        return jsonify({
            "status": "failed",
            "message": "Database health check failed."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# WEATHER DATABASE STORAGE
# ==========================================

def save_weather(location, weather):

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            app.logger.error(
                "Database connection failed while saving weather."
            )
            return False

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT location_id
            FROM locations
            WHERE location_name = %s
            """,
            (location,)
        )

        result = cursor.fetchone()

        if result:
            location_id = result[0]

        else:
            coordinates = LOCATIONS[location]

            cursor.execute(
                """
                INSERT INTO locations
                (location_name, latitude, longitude)
                VALUES (%s, %s, %s)
                """,
                (
                    location,
                    coordinates["latitude"],
                    coordinates["longitude"]
                )
            )

            location_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO weather_records
            (
                location_id,
                temperature,
                humidity,
                rainfall,
                wind_speed,
                recorded_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                location_id,
                weather["temperature"],
                weather["humidity"],
                weather["rainfall"],
                weather["wind_speed"],
                datetime.fromisoformat(weather["time"])
            )
        )

        connection.commit()

        return True

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Weather database storage error.")

        return False

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# WEATHER API
# ==========================================

@app.route("/api/weather/<location>")
def get_weather(location):

    if location not in LOCATIONS:
        return jsonify({
            "error": "Location not found."
        }), 404

    coordinates = LOCATIONS[location]

    # Correct Open-Meteo API URL
    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation,"
            "wind_speed_10m,"
            "weather_code"
        ),
        "hourly": "precipitation",
        "forecast_days": 2,
        "timezone": "Asia/Kolkata"
    }

    try:
        app.logger.info(
            "Requesting weather information for %s", location
        )

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        current = data["current"]
        hourly = data["hourly"]

        upcoming = [
            {
                "time": time,
                "rainfall": rainfall
            }
            for time, rainfall in zip(
                hourly["time"],
                hourly["precipitation"]
            )
            if time >= current["time"]
        ][:24]

        result = {
            "location": location,
            "time": current["time"],
            "temperature": current["temperature_2m"],
            "humidity": current["relative_humidity_2m"],
            "rainfall": current["precipitation"],
            "wind_speed": current["wind_speed_10m"],
            "weather_code": current["weather_code"],
            "forecast": upcoming
        }

        result["database_saved"] = save_weather(
            location,
            result
        )

        app.logger.info(
            "Weather information retrieved successfully for %s",
            location
        )

        return jsonify(result)

    except requests.RequestException:
        app.logger.exception(
            "Weather API request failed for %s", location
        )

        return jsonify({
            "error": "Weather service is temporarily unavailable."
        }), 502

    except (KeyError, TypeError, ValueError):
        app.logger.exception(
            "Weather response processing failed for %s", location
        )

        return jsonify({
            "error": "Unable to process weather information."
        }), 502


# ==========================================
# AI AGENT APIs
# ==========================================

@app.route("/api/agent/weather")
def agent_weather():

    location = request.args.get("location", "Chennai")

    if location not in LOCATIONS:
        return jsonify({
            "success": False,
            "message": "Location not found."
        }), 404

    coordinates = LOCATIONS[location]

    try:
        result = ai_orchestrator.run_weather_agent(
            coordinates["latitude"],
            coordinates["longitude"]
        )

        return jsonify(result)

    except Exception:
        app.logger.exception("Weather Agent failed.")

        return jsonify({
            "success": False,
            "message": "Weather Agent could not retrieve observations."
        }), 500


@app.route("/api/agent/rainfall")
def agent_rainfall():

    try:
        result = ai_orchestrator.run_rainfall_agent()

        return jsonify(result)

    except Exception:
        app.logger.exception("Rainfall Agent failed.")

        return jsonify({
            "success": False,
            "message": "Rainfall Agent failed."
        }), 500


@app.route("/api/agent/analyze")
def analyze_all_agents():

    location = request.args.get("location", "Chennai")

    if location not in LOCATIONS:
        return jsonify({
            "success": False,
            "message": "Location not found."
        }), 404

    coordinates = LOCATIONS[location]

    try:
        result = ai_orchestrator.run_all_agents(
            coordinates["latitude"],
            coordinates["longitude"]
        )

        return jsonify(result)

    except Exception:
        app.logger.exception("AI Agent orchestration failed.")

        return jsonify({
            "success": False,
            "message": "Unable to complete agent analysis."
        }), 500


# ==========================================
# RAINFALL ANALYSIS API
# ==========================================

@app.route("/api/rainfall-analysis")
def rainfall_analysis():

    file_path = (
        Path(__file__).parent
        / "dataset"
        / "rainfall_summary.csv"
    )

    if not file_path.exists():
        return jsonify({
            "success": False,
            "message": "Rainfall summary file not found."
        }), 404

    try:
        df = pd.read_csv(file_path)

        df = df.astype(object).where(
            pd.notna(df),
            None
        )

        records = df.to_dict(orient="records")

        return jsonify({
            "success": True,
            "total_zones": len(records),
            "rainfall_analysis": records
        })

    except Exception:
        app.logger.exception("Rainfall analysis error.")

        return jsonify({
            "success": False,
            "message": "Unable to load rainfall analysis."
        }), 500


# ==========================================
# CITIZEN FLOOD REPORT SUBMISSION
# ==========================================

@app.route("/api/flood-report", methods=["POST"])
def submit_flood_report():

    data = request.get_json(silent=True) or {}

    location = data.get("location")
    description = data.get("description", "")

    if not isinstance(description, str):
        return jsonify({
            "success": False,
            "message": "Invalid report description."
        }), 400

    description = description.strip()

    if location not in LOCATIONS:
        return jsonify({
            "success": False,
            "message": "Please select a valid location."
        }), 400

    if not description:
        return jsonify({
            "success": False,
            "message": "Please enter a report description."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            return jsonify({
                "success": False,
                "message": "Database connection failed."
            }), 503

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT location_id
            FROM locations
            WHERE location_name = %s
            """,
            (location,)
        )

        result = cursor.fetchone()

        if result:
            location_id = result[0]

        else:
            coordinates = LOCATIONS[location]

            cursor.execute(
                """
                INSERT INTO locations
                (location_name, latitude, longitude)
                VALUES (%s, %s, %s)
                """,
                (
                    location,
                    coordinates["latitude"],
                    coordinates["longitude"]
                )
            )

            location_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO flood_reports
            (location_id, report_description, report_status)
            VALUES (%s, %s, %s)
            """,
            (
                location_id,
                description,
                "Pending"
            )
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Flood report submitted successfully!"
        })

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Flood report submission failed.")

        return jsonify({
            "success": False,
            "message": "Unable to save flood report."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# ADMIN SECURITY HELPERS
# ==========================================

def admin_logged_in():
    return session.get("admin_logged_in") is True


def create_csrf_token():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    return session["csrf_token"]


def valid_csrf_token():

    submitted_token = request.form.get("csrf_token", "")
    stored_token = session.get("csrf_token", "")

    return (
        bool(submitted_token)
        and bool(stored_token)
        and hmac.compare_digest(
            submitted_token,
            stored_token
        )
    )


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if admin_logged_in():
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        password = request.form.get("password", "")
        admin_password = os.getenv("ADMIN_PASSWORD")

        if not admin_password:
            flash("Admin password is not configured.")
            return render_template("admin_login.html")

        if hmac.compare_digest(password, admin_password):

            session.clear()

            session["admin_logged_in"] = True

            create_csrf_token()

            return redirect(url_for("admin_dashboard"))

        flash("Incorrect admin password.")

    return render_template("admin_login.html")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
def admin_dashboard():

    if not admin_logged_in():
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            return "Database connection failed.", 503

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                fr.report_id,
                fr.report_description,
                fr.report_status,
                l.location_name
            FROM flood_reports fr
            JOIN locations l
                ON fr.location_id = l.location_id
            ORDER BY fr.report_id DESC
            """
        )

        reports = cursor.fetchall()

        pending_count = sum(
            1 for report in reports
            if (report["report_status"] or "").lower() == "pending"
        )

        approved_count = sum(
            1 for report in reports
            if (report["report_status"] or "").lower() == "approved"
        )

        rejected_count = sum(
            1 for report in reports
            if (report["report_status"] or "").lower() == "rejected"
        )

        return render_template(
            "admin.html",
            reports=reports,
            pending_count=pending_count,
            approved_count=approved_count,
            rejected_count=rejected_count,
            csrf_token=create_csrf_token()
        )

    except Exception:
        app.logger.exception("Admin dashboard error.")

        return "Unable to load admin reports.", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# APPROVE OR REJECT REPORT
# ==========================================

@app.route(
    "/admin/report/<int:report_id>/status",
    methods=["POST"]
)
def update_report_status(report_id):

    if not admin_logged_in():
        return redirect(url_for("admin_login"))

    if not valid_csrf_token():
        return "Invalid request token. Please reload the admin page.", 400

    new_status = request.form.get("status", "")

    if new_status not in ("Approved", "Rejected"):
        flash("Invalid report status.")
        return redirect(url_for("admin_dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            flash("Database connection failed.")
            return redirect(url_for("admin_dashboard"))

        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE flood_reports
            SET report_status = %s
            WHERE report_id = %s
            """,
            (new_status, report_id)
        )

        if cursor.rowcount == 0:
            connection.rollback()
            flash("Report not found.")

        else:
            connection.commit()

            flash(
                "Report #" + str(report_id)
                + " marked as " + new_status + "."
            )

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Admin status update error.")

        flash("Unable to update report status.")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return redirect(url_for("admin_dashboard"))


# ==========================================
# ADMIN LOGOUT
# ==========================================

@app.route("/admin/logout", methods=["POST"])
def admin_logout():

    if not admin_logged_in():
        return redirect(url_for("admin_login"))

    if not valid_csrf_token():
        return "Invalid request token.", 400

    session.clear()

    return redirect(url_for("admin_login"))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
