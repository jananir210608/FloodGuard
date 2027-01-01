
@app.route("/api/weather/<location>")
def get_weather(location):
    import time
    import requests

    logger = logging.getLogger(__name__)

    # Shared cache for weather responses
    if not hasattr(get_weather, "weather_cache"):
        get_weather.weather_cache = {}

    cache = get_weather.weather_cache
    cache_duration = 600  # 10 minutes

    logger.info("Weather request received for %s", location)

    locations = {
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

    if location not in locations:
        return jsonify({"error": "Invalid location"}), 400

    # Return cached data if it is still fresh
    cached = cache.get(location)

    if cached:
        age = time.time() - cached["time"]

        if age < cache_duration:
            logger.info("Returning cached weather for %s", location)
            result = dict(cached["data"])
            result["cached"] = True
            return jsonify(result), 200

    coordinates = locations[location]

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
        logger.info("Fetching fresh weather for %s", location)

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        if response.status_code == 429:
            logger.warning(
                "Open-Meteo rate limit reached for %s",
                location
            )

            # If an older cached response exists, use it
            if cached:
                result = dict(cached["data"])
                result["cached"] = True
                result["stale"] = True
                return jsonify(result), 200

            return jsonify({
                "error": "Weather service is temporarily busy. Please try again later.",
                "retry_after": response.headers.get("Retry-After")
            }), 503

        response.raise_for_status()

        data = response.json()

        current = data["current"]

        weather_result = {
            "location": location,
            "temperature": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "rainfall": current.get("precipitation"),
            "wind_speed": current.get("wind_speed_10m"),
            "weather_code": current.get("weather_code"),
            "time": current.get("time"),
            "cached": False
        }

        # Save weather information to database
        database_saved = save_weather(
            location,
            weather_result["temperature"],
            weather_result["humidity"],
            weather_result["rainfall"],
            weather_result["wind_speed"]
        )

        weather_result["database_saved"] = database_saved

        # Save successful response in cache
        cache[location] = {
            "time": time.time(),
            "data": weather_result
        }

        logger.info("Weather data successfully retrieved for %s", location)

        return jsonify(weather_result), 200

    except requests.exceptions.RequestException:
        logger.exception(
            "Weather API request failed for %s",
            location
        )

        if cached:
            result = dict(cached["data"])
            result["cached"] = True
            result["stale"] = True
            return jsonify(result), 200

        return jsonify({
            "error": "Weather service is temporarily unavailable."
        }), 503

    except (KeyError, TypeError, ValueError):
        logger.exception(
            "Weather response processing failed for %s",
            location
        )

        return jsonify({
            "error": "Unable to process weather information."
        }), 502
