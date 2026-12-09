import os
from pathlib import Path
from datetime import date, timedelta
from functools import wraps

from flask import Flask, jsonify, request, session, send_from_directory, redirect
from database import get_db_connection
from werkzeug.security import check_password_hash
from dotenv import load_dotenv

# Find the main project folder
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Load the .env file from the main project folder
load_dotenv(PROJECT_DIR / ".env")

# Create Flask application
app = Flask(__name__)

# Secret key for user sessions
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is missing from your .env file")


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

# Individuals can browse books on search page
@app.get("/api/books")
def public_books():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = request.args.get("query", "")

    cursor.execute("""
        SELECT * FROM Books
        WHERE title LIKE %s
        OR author LIKE %s
        OR genre LIKE %s
    """, (f"%{query}%", f"%{query}%", f"%{query}%"))

    books = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(books)

#Get the main project folder path
@app.get("/login-page")
def login_page():
    return send_from_directory(PROJECT_DIR, "login.html")

#Handle user login
@app.post("/login")
def login():

    # Get information from the login form
    data = request.get_json(silent=True) or request.form

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    # Check for missing information
    if not email or not password:
        return redirect("/login-page?error=missing")

    # Connect to MySQL
    conn = get_db_connection()

    if conn is None:
        return redirect("/login-page?error=database")

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        # Find the user by email
        cursor.execute(
            """
            SELECT user_id, user_name, email,
                   password, role, is_active
            FROM Users
            WHERE email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

    except Exception:
        app.logger.exception("Login database error")
        return redirect("/login-page?error=database")

    finally:
        if cursor:
            cursor.close()
        conn.close()

    # Check email and password
    if not user or not check_password_hash(user["password"], password):
        return redirect("/login-page?error=invalid")

    # Check if account is active
    if not user["is_active"]:
        return redirect("/login-page?error=inactive")

    # Save user information in the session
    session.clear()
    session["user_id"] = user["user_id"]
    session["user_name"] = user["user_name"]
    session["role"] = user["role"]

    # Send user to the correct dashboard
    dashboards = {
        "admin": "/admin-dashboard",
        "librarian": "/librarian-dashboard",
        "member": "/member-dashboard"
    }

    return redirect(
        dashboards.get(user["role"], "/login-page?error=role")
    )

#Display the admin dashboard only to admin
@app.get("/admin-dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "admin.html")

# Get admin dashboard information
@app.get("/api/admin/overview")
def admin_overview():
    if session.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 401

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT user_id, user_name, email, role, is_active
        FROM Users
        ORDER BY role, user_name
    """)
    users = cursor.fetchall()

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM Loans
        WHERE return_date IS NULL
    """)
    active_loans = cursor.fetchone()["total"]

    cursor.close()
    conn.close()

    return jsonify({
        "users": users,
        "total_users": len(users),
        "members": sum(u["role"] == "member" for u in users),
        "librarians": sum(u["role"] == "librarian" for u in users),
        "active_loans": active_loans
    })

@app.get("/api/admin/records")
def admin_records():
    if session.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 401

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            Loans.transaction_id,
            Books.title,
            Users.user_name,
            Loans.borrow_date,
            Loans.due_date,
            Loans.return_date,
            CASE
                WHEN Loans.return_date IS NOT NULL THEN 'Returned'
                WHEN Loans.due_date < CURDATE() THEN 'Overdue'
                ELSE 'Borrowed'
            END AS status
        FROM Loans
        JOIN Books ON Loans.isbn = Books.isbn
        JOIN Users ON Loans.user_id = Users.user_id
        ORDER BY Loans.borrow_date DESC
    """)

    records = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(records)

#Display the librarian dashboard only to librarians
@app.get("/librarian-dashboard")
def librarian_dashboard():
    if session.get("role") != "librarian":
        return redirect("/login-page")

    return send_from_directory(PROJECT_DIR, "librarian.html")

