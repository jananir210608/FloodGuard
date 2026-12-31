import requests

class WeatherAgent:

    def get_weather(self, latitude, longitude):

        url = "https://api.open-meteo.com/v1/forecast"

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
        }

        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()

            data = response.json()
            weather = data.get("current", {})

            return {
                "success": True,
                "temperature": weather.get("temperature_2m"),
                "humidity": weather.get("relative_humidity_2m"),
                "rainfall": weather.get("precipitation"),
                "wind_speed": weather.get("wind_speed_10m")
            }

        except requests.RequestException as error:
            return {
                "success": False,
                "message": str(error)
            }