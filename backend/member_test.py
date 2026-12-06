"""
Member dashboard tests: searching for a book, and selecting + confirming a borrow.

Setup:
    pip install pytest
    Put this file next to app.py, then run:  pytest -v

These tests skip the login step (already tested) and start with a member who is
already logged in. They create their own temporary books (ISBNs starting with
"TEST-") and one temporary member (member_test@test.local), then delete them
afterwards, so your real data is not touched. They use your real MySQL
connection, so run them against a development database.

If your Flask file is not called app.py, change the import below.
"""
from datetime import date, timedelta

import pytest

from app import app, LOAN_DAYS
from database import get_db_connection

MEMBER_EMAIL = "member_test@test.local"

# (isbn, title, author, genre, total_copies)
TEST_BOOKS = [
    ("TEST-0001", "Testing Patterns", "Ada Tester", "Technology", 3),
    ("TEST-0002", "The Last Copy", "Ada Tester", "Mystery", 1),
    ("TEST-0003", "Quiet Harbour", "Bob Checker", "Fiction", 2),
]


# ---------- database helpers ----------

def run_sql(sql, params=(), fetch=False):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        rows = cursor.fetchall() if fetch else None
        conn.commit()
        return rows
    finally:
        cursor.close()
        conn.close()


def cleanup():
    run_sql(
        """DELETE FROM Loans WHERE isbn LIKE 'TEST-%'
           OR user_id IN (SELECT user_id FROM Users WHERE email LIKE '%@test.local')"""
    )
    run_sql("DELETE FROM Users WHERE email LIKE '%@test.local'")
    run_sql("DELETE FROM Books WHERE isbn LIKE 'TEST-%'")


def available_copies(isbn):
    return run_sql(
        "SELECT available_copies FROM Books WHERE isbn = %s", (isbn,), fetch=True
    )[0]["available_copies"]


# ---------- fixtures ----------

@pytest.fixture(autouse=True)
def fresh_data():
    """Before every test: known books and one member. After: clean up."""
    cleanup()
    for isbn, title, author, genre, total in TEST_BOOKS:
        run_sql(
            """INSERT INTO Books (isbn, title, author, genre, total_copies, available_copies)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (isbn, title, author, genre, total, total),
        )
    run_sql(
        """INSERT INTO Users (user_name, dob, email, password, role, is_active)
           VALUES ('Test Member', '2000-01-01', %s, 'not-used', 'member', TRUE)""",
        (MEMBER_EMAIL,),
    )
    yield
    cleanup()


@pytest.fixture
def member():
    """A browser that is already logged in as the test member."""
    user_id = run_sql(
        "SELECT user_id FROM Users WHERE email = %s", (MEMBER_EMAIL,), fetch=True
    )[0]["user_id"]

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["role"] = "member"
        sess["user_name"] = "Test Member"
    return client


def search(client, query=""):
    return client.get("/api/member/books", query_string={"q": query}).get_json()


# ---------- searching: does the book appear? ----------

def test_search_by_title_finds_the_book(member):
    results = search(member, "Testing Patterns")
    assert [b["isbn"] for b in results] == ["TEST-0001"]


def test_search_by_author_finds_their_books(member):
    isbns = {b["isbn"] for b in search(member, "Ada Tester")}
    assert isbns == {"TEST-0001", "TEST-0002"}


def test_search_by_genre_finds_the_book(member):
    isbns = {b["isbn"] for b in search(member, "Mystery")}
    assert isbns == {"TEST-0002"}


def test_search_works_with_part_of_a_title_and_any_case(member):
    isbns = {b["isbn"] for b in search(member, "quiet")}
    assert isbns == {"TEST-0003"}


def test_search_result_has_everything_the_page_displays(member):
    book = search(member, "Testing Patterns")[0]
    assert book["title"] == "Testing Patterns"
    assert book["author"] == "Ada Tester"
    assert book["genre"] == "Technology"
    assert book["total_copies"] == 3
    assert book["available_copies"] == 3
    assert book["already_borrowed"] is False


def test_search_with_no_match_returns_nothing(member):
    assert search(member, "zzzxxyy") == []


def test_empty_search_lists_all_books(member):
    isbns = {b["isbn"] for b in search(member, "")}
    assert {"TEST-0001", "TEST-0002", "TEST-0003"} <= isbns


# ---------- selecting a book and confirming the borrow ----------

def test_searching_then_confirming_borrow_goes_through(member):
    # 1. Member searches and the book appears
    book = search(member, "Testing Patterns")[0]

    # 2. Member clicks the book, then confirms (the page sends the ISBN)
    response = member.post("/api/member/borrow", json={"isbn": book["isbn"]})

    # 3. The server accepts it and tells the page the due date
    assert response.status_code == 201
    expected_due = (date.today() + timedelta(days=LOAN_DAYS)).isoformat()
    assert response.get_json()["due_date"] == expected_due
    assert "Testing Patterns" in response.get_json()["message"]


def test_borrow_is_saved_in_the_database(member):
    member.post("/api/member/borrow", json={"isbn": "TEST-0001"})

    loans = run_sql("SELECT * FROM Loans WHERE isbn = 'TEST-0001'", fetch=True)
    assert len(loans) == 1
    assert loans[0]["borrow_date"] == date.today()
    assert loans[0]["due_date"] == date.today() + timedelta(days=LOAN_DAYS)
    assert loans[0]["return_date"] is None
    assert loans[0]["status"] == "Borrowed"


def test_borrowing_reduces_available_copies(member):
    member.post("/api/member/borrow", json={"isbn": "TEST-0001"})
    assert available_copies("TEST-0001") == 2


def test_borrowed_book_shows_in_borrowing_history(member):
    member.post("/api/member/borrow", json={"isbn": "TEST-0001"})

    history = member.get("/api/member/loans").get_json()
    assert len(history) == 1
    assert history[0]["title"] == "Testing Patterns"
    assert history[0]["status"] == "Borrowed"
    assert history[0]["return_date"] is None


def test_search_afterwards_shows_updated_availability(member):
    member.post("/api/member/borrow", json={"isbn": "TEST-0001"})

    book = search(member, "Testing Patterns")[0]
    assert book["available_copies"] == 2
    assert book["already_borrowed"] is True


def test_borrowing_the_last_copy_marks_it_unavailable(member):
    member.post("/api/member/borrow", json={"isbn": "TEST-0002"})

    book = search(member, "The Last Copy")[0]
    assert book["available_copies"] == 0