# Add a new book (librarians only)
@app.post("/librarian/add-book")
def add_book():
    if session.get("role") != "librarian":
        return redirect("/login-page")

    isbn = request.form.get("isbn", "").strip()
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    genre = request.form.get("genre", "").strip()
    total_copies = request.form.get("total_copies", "").strip()

    if not isbn or not title or not author or not total_copies:
        return redirect("/librarian-dashboard?error=missing")

    try:
        total_copies = int(total_copies)
        if total_copies < 1:
            return redirect("/librarian-dashboard?error=invalid")
    except ValueError:
        return redirect("/librarian-dashboard?error=invalid")

    conn = get_db_connection()

    if conn is None:
        return redirect("/librarian-dashboard?error=database")

    cursor = None

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO Books
            (isbn, title, author, genre, total_copies, available_copies)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (isbn, title, author, genre, total_copies, total_copies)
        )

        conn.commit()
        return redirect("/librarian-dashboard?added=1")

    except Exception:
        conn.rollback()
        app.logger.exception("Could not add book")
        return redirect("/librarian-dashboard?error=save")

    finally:
        if cursor:
            cursor.close()
        conn.close()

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


#MEMBER DASHBOARD
LOAN_DAYS = 21
MAX_ACTIVE_LOANS = 5

#Access for users with the role "member" only
def member_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if session.get("role") != "member":
            return jsonify({"error": "Not authorised"}), 401
        return view(*args, **kwargs)
    return wrapper

#date as a ISO-8601 string or return none
def fmt(d):
    return d.isoformat() if d else None

#return he signed in member's name from the session
@app.get("/api/member/me")
@member_required
def member_me():
    return jsonify({"user_name": session.get("user_name")})

