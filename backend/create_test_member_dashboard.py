from app import app, LOAN_DAYS, MAX_ACTIVE_LOANS
from database import get_db_connection
from werkzeug.security import generate_password_hash

#isbn title author genre total available
TEST_BOOKS = [
    ("TEST-01", "Coding 101", "Ada Lovelace", "Technology", "3", "3")
    ("TEST-02", "The Last Copy", "Ada Tester", "Mystery", 1, 1),
    ("TEST-03", "Always Out", "Bob Checker", "Mystery", 1, 0),
]
users = [
    ("Test Member", "member@test.com", "member")
]

conn = get_db_connection()
if conn is None:
    print("Could not connect to the database. Check your .env settings.")
    exit()

cursor = conn.cursor()
try:
    for isbn, title, author, genre, copies in TEST_BOOKS:
        cursor.execute(
            """INSERT IGNORE INTO Books
               (isbn, title, author, genre, total_copies, available_copies)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (isbn, title, author, genre, copies, copies),
        )

    for name, dob, email, password, role in users:
        cursor.execute(
            """INSERT IGNORE INTO Users
               (user_name, dob, email, password, role, is_active)
               VALUES (%s, %s, %s, %s, %s, TRUE)""",
            (name, dob, email, generate_password_hash(password), role),
        )

    conn.commit()
    print(f"Seeded {len(TEST_BOOKS)} books and {len(users)} demo users.")
    print("Demo logins (change these before any real use):")
    for _, _, email, password, role in users:
        print(f"  {role:10} {email} / {password}")
except Exception as err:
    conn.rollback()
    print("Seeding failed:", err)
finally:
    cursor.close()
    conn.close()