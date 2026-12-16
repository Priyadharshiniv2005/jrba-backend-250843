import os
import sqlite3
from datetime import date as date_type

from flask import Flask, jsonify, request

from loans import calculate_fine, can_borrow, due_date, member_summary

# Database configuration
DB_PATH = os.environ.get("LIBRARY_DB", "library.db")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# AI-assisted: Flask app scaffold drafted with AI guidance.
app = Flask(__name__)


def get_db():
    """Open a SQLite connection for use by request handlers."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name (e.g., row["title"])
    conn.execute("PRAGMA foreign_keys = ON")  # enforce FK constraints per connection
    return conn


# AI-assisted: init_db structure drafted with AI guidance.
def init_db():
    """Create tables and load seed data (used only when DB does not exist)."""
    conn = get_db()
    schema_path = os.path.join(BASE_DIR, "schema.sql")
    seed_path = os.path.join(BASE_DIR, "seed.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    with open(seed_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


# Initialize the database only if it does not exist (keeps existing library.db intact)
if not os.path.exists(DB_PATH):
    init_db()


@app.get("/health")
def health():
    """Simple health check."""
    return jsonify({"status": "ok"}), 200


# AI-assisted: shared book SELECT using Q5 logic (available = copies - active loans).
BOOK_SELECT = """
    SELECT books.id, books.title, books.author, books.category, books.copies,
           (books.copies - COUNT(loans.id)) AS available
    FROM books
    LEFT JOIN loans ON loans.book_id = books.id AND loans.returned_on IS NULL
"""
BOOK_GROUP_BY = """
    GROUP BY books.id, books.title, books.author, books.category, books.copies
