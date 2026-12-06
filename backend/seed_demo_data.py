from dotenv import load_dotenv
from database import get_db_connection
from werkzeug.security import generate_password_hash

load_dotenv()

# (isbn, title, author, genre, total_copies, available_copies)
TEST_BOOKS = [
    ("TEST-01", "Coding 101", "Ada Lovelace", "Technology", 3, 3),
    ("TEST-02", "The Last Copy", "Ada Tester", "Mystery", 1, 1),
    ("TEST-03", "Always Out", "Bob Checker", "Mystery", 1, 0),
]
# userid, user name, dob, user email, password, role, is_active
TEST_USERS = [
    (101, "Member One", "2002-01-20", "member@library.test", "Test123!", "member", 1),
    (102, "Librarian One", "1990-05-20", "librarian@library.test", "Test123!", "librarian", 1),
]
conn = get_db_connection()
if conn is None:
    print("Could not connect to the database. Check your .env settings.")
    raise SystemExit(1)

cursor = conn.cursor()
try:
    for isbn, title, author, genre, total_copies, available_copies in TEST_BOOKS:
        cursor.execute(
            """
            INSERT IGNORE INTO Books
                (isbn, title, author, genre, total_copies, available_copies)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (isbn, title, author, genre, total_copies, available_copies),
        )

    for user_id, name, dob, email, password, role, is_active in TEST_USERS:
        cursor.execute(
            """
            INSERT IGNORE INTO Users
                (user_id, user_name, dob, email, password, role, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (user_id, name, dob, email, generate_password_hash(password), role, is_active),
        )

    conn.commit()
    print(f"Seeded up to {len(TEST_BOOKS)} test books.")
    print("Test accounts:")
    for name, email, password, role in TEST_USERS:
        print(f"  {role:10} {email} / {password} ({name})")
except Exception as err:
    conn.rollback()
    print("Seeding failed:", err)
finally:
    cursor.close()
    conn.close()