
from flask import Flask, jsonify, request, session, send_from_directory, redirect
from database import get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv
import os

#Load environment variables from the .env file
load_dotenv("../.env")

#Create the flask application
app = Flask(__name__)

#Set the secret key used to secure user sessions 
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Serve CSS and other static files
@app.get("/<path:filename>")
def serve_files(filename):
    return send_from_directory(PROJECT_DIR, filename)

# Display the home page
@app.get("/")
def home():
    return send_from_directory(PROJECT_DIR, "index.html")

# Display the search page
@app.get("/search")
def search():
    return send_from_directory(PROJECT_DIR, "search.html")

#Get the main project folder path
@app.get("/login-page")
def login_page():
    return send_from_directory(PROJECT_DIR, "login.html")

# Hash a password when creating a user account before storing it in the database
def hash_password(password):
    return generate_password_hash(password)

#Handle user login
@app.post("/login")
def login():
    #Get login information from the form 
    data = request.get_json(silent=True) or request.form 
    email = data.get("email")
    password = data.get("password")

    #Check that the email and password were entered
    if not email or not password:
        return redirect("/login-page?error=missing")

    #Connect to the database
    conn = get_db_connection()

    #If connection fails, display an error message
    if conn is None:
        return redirect("/login-page?error=database")

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        #Find the user account associated with the email that was entered 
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

    #Check whether the account exists and the password is correct
    if not user or not check_password_hash(user["password"], password):
        return redirect("/login-page?error=invalid")

    #Make sure the account is active 
    if not user["is_active"]:
        return redirect("/login-page?error=inactive")

    #Redirect the user to the dashboard that matches their role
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

#Display the admin dashboard only to admin
@app.get("/admin-dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "admin.html")

#Display the librarian dashboard only to librarians
@app.get("/librarian-dashboard")
def librarian_dashboard():
    if session.get("role") != "librarian":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "librarian.html")

#Display the member dashboard only to members 
@app.get("/member-dashboard")
def member_dashboard():
    if session.get("role") != "member":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "member.html")

#LOGOUT the current user 
@app.post("/logout")
def logout():
    session.clear()

    #Return a confirmation message 
    return jsonify({"message": "Logged out successfully"})

#Start the Flask application on port 5001
if __name__ == "__main__":
    app.run(debug=True, port=5001)