"""


# AI-assisted: API key protection drafted with AI guidance.
def get_expected_api_key():
    """Read expected API key from environment."""
    return os.environ.get("LIBRARY_API_KEY", "kalvi-dev-key")


def require_api_key():
    """Check X-API-Key header; return 401 response if missing/incorrect."""
    if request.headers.get("X-API-Key") != get_expected_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401
    return None


def require_api_key_decorator(func):
    """Reusable decorator to protect POST/PUT/DELETE endpoints (Task 4-ready)."""
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_error = require_api_key()
        if auth_error:
            return auth_error
        return func(*args, **kwargs)

    return wrapper


# AI-assisted: input validation helpers drafted with AI guidance.
ALLOWED_CATEGORIES = {"Tamil", "Fiction", "Biography", "Science"}


def parse_json_object(allow_empty=False):
    """Return (data, error_response). Ensures body is a JSON object."""
    data = request.get_json(silent=True)
    if data is None and allow_empty:
        # Allow missing/empty body when all fields are optional.
        raw = request.get_data(cache=True, as_text=True)
        if raw is None or raw.strip() == "":
            return {}, None
    if not isinstance(data, dict):
        # Handles malformed JSON, null, arrays, primitives, and non-JSON bodies
        return None, (jsonify({"error": "Request body must be JSON"}), 400)
    return data, None


# AI-assisted: date/ID validation helpers drafted with AI guidance.
def is_iso_date(value):
    """Return True if value is a YYYY-MM-DD date string."""
    if not isinstance(value, str):
        return False
    try:
        date_type.fromisoformat(value)
    except ValueError:
        return False
    # Reject non-zero-padded/extra formats accepted loosely by some parsers
    return len(value) == 10


def parse_positive_int(value, field_name):
    """Validate a positive integer ID field; returns (int_value, error_message)."""
    # Reject booleans (bool is subclass of int) and non-integers
    if isinstance(value, bool) or not isinstance(value, int):
        return None, f"{field_name} must be a positive integer"
    if value <= 0:
        return None, f"{field_name} must be a positive integer"
    return value, None


def loan_to_dict(row):
    """Convert a loan row to a JSON-serializable dict."""
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_on": row["borrowed_on"],
        "due_on": row["due_on"],
        "returned_on": row["returned_on"],
        "fine": row["fine"],
    }


def validate_book(data):
    """Validate all book fields and return (cleaned_data, details)."""
    details = {}
    cleaned = {}

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        details["title"] = "title is required and must be a non-empty string (max 200 characters)"
    elif len(title.strip()) > 200:
        details["title"] = "title must be at most 200 characters"
    else:
        cleaned["title"] = title.strip()

    author = data.get("author")
    if not isinstance(author, str) or not author.strip():
        details["author"] = "author is required and must be a non-empty string (max 200 characters)"
    elif len(author.strip()) > 200:
        details["author"] = "author must be at most 200 characters"
    else:
        cleaned["author"] = author.strip()

    category = data.get("category")
    # AI-assisted: guard against unhashable types (e.g. list/dict) causing TypeError.
    if not isinstance(category, str) or category not in ALLOWED_CATEGORIES:
        details["category"] = "category must be one of: Tamil, Fiction, Biography, Science"
    else:
        cleaned["category"] = category

    copies = data.get("copies")
    # Reject booleans (bool is subclass of int) and non-integers like strings/floats
    if isinstance(copies, bool) or not isinstance(copies, int):
        details["copies"] = "copies must be an integer between 0 and 50"
    elif copies < 0 or copies > 50:
        details["copies"] = "copies must be an integer between 0 and 50"
    else:
        cleaned["copies"] = copies

    return cleaned, details


# AI-assisted: GET /books endpoint structure drafted with AI guidance.
@app.get("/books")
def list_books():
    """Return books with available copies, supporting optional filters."""
    category = request.args.get("category")
    search = request.args.get("search")

    conditions = []
    params = []
    # Exact category match, case-insensitive (user value passed as parameter)
    if category is not None:
        conditions.append("LOWER(books.category) = LOWER(?)")
        params.append(category)
    # Partial title match, case-insensitive (user value passed as parameter)
    if search is not None:
        conditions.append("LOWER(books.title) LIKE LOWER(?)")
        params.append(f"%{search}%")

    where_clause = ""
    if conditions:
        # WHERE clause is built only from fixed strings above; no user input concatenated
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"{BOOK_SELECT} {where_clause} {BOOK_GROUP_BY} ORDER BY books.id ASC"

    conn = get_db()
    try:
        rows = conn.execute(query, params).fetchall()  # parameterized execution
        books = [dict(row) for row in rows]
        return jsonify({"count": len(books), "books": books}), 200
    finally:
        conn.close()


# AI-assisted: GET /books/<id> endpoint structure drafted with AI guidance.
@app.get("/books/<int:book_id>")
def get_book(book_id):
    """Return a single book by ID with available copies."""
    query = f"{BOOK_SELECT} WHERE books.id = ? {BOOK_GROUP_BY}"
    conn = get_db()
    try:
        row = conn.execute(query, (book_id,)).fetchone()  # parameterized execution
        if row is None:
            return jsonify({"error": "Book not found"}), 404
        return jsonify(dict(row)), 200
    finally:
        conn.close()


# AI-assisted: POST /books endpoint structure drafted with AI guidance.
@app.post("/books")
def create_book():
    """Add a new book and return the created record."""
    auth_error = require_api_key()  # auth before validation/DB changes
    if auth_error:
        return auth_error
    data, err = parse_json_object()
    if err:
        return err
    cleaned, details = validate_book(data)
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400

    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO books (title, author, category, copies) VALUES (?, ?, ?, ?)",
            (cleaned["title"], cleaned["author"], cleaned["category"], cleaned["copies"]),  # parameterized SQL
        )
        conn.commit()
        new_id = cur.lastrowid  # SQLite-generated ID
        row = conn.execute(
            f"{BOOK_SELECT} WHERE books.id = ? {BOOK_GROUP_BY}",
            (new_id,),
        ).fetchone()
        return jsonify(dict(row)), 201
    finally:
        conn.close()


# AI-assisted: PUT /books/<id> endpoint structure drafted with AI guidance.
@app.put("/books/<int:book_id>")
def update_book(book_id):
    """Replace an existing book's fields and return the updated record."""
    auth_error = require_api_key()  # auth before validation/DB changes
    if auth_error:
        return auth_error
    data, err = parse_json_object()
    if err:
        return err
    cleaned, details = validate_book(data)
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400

    conn = get_db()
    try:
        cur = conn.execute(
            "UPDATE books SET title = ?, author = ?, category = ?, copies = ? WHERE id = ?",
            (cleaned["title"], cleaned["author"], cleaned["category"], cleaned["copies"], book_id),  # parameterized SQL, ID preserved
        )
        if cur.rowcount == 0:
            return jsonify({"error": "Book not found"}), 404
        conn.commit()
        row = conn.execute(
            f"{BOOK_SELECT} WHERE books.id = ? {BOOK_GROUP_BY}",
            (book_id,),
        ).fetchone()
        return jsonify(dict(row)), 200
    finally:
        conn.close()


