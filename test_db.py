
from database.db import get_connection

connection = get_connection()

if connection:
    print("FloodGuard database connected successfully!")

    cursor = connection.cursor()
    cursor.execute("SHOW TABLES")

    print("Available tables:")

    for table in cursor.fetchall():
        print(table[0])

    cursor.close()
    connection.close()

else:
    print("Database connection failed.")
