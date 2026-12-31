
import os
import mysql.connector
from dotenv import load_dotenv
from pathlib import Path

# Find the project's .env file
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

# Load the latest settings
load_dotenv(ENV_FILE, override=True)


def get_connection():

    try:
        print("Connecting with user:", os.getenv("DB_USER"))

        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            port=int(os.getenv("DB_PORT", "3306")),
            connection_timeout=10
        )

        if connection.is_connected():
            print("FloodGuard Database Connected!")
            return connection

        return None

    except mysql.connector.Error as error:
        print("MySQL Connection Error:", error)
        return None