# AI-assisted: DELETE /books/<id> endpoint structure drafted with AI guidance.
@app.delete("/books/<int:book_id>")
def delete_book(book_id):
    """Delete a book if it exists and has no loan records."""
    auth_error = require_api_key()  # auth before validation/DB changes
    if auth_error:
        return auth_error
    conn = get_db()
    try:
        book = conn.execute(
            "SELECT id FROM books WHERE id = ?",
            (book_id,),
        ).fetchone()
        if book is None:
            return jsonify({"error": "Book not found"}), 404

        loan = conn.execute(
            "SELECT 1 FROM loans WHERE book_id = ? LIMIT 1",
            (book_id,),  # checks ANY loan record, including returned loans
        ).fetchone()
        if loan is not None:
            return jsonify({"error": "Book cannot be deleted because it has loans"}), 409

        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
        return "", 204  # empty body
    finally:
        conn.close()


# AI-assisted: POST /loans endpoint drafted with AI guidance.
@app.post("/loans")
def create_loan():
    """Create a loan after validating member/book/availability/limits."""
    auth_error = require_api_key()  # auth before validation/DB changes
    if auth_error:
        return auth_error
    data, err = parse_json_object(allow_empty=True)
    if err:
        return err

    book_id, book_err = parse_positive_int(data.get("book_id"), "book_id")
    member_id, member_err = parse_positive_int(data.get("member_id"), "member_id")
    details = {}
    if book_err:
        details["book_id"] = book_err
    if member_err:
        details["member_id"] = member_err

    borrowed_on = data.get("borrowed_on", date_type.today().isoformat())
    if not is_iso_date(borrowed_on):
        details["borrowed_on"] = "borrowed_on must be a valid date in YYYY-MM-DD format"
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400

    conn = get_db()
    try:
        # Transaction prevents race conditions when borrowing concurrently.
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            "SELECT id FROM members WHERE id = ?",
            (member_id,),
        ).fetchone()
        if member is None:
            conn.rollback()
            return jsonify({"error": "Member not found"}), 404

        book = conn.execute(
            "SELECT id, copies FROM books WHERE id = ?",
            (book_id,),
        ).fetchone()
        if book is None:
            conn.rollback()
            return jsonify({"error": "Book not found"}), 404

        active_for_member = conn.execute(
            "SELECT COUNT(*) AS count FROM loans WHERE member_id = ? AND returned_on IS NULL",
            (member_id,),
        ).fetchone()["count"]
        if not can_borrow(active_for_member):
            conn.rollback()
            return jsonify({"error": "Member already has 3 books on loan"}), 409

        active_for_book = conn.execute(
            "SELECT COUNT(*) AS count FROM loans WHERE book_id = ? AND returned_on IS NULL",
            (book_id,),
        ).fetchone()["count"]
        if active_for_book >= book["copies"]:
            conn.rollback()
            return jsonify({"error": "No copies available"}), 409

        due_on = due_date(borrowed_on)
        cur = conn.execute(
            """
            INSERT INTO loans (book_id, member_id, borrowed_on, due_on, returned_on, fine)
            VALUES (?, ?, ?, ?, NULL, 0)
            """,
            (book_id, member_id, borrowed_on, due_on),  # parameterized SQL
        )
        loan_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, book_id, member_id, borrowed_on, due_on, returned_on, fine FROM loans WHERE id = ?",
            (loan_id,),
        ).fetchone()
        conn.commit()
        return jsonify(loan_to_dict(row)), 201
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# AI-assisted: POST /loans/<id>/return endpoint drafted with AI guidance.
@app.post("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    """Mark a loan as returned and calculate/store fine."""
    auth_error = require_api_key()  # auth before validation/DB changes
    if auth_error:
        return auth_error
    data, err = parse_json_object(allow_empty=True)
    if err:
        return err

    returned_on = data.get("returned_on", date_type.today().isoformat())
    if not is_iso_date(returned_on):
        return jsonify(
            {"error": "Validation failed", "details": {"returned_on": "returned_on must be a valid date in YYYY-MM-DD format"}}
        ), 400

    conn = get_db()
    try:
        # Transaction prevents duplicate returns from racing.
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT id, book_id, member_id, borrowed_on, due_on, returned_on, fine FROM loans WHERE id = ?",
            (loan_id,),
        ).fetchone()
        if row is None:
            conn.rollback()
            return jsonify({"error": "Loan not found"}), 404
        if row["returned_on"] is not None:
            conn.rollback()
            return jsonify({"error": "Loan already returned"}), 409

        fine = calculate_fine(row["due_on"], returned_on)
        conn.execute(
            "UPDATE loans SET returned_on = ?, fine = ? WHERE id = ? AND returned_on IS NULL",
            (returned_on, fine, loan_id),  # parameterized SQL; guard against duplicate return
        )
        updated = conn.execute(
            "SELECT id, book_id, member_id, borrowed_on, due_on, returned_on, fine FROM loans WHERE id = ?",
            (loan_id,),
        ).fetchone()
        conn.commit()
        return jsonify(loan_to_dict(updated)), 200
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# AI-assisted: GET /members/<id>/summary endpoint drafted with AI guidance.
@app.get("/members/<int:member_id>/summary")
def get_member_summary(member_id):
    """Return loan summary for a member (no API key required)."""
    today = request.args.get("today", date_type.today().isoformat())
    if not is_iso_date(today):
        return jsonify(
            {"error": "Validation failed", "details": {"today": "today must be a valid date in YYYY-MM-DD format"}}
        ), 400

    conn = get_db()
    try:
        member = conn.execute(
            "SELECT id, name FROM members WHERE id = ?",
            (member_id,),
        ).fetchone()
        if member is None:
            return jsonify({"error": "Member not found"}), 404

        rows = conn.execute(
            "SELECT due_on, returned_on, fine FROM loans WHERE member_id = ?",
            (member_id,),
        ).fetchall()
        loans = [dict(r) for r in rows]
        summary = member_summary(loans, today)  # reuse loans.py business rule
        return jsonify(
            {
                "member_id": member["id"],
                "name": member["name"],
                "active_loans": summary["active_loans"],
                "overdue_loans": summary["overdue_loans"],
                "total_fine": summary["total_fine"],
            }
        ), 200
    finally:
        conn.close()


# AI-assisted: JSON error handlers drafted with AI guidance.
@app.errorhandler(404)
def not_found(_error):
    """Return JSON for unknown URLs (does not override endpoint-specific 404s)."""
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(_error):
    """Return JSON for unsupported HTTP methods."""
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_server_error(_error):
    """Return JSON for unexpected errors without exposing tracebacks."""
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
