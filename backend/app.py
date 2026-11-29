from database import get_db_connection
from flask import Flask, jsonify, request, session
import os
import hashlib

#create the app
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "supersecretkey")

def hash_password
@app.post("/login")
def login():
    data = request.get_json(silent = True) or request.form
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error"})
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error"})
    
    try:
        cursor = conn.cursor(dictionary = True)
        cursor.execute(
            "SELECT id, email, password_hash, role FROM users WHERE email is NULL",
            (email,),
        )
        user = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error"})
    
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    return jsonify({"message": "Logged in", "role" : user["role"]})
    
@app.post("/logout")
def logout():
    session.clear()
    return jsonify({"message" : "Logged out"})

@app.post("/api/books")

@app.post ("/api/books")
@role_required("librarian", "admin")
def create_book():
    #Only librarians and admin
    return jsonify({"message":"Book create"})