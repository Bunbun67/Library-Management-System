#This file creates three test accounts for the library management system: an admin, a librarian, and a member. 
#Each account has a predefined username, email, and password. 
#The passwords are hashed before being stored in the database for security purposes.

from database import get_db_connection
from werkzeug.security import generate_password_hash

users = [
    ("Test Admin", "admin@test.com", "admin"),
    ("Test Librarian", "librarian@test.com", "librarian"),
    ("Test Member", "member@test.com", "member")
]

conn = get_db_connection()

if conn is None:
    print("Database connection failed.")
    exit()

try:
    cursor = conn.cursor()

    for username, email, role in users:
        password_hash = generate_password_hash("Test123!")

        cursor.execute(
            """INSERT INTO users
            (user_name, email, password, role, is_active)
            VALUES (%s, %s, %s, %s, 1)""",
            (username, email, password_hash, role)
        )

    conn.commit()
    print("Three test accounts created successfully!")

except Exception as e:
    conn.rollback()
    print("Error:", e)

finally:
    cursor.close()
    conn.close()