#Search books - title author or genre and show availability
@app.get("/api/member/books")
@member_required
def member_books():
    q = (request.args.get("q") or "").strip()
    like = f"%{q}%"

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error" : "Database connection failed"}), 500
    
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        #Books that the current member already has is out(return date is Null)
        cursor.execute(
            """SELECT book.isbn, book.title, book.author, book.genre, book.total_copies, book.available_copies,
                    EXISTS (SELECT 1 from Loans l
                    WHERE l.isbn = book.isbn
                    and l.user_id = %s
                    AND l.return_date IS NULL) as already_borrowed
                FROM Books book
                WHERE book.title LIKE %s OR book.author LIKE %s OR book.genre LIKE %s
                ORDER BY book.title""",
                (session["user_id"], like, like, like)
        )
        books = cursor.fetchall()
        for book in books:
            book["already_borrowed"] = bool(book["already_borrowed"])
        return jsonify(books)
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Borrow a book
@app.post("/api/member/borrow")
@member_required
def member_borrow():
    data = request.get_json(silent = True) or {}
    isbn = (data.get("isbn") or "").strip()
    if not isbn:
        return jsonify({"error": "ISBN is required"}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify ({"error":"Database connection failed"}), 500
    
    cursor = None
    try:
        cursor = conn.cursor(dictionary = True)
        user_id = session["user_id"]

        cursor.execute(
            "SELECT title, available_copies FROM Books WHERE isbn = %s FOR UPDATE",
            (isbn,)
        )
        book = cursor.fetchone()
        if not book:
            conn.rollback()
            return jsonify({"error":"Book not found"}), 404
        if book["available_copies"] < 1:
            conn.rollback()
            return jsonify({"error" : "No copies available right now"}), 409
        
        #prevent borrowing multiple copies of the same book
        cursor.execute(
            """SELECT 1 FROM Loans
                WHERE isbn = %s AND user_id = %s AND return_date IS NULL""",
                (isbn, user_id)
        )
        if cursor.fetchone():
            conn.rollback()
            return jsonify({"error" : "You have already borrowed this book"}), 409

        
        #Borrowing Limit
        cursor.execute(
            """SELECT COUNT(*) AS n FROM Loans
                WHERE user_id = %s AND return_date IS NULL""",
                (user_id,)
        )

        if cursor.fetchone()["n"]>= MAX_ACTIVE_LOANS:
            conn.rollback()
            return jsonify({
                "error" : f"You can only borrow{MAX_ACTIVE_LOANS} books at a time"
            }), 409
        
        #loan start and due dates
        today = date.today()
        due = today + timedelta(days = LOAN_DAYS)

        #loan record
        cursor.execute(
            """INSERT INTO Loans (isbn, user_id, borrow_date, due_date, status)
                VALUES(%s, %s, %s, %s, 'Borrowed')""",
                (isbn, user_id, today, due)
        )

        cursor.execute("UPDATE Books SET available_copies = available_copies - 1 WHERE isbn = %s", 
            (isbn,))
        conn.commit()

        return jsonify({
            "message": f"You borrowed \"{book['title']}\". Due {fmt(due)}.",
            "due_date": fmt(due)
        }), 201
    
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Return a book
@app.post("/api/member/return")
@member_required
def member_return():
    data = request.get_json(silent=True) or {}
    transaction_id = data.get("transaction_id")
    if not transaction_id:
        return jsonify({"error": "transaction_id is required"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)

        # The loan must belong to this member and still be open
        cursor.execute(
            """SELECT isbn FROM Loans
               WHERE transaction_id = %s AND user_id = %s AND return_date IS NULL
               FOR UPDATE""",
            (transaction_id, session["user_id"])
        )
        loan = cursor.fetchone()
        if not loan:
            conn.rollback()
            return jsonify({"error": "Active loan not found"}), 404

        #loan marked as returned
        cursor.execute(
            """UPDATE Loans SET return_date = %s, status = 'Returned'
               WHERE transaction_id = %s""",
            (date.today(), transaction_id)
        )
        cursor.execute(
            "UPDATE Books SET available_copies = available_copies + 1 WHERE isbn = %s",
            (loan["isbn"],)
        )
        conn.commit()
        return jsonify({"message": "Book returned. Thank you!"})
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Borrowing history
@app.get("/api/member/loans")
@member_required
def member_loans():
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT l.transaction_id, l.isbn, b.title, b.author,
                      l.borrow_date, l.due_date, l.return_date, l.status
               FROM Loans l
               JOIN Books b ON b.isbn = l.isbn
               WHERE l.user_id = %s
               ORDER BY l.borrow_date DESC, l.transaction_id DESC""",
            (session["user_id"],)
        )
        loans = cursor.fetchall()
        today = date.today()
        for loan in loans:
            overdue = loan["return_date"] is None and loan["due_date"] < today
            if loan["return_date"] is not None:
                loan["status"] = "Returned"
            elif overdue:
                loan["status"] = "Overdue"
            else:
                loan["status"] = "Borrowed"
            loan["borrow_date"] = fmt(loan["borrow_date"])
            loan["due_date"] = fmt(loan["due_date"])
            loan["return_date"] = fmt(loan["return_date"])
        return jsonify(loans)
    finally:
        if cursor:
            cursor.close()
        conn.close()

#LIBRARIAN DASHBOARD

#Access for users with the role "librarian" only
def librarian_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if session.get("role") != "librarian":
            return jsonify({"error": "Not authorised"}), 401
        return view(*args, **kwargs)
    return wrapper

#read and check the book fields sent from the add/edit forms
def read_book_fields(data):
    title = (data.get("title") or "").strip()
    author = (data.get("author") or "").strip()
    genre = (data.get("genre") or "").strip() or None
    try:
        total_copies = int(data.get("total_copies"))
    except (TypeError, ValueError):
        total_copies = None
    return title, author, genre, total_copies

#Overdue books - not returned and past the due date
@app.get("/api/librarian/overdue")
@librarian_required
def librarian_overdue():
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT l.transaction_id, b.title, b.isbn, u.user_name, u.email,
                      l.borrow_date, l.due_date
               FROM Loans l
               JOIN Books b ON b.isbn = l.isbn
               JOIN Users u ON u.user_id = l.user_id
               WHERE l.return_date IS NULL AND l.due_date < %s
               ORDER BY l.due_date""",
            (date.today(),)
        )
        loans = cursor.fetchall()
        for loan in loans:
            loan["borrow_date"] = fmt(loan["borrow_date"])
            loan["due_date"] = fmt(loan["due_date"])
        return jsonify(loans)
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Search books for the edit section (empty search shows every book)
@app.get("/api/librarian/books")
@librarian_required
def librarian_books():
    q = (request.args.get("q") or "").strip()
    like = f"%{q}%"

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT isbn, title, author, genre, total_copies, available_copies
               FROM Books
               WHERE isbn LIKE %s OR title LIKE %s OR author LIKE %s OR genre LIKE %s
               ORDER BY title""",
            (like, like, like, like)
        )
        return jsonify(cursor.fetchall())
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Add a new book
@app.post("/api/librarian/books")
@librarian_required
def librarian_add_book():
    data = request.get_json(silent=True) or {}
    isbn = (data.get("isbn") or "").strip()
    title, author, genre, total_copies = read_book_fields(data)

    if not isbn or not title or not author:
        return jsonify({"error": "ISBN, title and author are required"}), 400
    if total_copies is None or total_copies < 1:
        return jsonify({"error": "Total copies must be at least 1"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT 1 FROM Books WHERE isbn = %s", (isbn,))
        if cursor.fetchone():
            return jsonify({"error": "A book with this ISBN already exists"}), 409

        #new book starts with every copy available
        cursor.execute(
            """INSERT INTO Books (isbn, title, author, genre, total_copies, available_copies)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (isbn, title, author, genre, total_copies, total_copies)
        )
        conn.commit()
        return jsonify({"message": f"Added \"{title}\"."}), 201
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Edit a book's information
@app.put("/api/librarian/books/<isbn>")
@librarian_required
def librarian_edit_book(isbn):
    data = request.get_json(silent=True) or {}
    title, author, genre, total_copies = read_book_fields(data)

    if not title or not author:
        return jsonify({"error": "Title and author are required"}), 400
    if total_copies is None or total_copies < 0:
        return jsonify({"error": "Total copies must be 0 or more"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT total_copies, available_copies FROM Books WHERE isbn = %s FOR UPDATE",
            (isbn,)
        )
        book = cursor.fetchone()
        if not book:
            conn.rollback()
            return jsonify({"error": "Book not found"}), 404

        #can't have fewer copies than are checked out right now
        checked_out = book["total_copies"] - book["available_copies"]
        if total_copies < checked_out:
            conn.rollback()
            return jsonify({
                "error": f"{checked_out} copies are checked out, so total copies can't be less than {checked_out}"
            }), 409

        cursor.execute(
            """UPDATE Books
               SET title = %s, author = %s, genre = %s,
                   total_copies = %s, available_copies = %s
               WHERE isbn = %s""",
            (title, author, genre, total_copies, total_copies - checked_out, isbn)
        )
        conn.commit()
        return jsonify({"message": f"Updated \"{title}\"."})
    finally:
        if cursor:
            cursor.close()
        conn.close()

#All books that are currently checked out
@app.get("/api/librarian/loans")
@librarian_required
def librarian_loans():
    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT l.transaction_id, l.isbn, b.title, u.user_name, u.email,
                      l.borrow_date, l.due_date
               FROM Loans l
               JOIN Books b ON b.isbn = l.isbn
               JOIN Users u ON u.user_id = l.user_id
               WHERE l.return_date IS NULL
               ORDER BY l.due_date, l.transaction_id"""
        )
        loans = cursor.fetchall()
        today = date.today()
        for loan in loans:
            loan["status"] = "Overdue" if loan["due_date"] < today else "Borrowed"
            loan["borrow_date"] = fmt(loan["borrow_date"])
            loan["due_date"] = fmt(loan["due_date"])
        return jsonify(loans)
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Check a book out to a member
@app.post("/api/librarian/checkout")
@librarian_required
def librarian_checkout():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    isbn = (data.get("isbn") or "").strip()
    if not email or not isbn:
        return jsonify({"error": "Member email and ISBN are required"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)

        #find the member
        cursor.execute(
            "SELECT user_id, user_name, role, is_active FROM Users WHERE email = %s",
            (email,)
        )
        member = cursor.fetchone()
        if not member or member["role"] != "member":
            conn.rollback()
            return jsonify({"error": "No member account with that email"}), 404
        if not member["is_active"]:
            conn.rollback()
            return jsonify({"error": "That member's account is inactive"}), 409

        cursor.execute(
            "SELECT title, available_copies FROM Books WHERE isbn = %s FOR UPDATE",
            (isbn,)
        )
        book = cursor.fetchone()
        if not book:
            conn.rollback()
            return jsonify({"error": "Book not found"}), 404
        if book["available_copies"] < 1:
            conn.rollback()
            return jsonify({"error": "No copies available right now"}), 409

        #same rules as when a member borrows
        cursor.execute(
            """SELECT 1 FROM Loans
               WHERE isbn = %s AND user_id = %s AND return_date IS NULL""",
            (isbn, member["user_id"])
        )
        if cursor.fetchone():
            conn.rollback()
            return jsonify({"error": "This member already has this book"}), 409

        cursor.execute(
            """SELECT COUNT(*) AS n FROM Loans
               WHERE user_id = %s AND return_date IS NULL""",
            (member["user_id"],)
        )
        if cursor.fetchone()["n"] >= MAX_ACTIVE_LOANS:
            conn.rollback()
            return jsonify({
                "error": f"Members can only have {MAX_ACTIVE_LOANS} books at a time"
            }), 409

        today = date.today()
        due = today + timedelta(days=LOAN_DAYS)
        cursor.execute(
            """INSERT INTO Loans (isbn, user_id, borrow_date, due_date, status)
               VALUES (%s, %s, %s, %s, 'Borrowed')""",
            (isbn, member["user_id"], today, due)
        )
        cursor.execute(
            "UPDATE Books SET available_copies = available_copies - 1 WHERE isbn = %s",
            (isbn,)
        )
        conn.commit()
        return jsonify({
            "message": f"Checked out \"{book['title']}\" to {member['user_name']}. Due {fmt(due)}."
        }), 201
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Check a book back in
@app.post("/api/librarian/checkin")
@librarian_required
def librarian_checkin():
    data = request.get_json(silent=True) or {}
    transaction_id = data.get("transaction_id")
    if not transaction_id:
        return jsonify({"error": "transaction_id is required"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT l.isbn, b.title FROM Loans l
               JOIN Books b ON b.isbn = l.isbn
               WHERE l.transaction_id = %s AND l.return_date IS NULL
               FOR UPDATE""",
            (transaction_id,)
        )
        loan = cursor.fetchone()
        if not loan:
            conn.rollback()
            return jsonify({"error": "Active loan not found"}), 404

        cursor.execute(
            """UPDATE Loans SET return_date = %s, status = 'Returned'
               WHERE transaction_id = %s""",
            (date.today(), transaction_id)
        )
        cursor.execute(
            "UPDATE Books SET available_copies = available_copies + 1 WHERE isbn = %s",
            (loan["isbn"],)
        )
        conn.commit()
        return jsonify({"message": f"Checked in \"{loan['title']}\"."})
    finally:
        if cursor:
            cursor.close()
        conn.close()

#Start the Flask application on port 5001
if __name__ == "__main__":
    app.run(debug=True, port=5001)