
from flask import Flask, jsonify, request, session, send_from_directory, redirect
from database import get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv
import os

load_dotenv("../.env")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

@app.get("/login-page")
def login_page():
    return send_from_directory(PROJECT_DIR, "login.html")


# Hash a password when creating a user account
def hash_password(password):
    return generate_password_hash(password)


# LOGIN
@app.post("/login")
def login():
    data = request.get_json(silent=True) or request.form
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return redirect("/login-page?error=missing")

    conn = get_db_connection()

    if conn is None:
        return redirect("/login-page?error=database")

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """SELECT user_id, user_name, email, password, role, is_active
               FROM users
               WHERE email = %s""",
            (email,)
        )

        user = cursor.fetchone()

    finally:
        if cursor:
            cursor.close()
        conn.close()

    if not user or not check_password_hash(user["password"], password):
        return redirect("/login-page?error=invalid")

    if not user["is_active"]:
        return redirect("/login-page?error=inactive")

    session.clear()
    session["user_id"] = user["user_id"]
    session["role"] = user["role"]
    session["user_name"] = user["user_name"]

    dashboards = {
        "admin": "/admin-dashboard",
        "librarian": "/librarian-dashboard",
        "member": "/member-dashboard"
    }

    return redirect(dashboards.get(user["role"], "/login-page?error=role"))

@app.get("/admin-dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "admin.html")


@app.get("/librarian-dashboard")
def librarian_dashboard():
    if session.get("role") != "librarian":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "librarian.html")


@app.get("/member-dashboard")
def member_dashboard():
    if session.get("role") != "member":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "member.html")

# LOGOUT
@app.post("/logout")
def logout():
    session.clear()

    return jsonify({"message": "Logged out successfully"})


if __name__ == "__main__":
    app.run(debug=True, port=5001)